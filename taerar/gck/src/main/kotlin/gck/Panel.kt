package gck

import jakarta.servlet.FilterChain
import jakarta.servlet.http.HttpServletRequest
import jakarta.servlet.http.HttpServletResponse
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import org.springframework.transaction.annotation.Transactional
import org.springframework.web.bind.annotation.*
import org.springframework.web.filter.OncePerRequestFilter
import org.springframework.web.server.ResponseStatusException
import org.springframework.http.HttpStatus
import java.time.Instant
import java.time.format.DateTimeFormatter

val bays = mapOf(1 to listOf("33"), 2 to listOf("35"), 3 to listOf("37"),
    4 to listOf("21"), 5 to listOf("19"), 6 to listOf("19"))
fun side(bay: Int) = when(bay) { 5 -> "od wschodu"; 6 -> "od południa"; else -> "" }
fun local(t: Instant, pattern: String) = DateTimeFormatter.ofPattern(pattern).withZone(warsaw).format(t)

@Component
class LocalOnly : OncePerRequestFilter() {
    override fun doFilterInternal(req: HttpServletRequest, res: HttpServletResponse, chain: FilterChain) {
        val host = "127.0.0.1:8876"
        if (req.getHeader("Host") != host || (req.method != "GET" && req.getHeader("Origin") != "http://$host")) {
            res.sendError(403)
            return
        }
        res.setHeader("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        res.setHeader("Cache-Control","no-store")
        chain.doFilter(req,res)
    }
}

data class Decision(val revision: Long, val action: String, val brand: String="", val plate: String="",
                    val bay: Int=0, val building: String="", val hours: String="", val photos: List<String> = emptyList(),
                    val confirmed: Boolean=false, val target: Long=0, val reason: String="",
                    val street: String="", val description: String?=null)

fun valid(d: Decision, customLocation: Boolean = false) = d.confirmed &&
    (customLocation || d.building in bays[d.bay].orEmpty()) &&
    d.brand.trim().length in 1..60 && normalize(d.plate).length in 1..16 &&
    (d.description == null || d.description.trim().length in 1..4000) &&
    d.hours.isNotBlank() && d.hours.length <= 60 && d.photos.distinct().size in 1..5 && d.photos.distinct()==d.photos

@RestController
class Panel @org.springframework.beans.factory.annotation.Autowired constructor(
    private val db: NamedParameterJdbcTemplate, private val recognizer: Recognizer?) {
    constructor(db: NamedParameterJdbcTemplate) : this(db,null)

    @GetMapping("/queue/status")
    fun status(): List<Map<String,Any?>> = db.query("""
        with throttle as (
            select max(greatest(sent_at,draft_at)) + make_interval(mins => :minutes) as until_at from incident
        )
        select id, state, photos_archived_at is not null as archived, brand, brand_source, plate, bay, street, custom_building, taken, failure_stage, hidden_reason,
            case when state='READY' then row_number() over (partition by state order by taken,id) end as position,
            case when state='READY' and until_at > current_timestamp then until_at end as blocked_until
        from incident cross join throttle where state not in ('SENT','SKIP') or (state='SENT' and gck_report is not null)
        order by case state when 'DRAFT' then 0 when 'OPENING' then 1 when 'READY' then 2
            when 'ERROR' then 3 when 'SENT' then 5 else 4 end, (photos_archived_at is not null), taken,id
    """, mapOf("minutes" to minimumMinutes(config))) { rs,_ ->
        mapOf("id" to rs.getLong("id"), "state" to rs.getString("state").let { if (it == "SENT") (if (rs.getBoolean("archived")) "DONE" else "PHOTOS") else it },
            "brand" to rs.getString("brand"), "brandSource" to rs.getString("brand_source"),
            "plate" to rs.getString("plate"), "bay" to rs.getObject("bay"),
            "street" to rs.getString("street"), "customBuilding" to rs.getString("custom_building"),
            "taken" to local(rs.getTimestamp("taken").toInstant(),"dd.MM.yyyy HH:mm"),
            "failureStage" to rs.getString("failure_stage"), "hiddenReason" to rs.getString("hidden_reason"), "position" to rs.getObject("position"),
            "blockedUntil" to rs.getTimestamp("blocked_until")?.let { local(it.toInstant(),"dd.MM.yyyy HH:mm:ss") })
    }

    @GetMapping("/queue")
    fun list(): Map<String,Any> {
        val rows = db.query("""select * from incident where state not in ('SENT','SKIP')
            or (state='SENT' and gck_report is not null)
            order by taken,id""",emptyMap<String,Any>()) { rs,_ ->
            val id = rs.getLong("id")
            val photos = db.query("select asset,taken,selected,latitude,longitude,octet_length(jpeg)>200000000 as oversized from photo where incident_id=:id order by taken,asset",mapOf("id" to id)) { p,_ ->
                val t = p.getTimestamp("taken").toInstant()
                mapOf("asset" to p.getString("asset"),"date" to local(t,"dd.MM.yyyy HH:mm:ss"),"selected" to p.getBoolean("selected"),"gps" to p.gps(),"oversized" to p.getBoolean("oversized"))
            }
            mapOf("id" to id,"state" to rs.getString("state").let { if (it == "SENT") (if (rs.getTimestamp("photos_archived_at") != null) "DONE" else "PHOTOS") else it },"revision" to rs.getLong("revision"),
                "failureStage" to (rs.getString("failure_stage") ?: ""), "hiddenReason" to rs.getString("hidden_reason"), "brand" to rs.getString("brand"),"brandSource" to rs.getString("brand_source"),"plate" to rs.getString("plate"),"bay" to rs.getInt("bay"),
                "building" to rs.getString("building"),"street" to rs.getString("street"),
                "customBuilding" to rs.getString("custom_building"),"hours" to rs.getString("hours"),"description" to rs.getString("description"),"photos" to photos)
        }
        return mapOf("rows" to rows, "bays" to bays.flatMap { (bay, numbers) -> numbers.map {
            mapOf("bay" to bay,"building" to it,"side" to side(bay))
        } }, "defaults" to config.filterKeys { it in setOf("CATEGORY","SUBCATEGORY","STREET","DESCRIPTION","ADDRESS","OFFENCE","POLICE","PERSONAL") })
    }

    @GetMapping("/image",produces=["image/jpeg"])
    fun image(@RequestParam asset: String) =
        db.queryForObject("select jpeg from photo where asset=:asset",mapOf("asset" to asset),ByteArray::class.java)

    /** Runs the action once the surrounding transaction has committed, or at once without one. */
    private fun afterCommit(action: () -> Unit) {
        if (org.springframework.transaction.support.TransactionSynchronizationManager.isSynchronizationActive()) {
            org.springframework.transaction.support.TransactionSynchronizationManager.registerSynchronization(
                object : org.springframework.transaction.support.TransactionSynchronization {
                    override fun afterCommit() = action()
                })
        } else action()
    }

    @Transactional
    @PostMapping("/queue/merge")
    fun merge(@RequestBody selected: Map<Long, Long>): Map<String, Long> {
        if (selected.size < 2) throw ResponseStatusException(HttpStatus.BAD_REQUEST)
        val ids = selected.keys.sorted()
        val target = ids.first()
        val args = mapOf("ids" to ids, "sources" to ids.drop(1), "target" to target)
        val locked = db.query("""select id, revision from incident
            where id in (:ids) and state='REVIEW' and hidden_reason is null order by id for update""",args) { rs,_ ->
            rs.getLong("id") to rs.getLong("revision")
        }.toMap()
        if (locked != selected) throw ResponseStatusException(HttpStatus.CONFLICT)
        val moved = db.update("update photo set incident_id=:target where incident_id in (:sources)",args)
        if (moved == 0) throw ResponseStatusException(HttpStatus.CONFLICT)
        db.update("""update incident set taken=(select min(taken) from photo where incident_id=:target),
            revision=revision+1 where id=:target""",args)
        db.update("delete from incident where id in (:sources)",args)
        audit(db,"incident.merge",target,mapOf("sources" to ids.drop(1),"photos" to moved))
        return mapOf("id" to target)
    }

    @Transactional
    @PostMapping("/queue/{id}")
    fun decide(@PathVariable id: Long, @RequestBody d: Decision) {
        val args = mutableMapOf<String,Any>("id" to id,"revision" to d.revision)
        fun conflict(): Nothing = throw ResponseStatusException(HttpStatus.CONFLICT)
        val state = db.queryForList("select state from incident where id=:id and revision=:revision for update",args,String::class.java)
            .singleOrNull() ?: conflict()
        val hidden = db.queryForObject("select hidden_reason is not null from incident where id=:id",args,Boolean::class.java) == true
        val customLocation = db.queryForObject("select street is not null from incident where id=:id",args,Boolean::class.java) == true
        val details = mutableMapOf<String,Any?>("from" to state)
        fun done(action: String) = audit(db,"incident.$action",id,details)
        when {
            d.action=="SET_LOCATION" && state=="REVIEW" &&
                d.street.trim().length in 1..120 && d.building.trim().length in 1..30 -> {
                args["street"] = d.street.trim()
                args["building"] = d.building.trim()
                db.update("""update incident set street=:street,custom_building=:building,revision=revision+1
                    where id=:id""",args)
                done("set_location")
                return
            }
            d.action=="RESET_LOCATION" && state=="REVIEW" && customLocation -> {
                db.update("""update incident set street=null,custom_building=null,revision=revision+1
                    where id=:id""",args)
                done("reset_location")
                return
            }
            d.action=="BRAND" && state=="REVIEW" && d.brand.trim().length in 1..60 -> {
                args["brand"] = d.brand.trim()
                db.update("""update incident set brand_source=case when lower(brand)=lower(:brand) then brand_source else 'MANUAL' end,
                    brand=:brand, revision=revision+1 where id=:id""",args)
                details["brand"] = d.brand.trim()
                done("brand")
                return
            }
            d.action=="MOVE" && state=="REVIEW" && d.target!=id && d.photos.isNotEmpty() -> {
                args["assets"] = d.photos
                val count = db.queryForObject("select count(*) from photo where incident_id=:id",args,Int::class.java)!!
                if (d.target == 0L && count <= d.photos.size) conflict()
                args["target"] = if (d.target == 0L) {
                    db.queryForObject("insert into incident(taken,brand,plate) select taken,'','' from incident where id=:id returning id",args,Long::class.java)!!
                } else d.target
                if (db.update("""update incident set revision=revision+1 where id=:target and state='REVIEW'""",args)!=1) conflict()
                if (db.update("""update photo set incident_id=:target,selected=true
                    where incident_id=:id and asset in (:assets)""",args)!=d.photos.size) conflict()
                db.update("""update incident i set taken=(select min(taken) from photo where incident_id=i.id),
                    revision=revision+1 where id in (:id,:target) and exists(select 1 from photo where incident_id=i.id)""",args)
                db.update("delete from incident where id=:id and not exists(select 1 from photo where incident_id=:id)",args)
                details["target"] = args["target"]
                details["photos"] = d.photos.size
                done("move")
                return
            }
            d.action=="SPLIT" && state=="REVIEW" && d.photos.isNotEmpty() && d.photos.distinct()==d.photos -> {
                // d.photos go to a new case. At least one photo stays, and none may come from another case.
                args["assets"] = d.photos
                val all = db.queryForList("select asset from photo where incident_id=:id",args,String::class.java)
                if (!all.containsAll(d.photos) || d.photos.size >= all.size) conflict()
                val created = db.queryForObject("insert into incident(taken,brand,plate) select taken,'','' from incident where id=:id returning id",args,Long::class.java)!!
                args["target"] = created
                db.update("update photo set incident_id=:target,selected=true where incident_id=:id and asset in (:assets)",args)
                db.update("""update incident i set taken=(select min(taken) from photo where incident_id=i.id),
                    revision=revision+1 where id in (:id,:target)""",args)
                for (stays in all - d.photos.toSet()) for (moved in d.photos) {
                    db.update("""insert into merge_block(asset_a,asset_b) values(least(:a,:b),greatest(:a,:b))
                        on conflict do nothing""",mapOf("a" to stays,"b" to moved))
                }
                // Both cases are recognised again from their own photos. The plate of a REVIEW case always comes
                // from recognition, and so does an AUTO brand, so both are cleared; a MANUAL brand stays.
                db.update("""update incident set plate='',brand=case when brand_source='AUTO' then '' else brand end
                    where id=:id""",args)
                afterCommit { recognizer?.enqueue(listOf(id,created)) }
                details["new"] = created
                details["photos"] = d.photos.size
                details["stayed"] = all.size - d.photos.size
                done("split")
                return
            }
            d.action=="READY" && state=="REVIEW" && valid(d,customLocation) -> {
                args.putAll(mapOf("brand" to d.brand.trim(),"plate" to normalize(d.plate),"bay" to d.bay,
                    "building" to d.building,"custom" to customLocation,"hours" to d.hours,"assets" to d.photos))
                val dates = db.query("""select taken from photo where incident_id=:id and asset in (:assets)
                    and octet_length(jpeg)<=200000000 order by taken""",args) { rs,_ -> rs.getTimestamp(1).toInstant() }
                if (dates.size != d.photos.size || dates.map { local(it,"yyyy-MM-dd") }.distinct().size!=1) conflict()
                db.update("update photo set selected=(asset in (:assets)) where incident_id=:id",args)
                args["description"] = d.description?.trim().orEmpty()
                args["taken"] = dates.first().atOffset(java.time.ZoneOffset.UTC)
                db.update("""update incident set brand_source=case when lower(brand)=lower(:brand) then brand_source else 'MANUAL' end,
                    brand=:brand,plate=:plate,bay=case when :custom then bay else :bay end,
                    building=case when :custom then building else :building end,
                    hours=:hours,description=coalesce(nullif(:description,''),description),taken=:taken,hidden_reason=null,hidden_at=null where id=:id""",args)
                details.putAll(mapOf("brand" to d.brand.trim(),"photos" to d.photos.size,"unhid" to hidden))
                if (!customLocation) details.putAll(mapOf("bay" to d.bay,"building" to d.building))
            }
            d.action=="HIDE" && state=="REVIEW" && !hidden && d.reason.trim().length in 1..200 -> {
                args["reason"] = d.reason.trim()
                db.update("""update incident set hidden_reason=:reason,hidden_at=clock_timestamp(),
                    revision=revision+1 where id=:id""",args)
                details["reason"] = d.reason.trim()
                done("hide")
                return
            }
            d.action=="UNHIDE" && state=="REVIEW" && hidden -> {
                db.update("update incident set hidden_reason=null,hidden_at=null,revision=revision+1 where id=:id",args)
                done("unhide")
                return
            }
            d.action=="SENT" && state=="DRAFT" -> {
                db.update("""update incident set state='SENT', sent_at=clock_timestamp(),
                    revision=revision+1 where id=:id""",args)
                done("mark_sent")
                return
            }
            d.action=="RETRY" && state=="ERROR" -> {
                db.update("update incident set state='READY', failure_stage=null, revision=revision+1 where id=:id",args)
                done("retry")
                return
            }
            d.action=="REVIEW" && state in setOf("DRAFT","ERROR","READY") -> Unit
            d.action=="SKIP" && state=="REVIEW" -> Unit
            else -> conflict()
        }
        args["next"] = d.action
        db.update("update incident set state=:next,revision=revision+1 where id=:id",args)
        done(when (d.action) { "READY" -> "confirm"; "REVIEW" -> "back_to_review"; else -> "skip" })
    }
}
