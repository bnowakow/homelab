package gck

import org.springframework.http.HttpStatus
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController
import org.springframework.web.server.ResponseStatusException
import tools.jackson.databind.ObjectMapper
import java.nio.file.Files

data class PlateRegion(val text: String, val confidence: Double, val x: Double, val y: Double,
                       val width: Double, val height: Double)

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
        val file = Files.createTempFile("gck-plate-", ".jpg")
        try {
            Files.write(file, jpeg)
            val result = command("build/ocr",file.toString(),"--regions")
            val regions = json.readValue(result, Array<PlateRegion>::class.java).toList()
            if (cache.size >= 128) cache.remove(cache.keys.first())
            cache[asset] = regions
            return regions
        } finally {
            Files.deleteIfExists(file)
        }
    }
}
