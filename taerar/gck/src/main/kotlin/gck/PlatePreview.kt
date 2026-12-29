package gck

import org.springframework.http.HttpStatus
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController
import org.springframework.web.server.ResponseStatusException
import tools.jackson.databind.ObjectMapper
import java.nio.file.Files

data class PlateRegion(val text: String, val confidence: Double, val x: Double, val y: Double,
                       val width: Double, val height: Double)

data class PlateCrop(val asset: String, val x: Double, val y: Double, val width: Double, val height: Double)

@RestController
class PlatePreview(private val db: NamedParameterJdbcTemplate, private val json: ObjectMapper) {
    // Only keep coordinates and OCR candidates, never the JPEG. Photos have immutable asset IDs.
    private val cache = LinkedHashMap<String,List<PlateRegion>>(128, 0.75f, true)

    @GetMapping("/plate-regions")
    @Synchronized
    fun regions(@RequestParam asset: String): List<PlateRegion> {
        cache[asset]?.let { return it }
        val jpeg = db.query("select jpeg from photo where asset=:asset",mapOf("asset" to asset)) { rs,_ ->
            rs.getBytes(1)
        }.singleOrNull() ?: throw ResponseStatusException(HttpStatus.NOT_FOUND)
        val regions = json.readValue(readPhoto(jpeg, "--regions"), Array<PlateRegion>::class.java).toList()
        if (cache.size >= 128) cache.remove(cache.keys.first())
        cache[asset] = regions
        return regions
    }

    @PostMapping("/queue/{id}/recognize-plate-crop")
    fun recognizeCrop(@PathVariable id: Long, @RequestBody crop: PlateCrop): Map<String,String> {
        val coords = listOf(crop.x,crop.y,crop.width,crop.height)
        if (coords.any { it !in 0.0..1.0 } || crop.width <= 0 || crop.height <= 0 ||
            crop.x + crop.width > 1.000000001 || crop.y + crop.height > 1.000000001)
            throw ResponseStatusException(HttpStatus.BAD_REQUEST)
        val jpeg = db.query("""select p.jpeg from photo p join incident i on i.id=p.incident_id
            where p.asset=:asset and i.id=:id and i.state='REVIEW'""",mapOf("asset" to crop.asset,"id" to id)) { rs,_ ->
            rs.getBytes(1)
        }.singleOrNull() ?: throw ResponseStatusException(HttpStatus.NOT_FOUND)
        val result = json.readValue(readPhoto(jpeg,"--crop",*coords.map { it.toString() }.toTypedArray()), TextReading::class.java)
        audit(db,"incident.recognize_plate_crop",id)
        return mapOf("plate" to result.plate)
    }

    private fun readPhoto(jpeg: ByteArray, vararg args: String): String {
        val file = Files.createTempFile("gck-plate-", ".jpg")
        try {
            Files.write(file, jpeg)
            return command("build/ocr",file.toString(),*args)
        } finally {
            Files.deleteIfExists(file)
        }
    }
}
