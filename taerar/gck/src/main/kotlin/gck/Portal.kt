package gck

import org.slf4j.LoggerFactory
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import tools.jackson.databind.ObjectMapper
import java.io.File
import java.nio.file.Files
import java.util.concurrent.TimeUnit

fun minimumMinutes(settings: Map<String,String>): Int {
    val value = settings.getOrDefault("GCK_MIN_INTERVAL_MINUTES", "65").toIntOrNull()
    require(value != null && value > 0) { "GCK_MIN_INTERVAL_MINUTES musi być dodatnią liczbą całkowitą" }
    return value
}

@Component
class Portal(private val db: NamedParameterJdbcTemplate, private val json: ObjectMapper) {
    private val log = LoggerFactory.getLogger(javaClass)
    private var browser: Process? = null
    private var confirmation: Pair<Long,File>? = null

    @Volatile final var nextArchive: java.time.Instant? = null
        private set

    @org.springframework.scheduling.annotation.Scheduled(fixedDelay = 15000)
    fun archiveOnSchedule() {
        nextArchive = null
        try {
            archiveConfirmed()
        } finally {
            nextArchive = java.time.Instant.now().plusSeconds(15)
        }
    }

    private fun archiveConfirmed() {
        confirmation?.let { (id, directory) ->
            val marker = File(directory,"confirmed")
            val number = if (marker.isFile) marker.readText().trim().toLongOrNull() else null
            if (number != null) {
                db.update("""update incident set state='SENT', sent_at=coalesce(sent_at,clock_timestamp()),
                    gck_report=:number, revision=revision+1 where id=:id and state in ('DRAFT','SENT')
                    and gck_report is null""",mapOf("id" to id,"number" to number))
                processCleanup(directory)
                confirmation = null
            } else if (browser?.isAlive == false) {
                confirmation = null
            }
            if (browser?.isAlive == false) directory.deleteRecursively()
        }
        val ids = db.queryForList("""select id from incident where state='SENT' and gck_report is not null
            and photos_archived_at is null order by id""",emptyMap<String,Any>(),Long::class.java)
        for (id in ids) {
            val assets = db.queryForList("select asset from photo where incident_id=:id",mapOf("id" to id),String::class.java)
            if (assets.isEmpty()) continue
            try {
                val task = ProcessBuilder(listOf("build/archive",config.getValue("ALBUM")) + assets)
                    .redirectErrorStream(true).redirectOutput(ProcessBuilder.Redirect.DISCARD).start()
                if (!task.waitFor(90,TimeUnit.SECONDS)) {
                    task.destroyForcibly()
                    error("Photos timeout")
                }
                check(task.exitValue()==0) { "Photos exit ${task.exitValue()}" }
                db.update("update incident set photos_archived_at=clock_timestamp() where id=:id",mapOf("id" to id))
                log.info("Zdjęcia sprawy #$id przeniesiono do albumu archiwalnego i ukryto.")
            } catch (error: Exception) {
                log.warn("Nie zarchiwizowano zdjęć sprawy #$id: ${error.message}")
            }
        }
    }

    private fun processCleanup(directory: File) {
        val process = browser
        if (process != null && process.isAlive) process.onExit().thenRun { directory.deleteRecursively() }
    }

    fun claim(minutes: Int): Map<String,Any>? {
        require(minutes > 0)
        return db.query("""update incident set state='OPENING', failure_stage=null,revision=revision+1 where id=(
            select id from incident where state='READY' and not exists(select 1 from incident where state='DRAFT')
            and not exists(select 1 from incident where sent_at > current_timestamp - make_interval(mins => :minutes))
            order by taken,id limit 1 for update skip locked) returning *""",mapOf("minutes" to minutes)) { rs,_ ->
            mapOf("minutes" to minutes,"id" to rs.getLong("id"),"date" to local(rs.getTimestamp("taken").toInstant(),"yyyy-MM-dd"),
                "hours" to rs.getString("hours"),"plate" to rs.getString("plate"),"brand" to rs.getString("brand"),
                "building" to rs.getString("building"),"side" to side(rs.getInt("bay")))
        }.singleOrNull()
    }

    fun prepare() {
        if (browser?.isAlive == true || confirmation != null) return
        db.update("update incident set state='ERROR',revision=revision+1 where state='OPENING'",emptyMap<String,Any>())
        val row = claim(minimumMinutes(config)) ?: return
        val id = row.getValue("id") as Long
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
                    confirmation = id to dir
                    retained = true
                    log.info("Szkic #$id otwarty w Chrome")
                    return
                }
                if (process.waitFor(1,TimeUnit.SECONDS)) {
                    check(process.exitValue() == 75)
                    db.update("update incident set state='READY',revision=revision+1 where id=:id",mapOf("id" to id))
                    log.info("Niedawne zgłoszenie na koncie GCK. Szkic #$id czeka na kolejny cykl.")
                    return
                }
            }
            error("Chrome timeout")
        } catch (_: Exception) {
            browser?.destroy()
            val marker = File(dir,"failed-stage")
            val stage = if (marker.isFile) marker.readText().take(80) else "uruchamianie Chrome"
            db.update("update incident set state='ERROR',failure_stage=:stage,revision=revision+1 where id=:id",
                mapOf("id" to id,"stage" to stage))
            log.error("Nie przygotowano szkicu #$id. Sprawdź etap w logu i wróć do weryfikacji.")
            error("GCK draft failed")
        } finally { if (!retained) dir.deleteRecursively() }
    }
}
