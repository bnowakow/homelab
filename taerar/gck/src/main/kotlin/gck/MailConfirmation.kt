package gck

import java.time.Instant
import java.time.LocalDate
import java.time.format.DateTimeFormatter

data class GckMail(val number: Long, val received: String, val body: String)

data class GckMailRead(val messages: List<GckMail> = emptyList(), val scanned: Int = 0,
                       val errorStage: String? = null, val errorCode: Int? = null)

fun matchesGckMail(mail: GckMail, since: Instant, observed: Instant, plate: String): Boolean =
    gckMailMismatch(mail, since, observed, plate) == null

fun gckMailMismatch(mail: GckMail, since: Instant, observed: Instant, plate: String): String? {
    if (mail.number <= 0 || plate.isBlank()) return "missing-id-or-case-plate"
    val received = runCatching { Instant.parse(mail.received) }.getOrNull() ?: return "invalid-received-time"
    if (received.isBefore(since) || received.isAfter(Instant.now())) return "outside-time-window"
    val plates = Regex("""(?im)^\h*Numer rejestracyjny(?: pojazdu)?\h*:\h*([^\r\n]+)$""")
        .findAll(mail.body).map { normalize(it.groupValues[1]) }.toSet()
    val dates = Regex("""(?im)^\h*Data (?:wykroczenia|zdarzenia)\h*:\h*(\d{2}\.\d{2}\.\d{4})\h*$""")
        .findAll(mail.body).map { it.groupValues[1] }.toSet()
    val expectedDate = LocalDate.ofInstant(observed,warsaw).format(DateTimeFormatter.ofPattern("dd.MM.yyyy"))
    return when {
        plates.isEmpty() -> "missing-mail-plate"
        dates.isEmpty() -> "missing-mail-incident-date"
        plates != setOf(normalize(plate)) -> "plate-mismatch"
        dates != setOf(expectedDate) -> "date-mismatch"
        else -> null
    }
}
