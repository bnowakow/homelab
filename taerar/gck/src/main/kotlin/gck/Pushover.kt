package gck

import org.slf4j.LoggerFactory
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component
import org.springframework.util.LinkedMultiValueMap
import org.springframework.http.MediaType
import org.springframework.http.client.SimpleClientHttpRequestFactory
import org.springframework.web.client.RestClient
import tools.jackson.databind.ObjectMapper
import java.net.URI

private fun pushoverTimeout(value: String): Int = when {
    value.endsWith("ms") -> value.removeSuffix("ms").toInt()
    value.endsWith("s") -> Math.multiplyExact(value.removeSuffix("s").toInt(), 1000)
    else -> error("Pushover timeout must use ms or s")
}.also { require(it > 0) }

@Component
class Pushover(private val json: ObjectMapper) {
    private val settings get() = config
    val enabled get() = settings.getOrDefault("APP_NOTIFICATIONS_ENABLED", "true").toBoolean()
    private val token get() = settings["APP_NOTIFICATIONS_PUSHOVER_APP_TOKEN"].orEmpty()
        .ifBlank { settings["PUSHOVER_TOKEN"].orEmpty() }
    private val user get() = settings["PUSHOVER_USER"].orEmpty()
    val configured get() = token.isNotBlank() && user.isNotBlank()

    private val client by lazy {
        val uri = URI(settings.getOrDefault("APP_NOTIFICATIONS_PUSHOVER_BASE_URL", "https://api.pushover.net"))
        require(uri.scheme == "https" && uri.host == "api.pushover.net" && uri.userInfo == null &&
            uri.path in listOf("", "/") && uri.query == null && uri.fragment == null)
        RestClient.builder().baseUrl(uri.toString().trimEnd('/')).requestFactory(
            SimpleClientHttpRequestFactory().apply {
                setConnectTimeout(pushoverTimeout(settings.getOrDefault("APP_NOTIFICATIONS_PUSHOVER_CONNECT_TIMEOUT", "3s")))
                setReadTimeout(pushoverTimeout(settings.getOrDefault("APP_NOTIFICATIONS_PUSHOVER_READ_TIMEOUT", "5s")))
            }
        ).build()
    }

    fun send(title: String, message: String) {
        val form = LinkedMultiValueMap<String, String>().apply {
            add("token", token)
            add("user", user)
            add("title", title)
            add("message", message)
            settings["PUSHOVER_DEVICE"]?.takeIf { it.isNotBlank() }?.let { add("device", it) }
        }
        val response = client.post().uri("/1/messages.json").contentType(MediaType.APPLICATION_FORM_URLENCODED)
            .body(form).retrieve().body(String::class.java)
        check(response != null && json.readTree(response).path("status").asInt() == 1)
    }
}

@Component
class ActionNotifications(private val db: NamedParameterJdbcTemplate, private val pushover: Pushover) {
    private val log = LoggerFactory.getLogger(javaClass)
    private var missingSettingsLogged = false

    @Scheduled(fixedDelay = 60000, initialDelay = 10000)
    fun sendPending() {
        if (!pushover.enabled) return
        if (!pushover.configured) {
            if (!missingSettingsLogged) {
                log.warn("Powiadomienia GCK czekają na token aplikacji i klucz odbiorcy PUSHOVER_USER.")
                missingSettingsLogged = true
            }
            return
        }

        val incidents = db.query("""select id,state,revision from incident
            where (state='REVIEW' and not notified) or (state='ERROR' and not error_notified)
            order by case when state='ERROR' then 0 else 1 end, id limit 10""",
            emptyMap<String, Any>()) { rs,_ ->
            Triple(rs.getLong("id"), rs.getString("state"), rs.getLong("revision"))
        }
        for ((id, state, revision) in incidents) {
            val review = state == "REVIEW"
            val message = if (review) "Sprawa #$id. Zweryfikuj zdjęcia i wybierz zatokę w panelu na Macu."
                else "Sprawa #$id. Przygotowanie zgłoszenia zatrzymało się. Otwórz sprawę w panelu na Macu."
            if (!deliver(if (review) "GCK · Auto do weryfikacji" else "GCK · Błąd przygotowania", message)) return
            val flag = if (review) "notified" else "error_notified"
            db.update("update incident set $flag=true where id=:id and state=:state and revision=:revision",
                mapOf("id" to id, "state" to state, "revision" to revision))
        }
        val alerts = db.queryForList("select key from notice where not notified order by raised,key limit 10",
            emptyMap<String, Any>(), String::class.java)
        for (key in alerts.filterNotNull()) {
            val message = when {
                key == "recognition" -> "Rozpoznawanie zdjęć wymaga uwagi. Sprawdź komunikat w panelu na Macu."
                key.startsWith("archive-") -> "Archiwizacja zdjęć wymaga uwagi. Sprawdź komunikat w panelu na Macu."
                key.startsWith("reconcile-") -> "Potwierdzenie wysyłki wymaga uwagi. Sprawdź komunikat w panelu na Macu."
                else -> "Otwórz panel GCK na Macu i sprawdź komunikat."
            }
            if (!deliver("GCK · Potrzebna reakcja", message)) return
            db.update("update notice set notified=true where key=:key", mapOf("key" to key))
        }
    }

    private fun deliver(title: String, message: String): Boolean = try {
        pushover.send(title, message)
        true
    } catch (_: Exception) {
        log.warn("Pushover nie potwierdził dostarczenia. Aplikacja ponowi próbę.")
        false
    }
}
