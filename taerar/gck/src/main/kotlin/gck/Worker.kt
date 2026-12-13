package gck

import org.slf4j.LoggerFactory
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import org.springframework.transaction.PlatformTransactionManager
import org.springframework.transaction.support.TransactionTemplate
import tools.jackson.databind.ObjectMapper
import java.io.File
import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.nio.file.Files
import java.time.*
import java.util.Base64
import java.util.concurrent.TimeUnit

val warsaw = ZoneId.of("Europe/Warsaw")
data class Asset(val asset: String, val taken: Instant, val gps: Gps? = null)
data class Car(val brand: String = "", val plate: String = "")

data class TextReading(val labels: List<String> = emptyList(), val plate: String = "")

fun normalize(value: String) = value.uppercase().filter { it.isLetterOrDigit() }
fun compatible(a: Car, b: Car, seconds: Long) =
    seconds in 0..600 && a.plate.isNotBlank() && a.plate == b.plate &&
        (a.brand.isBlank() || b.brand.isBlank() || a.brand.equals(b.brand, true))

fun nearbyParking(incoming: Asset, existing: Asset, started: Instant, a: Car, b: Car): Boolean {
    val time = incoming.taken
    val point = incoming.gps?.takeIf { it.valid() } ?: return false
    val other = existing.gps?.takeIf { it.valid() } ?: return false
    return (a.plate.isBlank() || b.plate.isBlank()) &&
        (a.brand.isBlank() || b.brand.isBlank() || a.brand.equals(b.brand, true)) &&
        Duration.between(existing.taken, time).abs() <= Duration.ofSeconds(30) &&
        Duration.between(started, time).abs() <= Duration.ofSeconds(90) &&
        existing.taken.atZone(warsaw).toLocalDate() == time.atZone(warsaw).toLocalDate() &&
        point.metres(other) <= 25
}

fun command(vararg args: String): String {
    val output = Files.createTempFile("gck", ".out").toFile()
    try {
        val process = ProcessBuilder(*args).redirectOutput(output).redirectError(ProcessBuilder.Redirect.DISCARD).start()
        if (!process.waitFor(180, TimeUnit.SECONDS)) {
            process.destroyForcibly()
            error("Timeout")
        }
        check(process.exitValue() == 0)
        return output.readText()
    } finally { output.delete() }
}

@Component
class Worker(private val db: NamedParameterJdbcTemplate, manager: PlatformTransactionManager, private val json: ObjectMapper) {
    private val tx = TransactionTemplate(manager)
    private val log = LoggerFactory.getLogger(javaClass)
    private val http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build()

    fun scan() {
        val known = db.query("select asset,latitude,longitude from photo",emptyMap<String,Any>()) { rs,_ ->
            rs.getString("asset") to rs.gps()
        }.toMap()
        val album = config.getValue("ALBUM")
        val assets = try {
            json.readValue(command("osascript","-l","JavaScript","mac/photos.js",album,"--gps"), Array<Asset>::class.java)
        } catch (e: Exception) {
            log.error("Nie można odczytać albumu Photos lub dat. Sprawdź uprawnienia Automatyzacji.")
            throw e
        }
        backfillGps(assets.filter { it.asset in known && known[it.asset] == null })
        var failed = false
        for (asset in assets.filterNot { it.asset in known }.sortedBy { it.taken }) {
            val dir = Files.createTempDirectory("gck-photos").toFile()
            try {
                command("osascript","-l","JavaScript","mac/photos.js",album,asset.asset,dir.path)
                val image = dir.listFiles()!!.single { it.extension.lowercase() in listOf("jpg","jpeg","png","heic") }
                val jpeg = if (image.extension.lowercase() in listOf("jpg","jpeg")) image else {
                    File(dir,"converted.jpg").also { command("sips","-s","format","jpeg",image.path,"--out",it.path) }
                }
                val preview = File(dir,"preview.jpg")
                command("sips","-Z","1600",jpeg.path,"--out",preview.path)
                val car = runCatching { recognize(preview) }.getOrElse {
                    log.warn("Ollama niedostępna. Próbuję lokalnego OCR.")
                    Car()
                }
                val ocr = if (car.plate.isEmpty() || car.brand.isEmpty()) runCatching {
                    val reading = json.readValue(command("build/ocr",jpeg.path),TextReading::class.java)
                    Car(fromLabels(reading.labels), reading.plate)
                }.getOrDefault(Car()) else Car()
                save(asset, Car(car.brand.ifBlank { ocr.brand },car.plate.ifBlank { ocr.plate }), jpeg.readBytes())
            } catch (_: Exception) {
                failed = true
                log.error("Nie udało się zaimportować zdjęcia. Kolejna próba za godzinę.")
            } finally { dir.deleteRecursively() }
        }
        check(!failed)
    }

    fun backfillGps(assets: List<Asset>) {
        val fixes = assets.mapNotNull { item ->
            item.gps?.takeIf { it.valid() }?.let {
                mapOf("asset" to item.asset,"lat" to it.lat,"lon" to it.lon)
            }
        }
        if (fixes.isEmpty()) return
        val updated = db.batchUpdate("""update photo set latitude=:lat,longitude=:lon
            where asset=:asset and latitude is null""",fixes.toTypedArray())
        log.info("Uzupełniono GPS dla {} zdjęć",updated.count { it > 0 })
    }

    private fun post(url: String, type: String, body: String): String {
        val req = HttpRequest.newBuilder(URI(url)).timeout(Duration.ofMinutes(2))
            .header("Content-Type", type).POST(HttpRequest.BodyPublishers.ofString(body)).build()
        val response = http.send(req, HttpResponse.BodyHandlers.ofString())
        check(response.statusCode() in 200..299)
        return response.body()
    }

    private fun recognize(file: File): Car {
        val payload = mapOf("model" to config.getValue("OLLAMA_MODEL"), "stream" to false, "format" to "json",
            "images" to listOf(Base64.getEncoder().encodeToString(file.readBytes())),
            "prompt" to """Return JSON {"brand":"","plate":""} for the main parked car.
                Identify its manufacturer from the emblem (e.g. lightning bolt in a circle means Opel),
                grille or model badge. Output only the make, never model, trim or year.
                Ignore nearby vehicles. Leave unknown or ambiguous fields empty. Never guess characters.""")
        val result = post("http://127.0.0.1:11434/api/generate","application/json",json.writeValueAsString(payload))
        val car = json.readValue(json.readTree(result).path("response").asString(),Car::class.java)
        return Car(manufacturer(car.brand),normalize(car.plate).takeIf { it.length in 4..12 }.orEmpty())
    }

    fun save(asset: Asset, car: Car, bytes: ByteArray) = tx.executeWithoutResult {
        val args = mutableMapOf<String,Any>("asset" to asset.asset, "taken" to asset.taken.atOffset(ZoneOffset.UTC),
            "brand" to car.brand, "plate" to car.plate, "jpeg" to bytes)
        val gps = asset.gps?.takeIf { it.valid() }
        val candidates = db.query("""select i.id,i.brand,i.plate,i.taken as started,
            p.taken,p.latitude,p.longitude from incident i
            join photo p on p.incident_id=i.id
            where i.state='REVIEW' and i.taken between :taken - interval '10 minutes' and :taken + interval '10 minutes'
            and not exists (select 1 from photo later where later.incident_id=i.id
                and later.taken > :taken + interval '10 minutes')
            order by i.taken desc,i.id for update of i""",args) { rs,_ ->
            val started = rs.getTimestamp("started").toInstant()
            val taken = rs.getTimestamp("taken").toInstant()
            val existing = Car(rs.getString("brand"),rs.getString("plate"))
            val seconds = Duration.between(minOf(started,asset.taken),maxOf(started,asset.taken)).seconds
            val samePlate = compatible(car,existing,seconds)
            val nearby = nearbyParking(asset, Asset("", taken, rs.gps()), started, car, existing)
            Triple(rs.getLong("id"),samePlate,nearby)
        }
        val match = candidates.firstOrNull { it.second }?.first ?:
            candidates.filter { it.third }.map { it.first }.distinct().singleOrNull()
        args["id"] = match ?: db.queryForObject(
            "insert into incident(taken,brand,plate) values(:taken,:brand,:plate) returning id",args,Long::class.java)!!
        db.update("""insert into photo(asset,incident_id,taken,jpeg,latitude,longitude)
            values(:asset,:id,:taken,:jpeg,:lat,:lon)""",args + mapOf("lat" to gps?.lat,"lon" to gps?.lon))
        db.update("""update incident set revision=revision+1,taken=least(taken,:taken),
            brand=coalesce(nullif(brand,''),:brand),plate=coalesce(nullif(plate,''),:plate)
            where id=:id""",args)
    }

    fun notifyPending() {
        val ids = db.queryForList("select id from incident where state='REVIEW' and not notified",emptyMap<String,Any>(),Long::class.java)
        if (ids.isEmpty()) return
        val token = config.getValue("PUSHOVER_TOKEN")
        val user = config.getValue("PUSHOVER_USER")
        if (token.isBlank() || user.isBlank()) {
            log.warn("Uzupełnij PUSHOVER_TOKEN i PUSHOVER_USER. Powiadomienia czekają.")
            return
        }
        for (id in ids) try {
            val body = mapOf("token" to token,"user" to user,"message" to "GCK #$id • Nowe auto do przypisania do zatoki. Otwórz panel na Macu.")
                .entries.joinToString("&") { it.key + "=" + URLEncoder.encode(it.value,Charsets.UTF_8) }
            val result = post("https://api.pushover.net/1/messages.json","application/x-www-form-urlencoded",body)
            check(json.readTree(result).path("status").asInt() == 1)
            db.update("update incident set notified=true where id=:id",mapOf("id" to id))
        } catch (_: Exception) { log.error("Pushover #$id nie powiódł się. Ponowię.") }
    }
}
