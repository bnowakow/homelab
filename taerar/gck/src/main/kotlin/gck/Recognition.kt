package gck

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.RestController

@RestController
class RecognitionPanel(private val worker: Worker, private val db: NamedParameterJdbcTemplate) {
    /** Fills an empty brand and plate of a REVIEW case. Existing values are never overwritten, except the plate with freshPlate=true. */
    @PostMapping("/queue/{id}/recognize")
    fun recognize(@PathVariable id: Long, @RequestParam(defaultValue = "false") freshPlate: Boolean) =
        worker.recognizeIncident(id,freshPlate).also {
        audit(db,"incident.recognize",id,mapOf("brand" to it["brand"],"freshPlate" to freshPlate))
    }
}
