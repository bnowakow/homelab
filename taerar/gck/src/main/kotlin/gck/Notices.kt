package gck

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RestController

/** Errors the user has to see in the panel and can react to. */
@Component
class Notices(private val db: NamedParameterJdbcTemplate) {
    fun raise(key: String, message: String) {
        db.update("""insert into notice(key,message) values(:key,:message)
            on conflict (key) do update set message=:message, raised=clock_timestamp()""",
            mapOf("key" to key, "message" to message))
    }

    fun clear(key: String) {
        db.update("delete from notice where key=:key", mapOf("key" to key))
    }

    fun has(key: String) = db.queryForObject("select exists(select 1 from notice where key=:key)",
        mapOf("key" to key), Boolean::class.java) == true

    fun list(): List<Map<String, Any?>> = db.query("select key,message,raised from notice order by raised,key",
        emptyMap<String, Any>()) { rs, _ ->
        mapOf("key" to rs.getString("key"), "message" to rs.getString("message"),
            "raised" to local(rs.getTimestamp("raised").toInstant(), "dd.MM.yyyy HH:mm"))
    }
}

@RestController
class NoticePanel(private val notices: Notices, private val db: org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate) {
    @GetMapping("/notices")
    fun list() = notices.list()

    /** Dismissing an archive notice also lets the app retry that case. */
    @PostMapping("/notices/{key}/dismiss")
    fun dismiss(@PathVariable key: String) {
        notices.clear(key)
        audit(db,"notice.dismiss",null,mapOf("key" to key))
    }
}
