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
    val sameDay = existing.taken.atZone(warsaw).toLocalDate() == time.atZone(warsaw).toLocalDate()
    val sameSpot = point.metres(other) <= 25
    val shortBurst = (a.plate.isBlank() || b.plate.isBlank()) &&
        (a.brand.isBlank() || b.brand.isBlank() || a.brand.equals(b.brand, true)) &&
        Duration.between(existing.taken, time).abs() <= Duration.ofSeconds(30) &&
        Duration.between(started, time).abs() <= Duration.ofSeconds(90)
    // A car that stays in the same spot: the same known brand, no conflicting plate, photos up to an hour apart.
    val stayed = a.brand.isNotBlank() && a.brand.equals(b.brand, true) &&
        (a.plate.isBlank() || b.plate.isBlank() || a.plate == b.plate) &&
        Duration.between(existing.taken, time).abs() <= Duration.ofMinutes(60)
    return sameDay && sameSpot && (shortBurst || stayed)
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
class Worker(private val db: NamedParameterJdbcTemplate, manager: PlatformTransactionManager, private val json: ObjectMapper,
             private val agents: Agents, private val notices: Notices) {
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
                val found = identify(jpeg,preview)
                save(asset, found, jpeg.readBytes())
            } catch (_: Exception) {
                failed = true
                log.error("Nie udało się zaimportować zdjęcia. Kolejna próba za godzinę.")
            } finally { dir.deleteRecursively() }
        }
        // GPS can arrive after the first import, so related cases are joined again on every scan.
        mergeReview()
        check(!failed)
    }

    /**
     * Joins REVIEW cases that are the same parking: nearby photos from within 30 seconds and 25 m, or the
     * same plate within 10 minutes. The older case survives; the photos and known brand and plate move to it.
     */
    fun mergeReview() = tx.executeWithoutResult {
        class Shot(val asset: String, val taken: Instant, val gps: Gps?)
        class Case(val id: Long, var started: Instant, var car: Car, val shots: MutableList<Shot>)
        val cases = mutableListOf<Case>()
        db.query("""select i.id,i.taken as started,i.brand,i.plate,p.asset,p.taken,p.latitude,p.longitude
            from incident i join photo p on p.incident_id=i.id where i.state='REVIEW'
            order by i.taken,i.id,p.taken,p.asset for update of i""",emptyMap<String,Any>()) { rs,_ ->
            val id = rs.getLong("id")
            val current = cases.lastOrNull()?.takeIf { it.id == id } ?: Case(id,rs.getTimestamp("started").toInstant(),
                Car(rs.getString("brand"),rs.getString("plate")),mutableListOf()).also { cases += it }
            current.shots += Shot(rs.getString("asset"),rs.getTimestamp("taken").toInstant(),rs.gps())
        }
        val blocked = db.queryForList("select asset_a || '|' || asset_b from merge_block",emptyMap<String,Any>(),String::class.java).toSet()
        fun separated(a: Case, b: Case) = a.shots.any { x -> b.shots.any { y ->
            (if (x.asset < y.asset) x.asset + "|" + y.asset else y.asset + "|" + x.asset) in blocked
        } }
        fun related(a: Case, b: Case) = !separated(a,b) && b.shots.any { incoming ->
            val first = Asset(incoming.asset,incoming.taken,incoming.gps)
            a.shots.any { other ->
                val seconds = Duration.between(minOf(a.started,incoming.taken),maxOf(a.started,incoming.taken)).seconds
                compatible(b.car,a.car,seconds) ||
                    nearbyParking(first,Asset(other.asset,other.taken,other.gps),a.started,b.car,a.car)
            }
        }
        var merged = true
        while (merged) {
            merged = false
            loop@ for (i in cases.indices) for (j in i + 1 until cases.size) {
                if (!related(cases[i],cases[j])) continue
                val keep = cases[i]
                val drop = cases.removeAt(j)
                // A brand taken over from the dropped case keeps its source.
                val dropped = db.queryForMap("select brand_source,hidden_reason,hidden_at from incident where id=:id",mapOf("id" to drop.id))
                val source = if (keep.car.brand.isBlank()) dropped["brand_source"] else null
                db.update("update photo set incident_id=:keep where incident_id=:drop",mapOf("keep" to keep.id,"drop" to drop.id))
                db.update("delete from incident where id=:drop",mapOf("drop" to drop.id))
                keep.shots += drop.shots
                keep.car = Car(keep.car.brand.ifBlank { drop.car.brand },keep.car.plate.ifBlank { drop.car.plate })
                db.update("""update incident set revision=revision+1,brand=:brand,plate=:plate,
                    brand_source=coalesce(:source,brand_source),
                    hidden_reason=coalesce(hidden_reason,:reason),hidden_at=coalesce(hidden_at,:hiddenAt) where id=:id""",
                    mapOf("id" to keep.id,"brand" to keep.car.brand,"plate" to keep.car.plate,"source" to source,
                        "reason" to dropped["hidden_reason"],"hiddenAt" to dropped["hidden_at"]))
                log.info("Połączono sprawę #{} z #{}",drop.id,keep.id)
                merged = true
                break@loop
            }
        }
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

    private fun post(url: String, body: String, timeout: Duration = Duration.ofMinutes(10),
                     type: String = "application/json"): String {
        val req = HttpRequest.newBuilder(URI(url)).timeout(timeout)
            .header("Content-Type", type).POST(HttpRequest.BodyPublishers.ofString(body)).build()
        val response = http.send(req, HttpResponse.BodyHandlers.ofString())
        check(response.statusCode() in 200..299) { "HTTP ${response.statusCode()}" }
        return response.body()
    }

    /** Badge text read by Apple Vision is explicit evidence; the agents look at the whole photo only when it is not enough. */
    private fun identify(jpeg: File, preview: File): Car {
        val ocr = runCatching {
            val reading = json.readValue(command("build/ocr",jpeg.path),TextReading::class.java)
            Car(fromLabels(reading.labels), reading.plate)
        }.getOrDefault(Car())
        val agent = if (ocr.brand.isEmpty() || ocr.plate.isEmpty()) recognize(preview) else Car()
        return Car(ocr.brand.ifBlank { agent.brand },ocr.plate.ifBlank { agent.plate })
    }

    /**
     * Detects the brand and plate again for a REVIEW case, for example one imported before detection worked.
     * Only blanks are filled, unless [freshPlate] is set: then the stored plate is ignored and replaced by a new
     * reading (for a case split off from another one that kept the other car's plate). The brand is never replaced.
     */
    fun recognizeIncident(id: Long, freshPlate: Boolean = false): Map<String,Any> {
        val photos = db.query("select jpeg from photo where incident_id=:id order by selected desc,taken,asset limit 3",
            mapOf("id" to id)) { rs,_ -> rs.getBytes(1) }
        check(photos.isNotEmpty()) { "Brak zdjęć" }
        var car = Car()
        for (bytes in photos) {
            if (car.plate.isNotEmpty() && (freshPlate || car.brand.isNotEmpty())) break
            val dir = Files.createTempDirectory("gck-recognize").toFile()
            try {
                val jpeg = File(dir,"photo.jpg").also { it.writeBytes(bytes) }
                val preview = File(dir,"preview.jpg")
                command("sips","-Z","1600",jpeg.path,"--out",preview.path)
                val found = identify(jpeg,preview)
                car = Car(car.brand.ifBlank { found.brand },car.plate.ifBlank { found.plate })
            } finally { dir.deleteRecursively() }
        }
        val revision = db.queryForObject("""update incident set brand=coalesce(nullif(brand,''),:brand),
            plate=case when :fresh and :plate<>'' then :plate else coalesce(nullif(plate,''),:plate) end,
            revision=revision+1 where id=:id and state='REVIEW' returning revision""",
            mapOf("id" to id,"brand" to car.brand,"plate" to car.plate,"fresh" to freshPlate),Long::class.java)
        checkNotNull(revision) { "Sprawa nie jest do weryfikacji" }
        val saved = db.queryForMap("select brand,plate from incident where id=:id",mapOf("id" to id))
        return mapOf("brand" to saved.getValue("brand").toString(),"plate" to saved.getValue("plate").toString(),"revision" to revision)
    }

    /** Claude first, Codex second, local Ollama last. When all fail the panel shows an error and the fields stay empty. */
    private fun recognize(file: File): Car {
        val task = """Look at the attached photo of a car parked on a street. Identify the main (most central, nearest) car only.
            Return only JSON {"evidence":"","make":"","model":"","plate":""}.
            evidence: the badge lettering, emblem shape (a lightning bolt in a circle is Opel), grille and light signature you see.
            make: the manufacturer only. model: the model name when you can read or recognise it.
            Give your best-informed make when the clues agree; leave it empty only when the car cannot be identified.
            plate: the registration number exactly as legible. Never guess characters; leave it empty when unsure.
            Ignore other vehicles and plates that belong to them."""
        return when (val result = agents.claudeFirst(task, listOf(file)) { answer ->
            val car = json.readTree(jsonObject(answer))
            val brand = manufacturer(car.path("make").asString()).ifBlank { manufacturer(car.path("model").asString()) }
            Car(brand, normalize(car.path("plate").asString()).takeIf { it.length in 4..12 }.orEmpty())
        }) {
            is Outcome.Done -> {
                notices.clear("recognition")
                result.value
            }
            is Outcome.Failed -> {
                notices.raise("recognition","Nie udało się automatycznie rozpoznać marki ani rejestracji. Claude, Codex i Ollama zawiodły (" +
                    result.summary + "). Uzupełnij pola ręcznie albo sprawdź logowanie obu narzędzi.")
                Car()
            }
        }
    }

    fun save(asset: Asset, car: Car, bytes: ByteArray) = tx.executeWithoutResult {
        val args = mutableMapOf<String,Any>("asset" to asset.asset, "taken" to asset.taken.atOffset(ZoneOffset.UTC),
            "brand" to car.brand, "plate" to car.plate, "jpeg" to bytes)
        val gps = asset.gps?.takeIf { it.valid() }
        val candidates = db.query("""select i.id,i.brand,i.plate,i.taken as started,
            p.taken,p.latitude,p.longitude from incident i
            join photo p on p.incident_id=i.id
            where i.state='REVIEW' and i.taken between :taken - interval '60 minutes' and :taken + interval '60 minutes'
            and not exists (select 1 from photo later where later.incident_id=i.id
                and later.taken > :taken + interval '60 minutes')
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
            val result = post("https://api.pushover.net/1/messages.json",body,Duration.ofMinutes(2),"application/x-www-form-urlencoded")
            check(json.readTree(result).path("status").asInt() == 1)
            db.update("update incident set notified=true where id=:id",mapOf("id" to id))
        } catch (_: Exception) { log.error("Pushover #$id nie powiódł się. Ponowię.") }
    }
}
