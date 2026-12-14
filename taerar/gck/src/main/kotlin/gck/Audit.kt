package gck

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import tools.jackson.databind.json.JsonMapper

private val auditJson = JsonMapper.builder().build()

/**
 * Appends one user action to audit_log. Call it inside the transaction that makes the change, so the
 * history and the data cannot disagree. Never put the plate, correspondence address or photos in details.
 */
fun audit(db: NamedParameterJdbcTemplate, action: String, incident: Long? = null, details: Map<String,Any?> = emptyMap()) {
    db.update("insert into audit_log(action,incident_id,details) values(:action,:incident,cast(:details as jsonb))",
        mapOf("action" to action,"incident" to incident,"details" to auditJson.writeValueAsString(details)))
}
