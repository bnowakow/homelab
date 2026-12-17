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

/**
 * When the last READY case will have been sent if every one goes out as early as the interval allows.
 * An open draft counts as sent now, so the first READY case waits a full interval after it.
 */
fun readyDoneAt(now: java.time.Instant, lastSent: java.time.Instant?, minutes: Int, ready: Int, busy: Boolean): java.time.Instant? {
    if (ready <= 0) return null
    val gap = java.time.Duration.ofMinutes(minutes.toLong())
    var first = lastSent?.plus(gap)?.takeIf { it.isAfter(now) } ?: now
    if (busy && first.isBefore(now.plus(gap))) first = now.plus(gap)
    return first.plus(gap.multipliedBy((ready - 1).toLong()))
}

@Component
class Portal(private val db: NamedParameterJdbcTemplate, private val json: ObjectMapper,
             private val agents: Agents, private val notices: Notices) {
    private val log = LoggerFactory.getLogger(javaClass)
    private var browser: Process? = null
    private var confirmation: Pair<Long,File>? = null
    private val reconciliationFailures = mutableMapOf<Long,Int>()
    private val reconciliationLastCheck = mutableMapOf<Long,java.time.Instant>()
    private val reconciliationPaused = mutableSetOf<Long>()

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
            // After a failure the case waits until the user dismisses the notice in the panel.
            if (notices.has("archive-$id")) continue
            val assets = db.queryForList("select asset from photo where incident_id=:id",mapOf("id" to id),String::class.java)
            if (assets.isEmpty()) continue
            archivePhotos(id!!,assets.filterNotNull())
        }
    }

    /** Runs the Photos archive app and returns its exit code. */
    private fun photosTool(vararg args: String): Int {
        val process = ProcessBuilder(listOf("build/archive") + args).redirectErrorStream(true)
            .redirectOutput(ProcessBuilder.Redirect.DISCARD).start()
        if (!process.waitFor(200,TimeUnit.SECONDS)) {
            process.destroyForcibly()
            error("Zdjęcia: przekroczono czas")
        }
        return process.exitValue()
    }

    /**
     * Photos steps: move to the archive album, then hide. The tool is run directly first because it is a
     * plain command; Claude and Codex are only a fallback. Success always means the library itself was checked.
     */
    private fun archivePhotos(id: Long, assets: List<String>) {
        val album = config.getValue("ALBUM")
        val args = listOf("build/archive",album) + assets
        // Hidden photos are invisible to PhotoKit while the Hidden album is locked, so a retry that finds
        // nothing (exit 5) counts as done when the photos are no longer in the source album.
        fun movedOut(): Boolean {
            val listed = command("osascript","-l","JavaScript","mac/photos.js",album)
            return assets.none { "\"$it\"" in listed }
        }
        fun verified() = check(movedOut()) { "zdjęcia nadal są w albumie źródłowym" }
        val direct = firstSuccess(listOf<Pair<String,() -> Boolean>>("build/archive" to {
            val code = photosTool(album,*assets.toTypedArray())
            check(code == 0 || (code == 5 && movedOut())) {
                "kod wyjścia $code" + if (code == 3) " (brak dostępu do Zdjęć: uruchom make photos-access)" else ""
            }
            true
        }))
        val task = """Run exactly this command in the current directory, with the album and the ids as separate arguments:
            ${args.joinToString(" ") { "'" + it.replace("'","'\\''") + "'" }}
            It moves the photos of one parking report to the archive album in Apple Photos and hides them.
            Exit codes: 3 no Photos access, 4 album problem, 5 photo not found, 6 change failed, 7 nothing changed.
            Do not retry more than once, do not edit files and do not run other commands. Reply with the exit code only."""
        val result = if (direct is Outcome.Done) direct else
            when (val agent = agents.claudeFirst(task,command = "build/archive") { _ -> verified(); true }) {
                is Outcome.Done -> agent
                is Outcome.Failed -> Outcome.Failed((direct as Outcome.Failed).errors + agent.errors)
            }
        when (result) {
            is Outcome.Done -> {
                db.update("update incident set photos_archived_at=clock_timestamp() where id=:id",mapOf("id" to id))
                log.info("Zdjęcia sprawy #$id przeniesiono do albumu archiwalnego i ukryto ({}).",result.agent)
            }
            is Outcome.Failed -> {
                log.warn("Nie zarchiwizowano zdjęć sprawy #$id: ${result.summary}")
                notices.raise("archive-$id","Zgłoszenie sprawy #$id przyjęte, ale nie udało się przenieść i ukryć jej zdjęć w Apple Photos (" +
                    result.summary + "). Napraw dostęp do Zdjęć (make photos-access) albo przenieś zdjęcia ręcznie do albumu „Parkownie Harmonia ORO AWF” " +
                    "i ukryj je, a potem kliknij „Ponów”.")
            }
        }
    }

    private fun processCleanup(directory: File) {
        val process = browser
        if (process != null && process.isAlive) process.onExit().thenRun { directory.deleteRecursively() }
    }

    /** When the minimum interval since the last attempted or confirmed report ends; null when no limit applies now. */
    fun nextReportAllowed(): java.time.Instant? = db.queryForObject(
        "select max(greatest(sent_at,draft_at)) + make_interval(mins => :minutes) from incident",
        mapOf("minutes" to minimumMinutes(config)), java.sql.Timestamp::class.java)
        ?.toInstant()?.takeIf { it.isAfter(java.time.Instant.now()) }

    fun claim(minutes: Int): Map<String,Any>? {
        require(minutes > 0)
        return db.query("""update incident set state='OPENING', failure_stage=null,error_notified=false,revision=revision+1 where id=(
            select id from incident where state='READY' and not exists(select 1 from incident where state='OPENING')
            and not exists(select 1 from incident where greatest(sent_at,draft_at) > current_timestamp - make_interval(mins => :minutes))
            order by taken,id limit 1 for update skip locked) returning *""",mapOf("minutes" to minutes)) { rs,_ ->
            val street = rs.getString("street")
            mapOf("minutes" to minutes,"id" to rs.getLong("id"),"date" to local(rs.getTimestamp("taken").toInstant(),"yyyy-MM-dd"),
                "hours" to rs.getString("hours"),"plate" to rs.getString("plate"),"brand" to rs.getString("brand"),
                "street" to street.orEmpty(),
                "building" to rs.getString(if (street == null) "building" else "custom_building"),
                "side" to if (street == null) side(rs.getInt("bay")) else "")
        }.singleOrNull()
    }

    /** Why nothing would be prepared right now, or null when the next READY case may start. */
    fun waitingReason(): String? {
        if (browser?.isAlive == true || confirmation != null) return "Trwa przygotowanie zgłoszenia lub sprawdzanie historii GCK."
        val ready = db.queryForObject("select count(*) from incident where state='READY'",emptyMap<String,Any>(),Long::class.java) ?: 0L
        if (ready == 0L) return "Brak spraw gotowych do przygotowania."
        val left = db.queryForObject("""select coalesce(ceil(extract(epoch from (max(greatest(sent_at,draft_at)) + make_interval(mins => :minutes) - clock_timestamp())) / 60), 0)
            from incident""",mapOf("minutes" to minimumMinutes(config)),Long::class.java) ?: 0L
        return if (left > 0) "Ostatnia próba wysyłki była niedawno. Następne za około $left min." else null
    }

    fun readyCount(): Long = db.queryForObject("select count(*) from incident where state='READY'",emptyMap<String,Any>(),Long::class.java) ?: 0L

    fun readyDoneAt(): java.time.Instant? {
        val busy = browser?.isAlive == true || confirmation != null || (db.queryForObject(
            "select count(*) from incident where state='OPENING'",emptyMap<String,Any>(),Long::class.java) ?: 0L) > 0
        val lastSent = db.queryForObject("select max(greatest(sent_at,draft_at)) from incident",emptyMap<String,Any>(),java.sql.Timestamp::class.java)?.toInstant()
        return readyDoneAt(java.time.Instant.now(),lastSent,minimumMinutes(config),readyCount().toInt(),busy)
    }

    /** Called every minute: starts the next READY case as soon as the minimum interval has passed. */
    @Synchronized
    fun prepareIfDue() {
        reconcileInterruptedDraft()
        if (waitingReason() == null) prepare()
    }

    /**
     * A restart or crash can leave a DRAFT without its browser process, and then nothing would ever go out.
     * Read the GCK history: an accepted report is recorded as SENT, otherwise the case goes back to READY
     * after a successful check with no match. Retry failed reads on later cycles before asking the user.
     */
    @Synchronized
    fun reconcileInterruptedDraft() {
        if (browser?.isAlive == true || confirmation != null) return
        val drafts = db.query("""select id,revision,taken,plate,coalesce(draft_at,current_timestamp - interval '12 hours') as since
            from incident where state='DRAFT' order by draft_at nulls first,id""", emptyMap<String,Any>()) { rs,_ ->
            DraftCheck(rs.getLong("id"),rs.getLong("revision"),rs.getTimestamp("since").toInstant(),
                rs.getTimestamp("taken").toInstant(),rs.getString("plate"))
        }
        val pendingIds = drafts.map { it.id }.toSet()
        reconciliationFailures.keys.retainAll(pendingIds)
        reconciliationLastCheck.keys.retainAll(pendingIds)
        reconciliationPaused.retainAll(pendingIds)
        var mailCandidates = emptyList<GckMail>()
        if (drafts.isNotEmpty() && config["GCK_APPLE_MAIL_CONFIRMATION"].toBoolean()) {
            val read = runCatching {
                val since = drafts.minOf { it.since }
                json.readValue(command("osascript","-l","JavaScript","mac/gck-mail.js",since.toString()),
                    GckMailRead::class.java)
            }.onFailure { log.warn("Apple Mail GCK: nie udało się uruchomić lub odczytać adaptera ({})",
                it.javaClass.simpleName) }.getOrNull()
            if (read?.errorStage != null) {
                val stage = read.errorStage.takeIf { it in setOf("application","not-running","inbox","query","metadata","content") }
                log.warn("Apple Mail GCK: etap={}, kod={}",stage ?: "unknown",read.errorCode)
            }
            if (read != null && read.errorStage == null) {
                mailCandidates = read.messages
                log.info("Apple Mail GCK: sprawdzono {} wiadomości, {} potwierdzeń, {} spraw w weryfikacji.",
                    read.scanned,read.messages.size,drafts.size)
                val matches = read.messages.distinct().mapNotNull { mail ->
                    val evaluations = drafts.map { it to gckMailMismatch(mail,it.since,it.observed,it.plate) }
                    val matching = evaluations.filter { it.second == null }
                    if (matching.size != 1) {
                        val reasons = evaluations.mapNotNull { it.second }.groupingBy { it }.eachCount()
                        log.info("Apple Mail GCK: pominięto potwierdzenie, pasujące sprawy={}, przyczyny={}",
                            matching.size,reasons)
                    }
                    matching.singleOrNull()?.let { it.first to mail.number }
                }.groupBy({ it.first }, { it.second })
                for ((draft, numbers) in matches) {
                    val number = numbers.distinct().singleOrNull()
                    if (number == null) {
                        log.warn("Apple Mail GCK: kilka numerów pasuje do sprawy #{}.",draft.id)
                        continue
                    }
                    val updated = db.update("""update incident set state='SENT',
                        sent_at=clock_timestamp(),gck_report=:number,revision=revision+1
                        where id=:id and revision=:revision and state='DRAFT'
                        and not exists (select 1 from incident where gck_report=:number)""",
                        mapOf("id" to draft.id,"revision" to draft.revision,"number" to number))
                    if (updated == 1) {
                        notices.clear("reconcile-${draft.id}")
                        log.info("Potwierdzono sprawę #{} na podstawie Apple Mail.",draft.id)
                        return
                    }
                }
            }
        }
        val (id, revision, since, observed) = drafts.asSequence().filter {
            it.id !in reconciliationPaused || !notices.has("reconcile-${it.id}")
        }.minByOrNull { reconciliationLastCheck[it.id] ?: java.time.Instant.MIN } ?: return
        reconciliationLastCheck[id] = java.time.Instant.now()
        val key = "reconcile-$id"
        reconciliationPaused.remove(id)
        val args = mapOf("id" to id,"revision" to revision)
        val directory = Files.createTempDirectory("gck-reconcile").toFile()
        val output = File(directory,"result.txt")
        try {
            val files = db.query("select jpeg from photo where incident_id=:id and selected order by taken,asset",args) { rs,i ->
                File(directory,"photo-$i.jpg").apply { writeBytes(rs.getBytes(1)) }.absolutePath
            }
            val process = ProcessBuilder("../../../cozadzban_non-public/.venv/bin/python3","-B","mac/draft.py","--reconcile")
                .redirectError(ProcessBuilder.Redirect.INHERIT).redirectOutput(output).start()
            val candidates = mailCandidates.filter {
                val received = runCatching { java.time.Instant.parse(it.received) }.getOrNull()
                received != null && !received.isBefore(since) && it.number > 0
            }.sortedBy { it.received }.map { it.number }.distinct().take(12)
            log.info("GCK #{}: {} kandydatów z Apple Mail do porównania zdjęć.", id, candidates.size)
            process.outputStream.bufferedWriter().use {
                it.write(json.writeValueAsString(mapOf("id" to id,"files" to files,"since" to since.toString(),
                    "observed" to observed.toString(),"mailCandidates" to candidates)))
            }
            if (!process.waitFor(30,TimeUnit.MINUTES)) {
                process.destroyForcibly()
                error("Timeout")
            }
            check(process.exitValue() == 0) { "kod ${process.exitValue()}" }
            val result = output.readText().trim()
            val number = result.toLongOrNull()?.takeIf { it > 0 }
            val updated = if (number != null) {
                db.update("""update incident set state='SENT',sent_at=coalesce(sent_at,clock_timestamp()),
                    gck_report=:number,revision=revision+1
                    where id=:id and revision=:revision and state='DRAFT' and gck_report is null""",args + ("number" to number))
            } else {
                check(result == "NO_MATCH") { "nieczytelny wynik porównania historii" }
                db.update("""update incident set state='READY',revision=revision+1
                    where id=:id and revision=:revision and state='DRAFT'""",args)
            }
            reconciliationFailures.remove(id)
            if (updated == 1) notices.clear(key)
        } catch (error: Exception) {
            val attempts = reconciliationFailures.getOrDefault(id,0) + 1
            reconciliationFailures[id] = attempts
            log.warn("Nie sprawdzono historii GCK dla sprawy #{} (próba {}): {}",id,attempts,error.message)
            if (attempts >= 3 && db.queryForObject("""select exists(select 1 from incident
                    where id=:id and revision=:revision and state='DRAFT')""",args,Boolean::class.java) == true) {
                reconciliationFailures.remove(id)
                reconciliationPaused.add(id)
                notices.raise(key,"Po trzech próbach nie udało się potwierdzić zapisu sprawy #$id w GCK. " +
                    "Sprawdź „Moje zgłoszenia”. Kliknij „Zamknij”, aby wznowić automatyczne sprawdzanie.")
            }
        } finally { directory.deleteRecursively() }
    }

    private data class DraftCheck(val id: Long, val revision: Long, val since: java.time.Instant,
                                  val observed: java.time.Instant, val plate: String)

    @Synchronized
    fun prepare() {
        if (browser?.isAlive == true || confirmation != null) return
        // OPENING without a live browser process means the service was restarted while the form was being prepared.
        // Nothing was submitted at that point, so the case simply waits again instead of showing a vague error.
        db.update("update incident set state='READY',failure_stage=null,revision=revision+1 where state='OPENING'",emptyMap<String,Any>())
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
            repeat(900) {
                if (signal.exists()) {
                    db.update("update incident set state='DRAFT',draft_at=clock_timestamp(),revision=revision+1 where id=:id",mapOf("id" to id))
                    // Keep the photos until the browser has finished checking the report.
                    confirmation = id to dir
                    retained = true
                    log.info("Szkic #$id przygotowany w tle")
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
