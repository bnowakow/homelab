package gck

import org.slf4j.LoggerFactory
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import tools.jackson.databind.ObjectMapper
import java.io.File
import java.nio.file.Files
import java.util.concurrent.TimeUnit

@Component
class Portal(private val db: NamedParameterJdbcTemplate, private val json: ObjectMapper) {
    private val log = LoggerFactory.getLogger(javaClass)
    private var browser: Process? = null

    fun prepare() {
        if (browser?.isAlive == true) return
        db.update("update incident set state='ERROR',revision=revision+1 where state='OPENING'",emptyMap<String,Any>())
        val row = db.query("""update incident set state='OPENING',revision=revision+1 where id=(
            select id from incident where state='READY' and not exists(select 1 from incident where state='DRAFT')
            order by taken,id limit 1 for update skip locked) returning *""",emptyMap<String,Any>()) { rs,_ ->
            mapOf("id" to rs.getLong("id"),"date" to local(rs.getTimestamp("taken").toInstant(),"yyyy-MM-dd"),
                "hours" to rs.getString("hours"),"plate" to rs.getString("plate"),"brand" to rs.getString("brand"),
                "building" to rs.getString("building"),"side" to side(rs.getInt("bay")))
        }.singleOrNull() ?: return
        val id = row.getValue("id")
        val dir = Files.createTempDirectory("gck-draft").toFile()
        var retained = false
        try {
            val files = db.query("select jpeg from photo where incident_id=:id and selected order by taken,asset",mapOf("id" to id)) { rs,i ->
                File(dir,"photo-$i.jpg").apply { writeBytes(rs.getBytes(1)) }.absolutePath
            }
            check(files.size in 1..5)
            val signal = File(dir,"ready")
            val process = ProcessBuilder("../../../cozadzban_non-public/.venv/bin/python3","-B","mac/draft.py",dir.path)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start()
            browser = process
            process.outputStream.bufferedWriter().use { it.write(json.writeValueAsString(row + ("files" to files))) }
            repeat(180) {
                if (signal.exists()) {
                    db.update("update incident set state='DRAFT',revision=revision+1 where id=:id",mapOf("id" to id))
                    // A plain file input may read the bytes only on manual submission.
                    process.onExit().thenRun { dir.deleteRecursively() }
                    retained = true
                    log.info("Szkic #$id otwarty w Chrome")
                    return
                }
                check(!process.waitFor(1,TimeUnit.SECONDS))
            }
            error("Chrome timeout")
        } catch (_: Exception) {
            browser?.destroy()
            db.update("update incident set state='ERROR',revision=revision+1 where id=:id",mapOf("id" to id))
            log.error("Nie przygotowano szkicu #$id. Sprawdź etap w logu i wróć do weryfikacji.")
            error("GCK draft failed")
        } finally { if (!retained) dir.deleteRecursively() }
    }
}
