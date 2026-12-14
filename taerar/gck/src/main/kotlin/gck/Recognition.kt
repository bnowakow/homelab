package gck

import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RestController

@RestController
class RecognitionPanel(private val worker: Worker) {
    /** Fills an empty brand and plate of a REVIEW case. Existing values are never overwritten. */
    @PostMapping("/queue/{id}/recognize")
    fun recognize(@PathVariable id: Long) = worker.recognizeIncident(id)
}
