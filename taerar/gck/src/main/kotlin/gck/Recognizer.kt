package gck

import org.slf4j.LoggerFactory
import org.springframework.stereotype.Component
import java.util.concurrent.Executors

/**
 * Runs brand and plate recognition for REVIEW cases in the background, one case at a time, because an agent
 * can take minutes (a cold local model load alone takes about two). Failures raise the usual red notice.
 */
@Component
class Recognizer(private val worker: Worker) {
    private val log = LoggerFactory.getLogger(javaClass)
    private val executor = Executors.newSingleThreadExecutor { task -> Thread(task,"recognizer").apply { isDaemon = true } }

    fun enqueue(ids: List<Long>) {
        for (id in ids) executor.execute {
            runCatching { worker.recognizeIncident(id) }
                .onSuccess { log.info("Rozpoznano sprawę #{} po rozdzieleniu: marka {}",id,it["brand"].toString().ifBlank { "brak" }) }
                .onFailure { log.warn("Nie rozpoznano sprawy #{} po rozdzieleniu: {}",id,it.javaClass.simpleName) }
        }
    }
}
