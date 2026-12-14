package gck

import org.springframework.beans.factory.annotation.Value
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

/** The build shown in the lower left corner of every page. The values are filled in by processResources. */
@RestController
class VersionPanel(
    @Value("\${app.build.version:dev}") private val version: String,
    @Value("\${app.build.commit:unknown}") private val commit: String,
    @Value("\${app.build.timestamp:}") private val timestamp: String
) {
    @GetMapping("/version")
    fun version() = mapOf("version" to version,"commit" to commit,"built" to timestamp,
        "display" to if (commit.isBlank() || commit == "unknown" || commit.startsWith("\${")) version else "$version+$commit")
}
