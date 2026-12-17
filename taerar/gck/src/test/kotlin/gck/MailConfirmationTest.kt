package gck

import java.time.Instant
import kotlin.test.Test
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class MailConfirmationTest {
    @Test fun requiresPlateAndLocalIncidentDate() {
        val since = Instant.parse("2026-12-14T12:00:00Z")
        val observed = Instant.parse("2026-12-13T23:30:00Z")
        val mail = GckMail(123, "2026-12-14T12:01:00Z",
            "Numer rejestracyjny: GD 12345\nData wykroczenia: 14.12.2026\n")
        assertTrue(matchesGckMail(mail,since,observed,"GD12345"))
        assertFalse(matchesGckMail(mail,since,observed,"GD54321"))
        assertFalse(matchesGckMail(mail.copy(body="Zgłoszenie #123"),since,observed,"GD12345"))
        assertFalse(matchesGckMail(mail.copy(received="2026-12-14T11:59:00Z"),since,observed,"GD12345"))
    }
}
