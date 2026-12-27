package gck

import java.time.Instant
import kotlin.test.*
import org.flywaydb.core.Flyway
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.jdbc.datasource.DriverManagerDataSource
import org.springframework.jdbc.datasource.DataSourceTransactionManager
import org.testcontainers.postgresql.PostgreSQLContainer
import tools.jackson.databind.json.JsonMapper

class DatabaseTest {
    @Test fun migrateImportAndReview() {
        PostgreSQLContainer("postgres:18").use { pg ->
            pg.start()
            val ds = DriverManagerDataSource(pg.jdbcUrl,pg.username,pg.password)
            Flyway.configure().dataSource(ds).load().migrate()
            val db = NamedParameterJdbcTemplate(ds)
            val notices = Notices(db)
            val worker = Worker(db, DataSourceTransactionManager(ds), JsonMapper.builder().build(), Agents(), notices)
            val panel = Panel(db)
            notices.raise("archive-1","a")
            notices.raise("archive-1","b")
            assertTrue(notices.has("archive-1"))
            assertEquals("b",notices.list().single()["message"])
            notices.clear("archive-1")
            assertFalse(notices.has("archive-1"))
            val car = Car("Ford","GD12345")
            val t = Instant.parse("2026-12-13T09:00:00Z")
            worker.save(Asset("abc",t),car,byteArrayOf(1))
            worker.save(Asset("def",t.plusSeconds(120),Gps(54.4,18.55)),car,byteArrayOf(2))
            assertFails { worker.save(Asset("abc",t),car,byteArrayOf(1)) }
            worker.backfillGps(listOf(Asset("abc",t,Gps(54.4,18.55)),Asset("def",t,Gps(54.0,18.0))))
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from photo where latitude=54.4",Int::class.java))
            assertEquals(1,(panel.list()["rows"] as List<*>).size)
            panel.decide(1, Decision(2,"BRAND",brand="Opel"))
            assertEquals("MANUAL",db.jdbcTemplate.queryForObject("select brand_source from incident",String::class.java))
            assertEquals("MANUAL",panel.status().single { it["id"] == 1L }["brandSource"])
            assertEquals("Opel",db.jdbcTemplate.queryForObject("select brand from incident",String::class.java))
            assertEquals("REVIEW",db.jdbcTemplate.queryForObject("select state from incident",String::class.java))
            assertFails { panel.decide(1, Decision(2,"BRAND",brand="Ford")) }
            panel.decide(1,Decision(3,"HIDE",reason=" za mało zdjęć "))
            assertEquals("za mało zdjęć",db.jdbcTemplate.queryForObject("select hidden_reason from incident where id=1",String::class.java))
            assertFails { panel.decide(1,Decision(4,"HIDE",reason="drugi raz")) }
            panel.decide(1,Decision(4,"UNHIDE"))
            assertNull(db.jdbcTemplate.queryForObject("select hidden_reason from incident where id=1",String::class.java))
            assertFails { panel.decide(1,Decision(5,"HIDE",reason="  ")) }
            panel.decide(1,Decision(5,"HIDE",reason="znów"))
            assertEquals("znów",panel.status().single { it["id"] == 1L }["hiddenReason"])
            val review = Decision(6,"READY","Ford","GD12345",1,"33","od 10:00 do 10:02",listOf("abc","def"),true,description="  Opis obserwacji  ")
            panel.decide(1,review)
            assertNull(db.jdbcTemplate.queryForObject("select hidden_reason from incident where id=1",String::class.java))
            assertEquals(listOf("incident.brand","incident.hide","incident.unhide","incident.hide","incident.confirm"),
                db.queryForList("select action from audit_log where incident_id=1 order by id",emptyMap<String,Any>(),String::class.java))
            assertEquals(true,db.queryForObject("select (details->>'unhid')::boolean from audit_log where action='incident.confirm'",
                emptyMap<String,Any>(),Boolean::class.java))
            assertEquals(0,db.queryForObject("select count(*) from audit_log where details::text like '%GD12345%'",emptyMap<String,Any>(),Int::class.java))
            assertFails { panel.decide(1,review) }
            assertEquals("READY",db.jdbcTemplate.queryForObject("select state from incident",String::class.java))
            db.jdbcTemplate.update("update incident set state='DRAFT' where id=1")
            panel.decide(1,Decision(7,"SENT"))
            assertEquals(1,db.jdbcTemplate.queryForObject("select count(*) from incident where sent_at is not null",Int::class.java))
            worker.save(Asset("ghi",t.plusSeconds(600),Gps(54.4,18.55)),car,byteArrayOf(3))
            val nextId = db.jdbcTemplate.queryForObject("select id from incident where state='REVIEW'",Long::class.java)!!
            assertEquals(1,LocationHints(db).hint(nextId,listOf("ghi")).nearby)
            panel.decide(nextId,review.copy(revision=1, photos=listOf("ghi")))
            panel.decide(nextId,Decision(2,"REVIEW"))
            panel.decide(nextId,Decision(3,"SET_LOCATION",street=" Przykładowa ",building=" 12A "))
            panel.decide(nextId,Decision(4,"RESET_LOCATION"))
            assertEquals("33",db.jdbcTemplate.queryForObject("select building from incident where id=$nextId",String::class.java))
            assertNull(db.jdbcTemplate.queryForObject("select street from incident where id=$nextId",String::class.java))
            assertFails { panel.decide(nextId,Decision(4,"SET_LOCATION",street="Przykładowa",building="12A")) }
            assertFails { panel.decide(nextId,Decision(5,"SET_LOCATION",street="Przykładowa",building=" ")) }
            panel.decide(nextId,Decision(5,"SET_LOCATION",street=" Przykładowa ",building=" 12A "))
            panel.decide(nextId,review.copy(revision=6,bay=0,building="",photos=listOf("ghi")))
            assertEquals(0,db.jdbcTemplate.queryForObject(
                "select count(*) from audit_log where details::text like '%Przykładowa%' or details::text like '%12A%'",Int::class.java))
            val portal = Portal(db,JsonMapper.builder().build(),Agents(),notices)
            val pending = panel.status().single()
            assertEquals(nextId,pending["id"])
            assertEquals(1L,pending["position"])
            assertNotNull(pending["blockedUntil"])
            assertNull(portal.claim(65))
            assertTrue(portal.waitingReason()!!.contains("min"))
            db.jdbcTemplate.update("update incident set state='DRAFT' where id=:id".replace(":id",nextId.toString()))
            assertEquals("Brak spraw gotowych do przygotowania.",portal.waitingReason())
            db.jdbcTemplate.update("update incident set state='READY' where id=$nextId")
            assertEquals(1,db.jdbcTemplate.queryForObject("select count(*) from incident where state='READY'",Int::class.java))
            db.jdbcTemplate.update("update incident set sent_at=current_timestamp - interval '65 minutes' where state='SENT'")
            assertNull(portal.waitingReason())
            assertNull(portal.claim(90))
            db.jdbcTemplate.update("update incident set state='DRAFT', sent_at=null, draft_at=current_timestamp where id=1")
            assertNull(portal.claim(65))
            db.jdbcTemplate.update("update incident set draft_at=current_timestamp - interval '65 minutes' where id=1")
            val claimed = assertNotNull(portal.claim(65))
            db.jdbcTemplate.update("update incident set state='SENT', sent_at=current_timestamp - interval '65 minutes', draft_at=null where id=1")
            assertEquals(nextId,claimed["id"])
            assertEquals("Przykładowa",claimed["street"])
            assertEquals("12A",claimed["building"])
            assertEquals("Opis obserwacji",claimed["description"])
            assertEquals("",claimed["side"])

            val session = t.plusSeconds(3600)
            val gps = Gps(54.4,18.55)
            val nearby = Gps(54.40013,18.55)
            fun importPhoto(asset: String, seconds: Long, point: Gps?, recognized: Car = Car()) =
                worker.save(Asset(asset,session.plusSeconds(seconds),point),recognized,byteArrayOf(1))
            fun incidentOf(asset: String) = db.queryForObject(
                "select incident_id from photo where asset=:asset",mapOf("asset" to asset),Long::class.java)
            importPhoto("overview",7,nearby)
            importPhoto("front",0,gps)
            assertEquals(incidentOf("overview"),incidentOf("front"))
            importPhoto("plate",12,gps,car)
            assertEquals(incidentOf("front"),incidentOf("plate"))
            assertEquals(car.plate,db.queryForObject("select plate from incident where id=:id",
                mapOf("id" to incidentOf("front")),String::class.java))
            importPhoto("other-car",13,gps,car.copy(plate="GD12346"))
            assertNotEquals(incidentOf("front"),incidentOf("other-car"))
            importPhoto("ambiguous",14,gps)
            assertNotEquals(incidentOf("front"),incidentOf("ambiguous"))
            assertNotEquals(incidentOf("other-car"),incidentOf("ambiguous"))
            importPhoto("without-gps",15,null)
            assertNotEquals(incidentOf("ambiguous"),incidentOf("without-gps"))
            importPhoto("far-away",16,Gps(54.401,18.55))
            assertNotEquals(incidentOf("ambiguous"),incidentOf("far-away"))
            importPhoto("later",40,gps)
            assertNotEquals(incidentOf("front"),incidentOf("later"))
        }
    }

    @Test fun gpsArrivingLaterJoinsTheSameParking() {
        PostgreSQLContainer("postgres:18").use { pg ->
            pg.start()
            val ds = DriverManagerDataSource(pg.jdbcUrl,pg.username,pg.password)
            Flyway.configure().dataSource(ds).load().migrate()
            val db = NamedParameterJdbcTemplate(ds)
            val worker = Worker(db, DataSourceTransactionManager(ds), JsonMapper.builder().build(), Agents(), Notices(db))
            val t = Instant.parse("2026-12-07T07:56:51Z")
            val shots = listOf(Asset("a",t),Asset("b",t.plusSeconds(6)),Asset("c",t.plusSeconds(15)),
                Asset("far",t.plusSeconds(20)))
            shots.forEach { worker.save(it,Car(),byteArrayOf(1)) }
            assertEquals(4,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            worker.mergeReview()
            assertEquals(4,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            worker.backfillGps(listOf(Asset("a",t,Gps(54.41491,18.56475)),Asset("b",t,Gps(54.41498,18.56467)),
                Asset("c",t,Gps(54.41498,18.56462)),Asset("far",t,Gps(54.42,18.57))))
            worker.mergeReview()
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            assertEquals(3,db.jdbcTemplate.queryForObject(
                "select max(n) from (select count(*) n from photo group by incident_id) x",Int::class.java))
        }
    }

    @Test fun splitCaseStaysSeparate() {
        PostgreSQLContainer("postgres:18").use { pg ->
            pg.start()
            val ds = DriverManagerDataSource(pg.jdbcUrl,pg.username,pg.password)
            Flyway.configure().dataSource(ds).load().migrate()
            val db = NamedParameterJdbcTemplate(ds)
            val worker = Worker(db, DataSourceTransactionManager(ds), JsonMapper.builder().build(), Agents(), Notices(db))
            val panel = Panel(db)
            val t = Instant.parse("2026-12-07T07:56:51Z")
            listOf(Asset("a",t),Asset("b",t.plusSeconds(6)),Asset("c",t.plusSeconds(15))).forEach { worker.save(it,Car(),byteArrayOf(1)) }
            worker.backfillGps(listOf(Asset("a",t,Gps(54.41491,18.56475)),Asset("b",t,Gps(54.41498,18.56467)),
                Asset("c",t,Gps(54.41498,18.56462))))
            worker.mergeReview()
            val id = db.jdbcTemplate.queryForObject("select id from incident",Long::class.java)!!
            fun revision(case: Long) = db.jdbcTemplate.queryForObject("select revision from incident where id=$case",Long::class.java)!!
            db.jdbcTemplate.update("update incident set brand='Audi',plate='GSP3W68',brand_source='MANUAL' where id=$id")
            assertFails { panel.decide(id,Decision(revision(id),"SPLIT",photos=listOf("a","b","c"))) }
            assertFails { panel.decide(id,Decision(revision(id),"SPLIT",photos=listOf("zzz"))) }
            assertEquals(1,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            panel.decide(id,Decision(revision(id),"SPLIT",photos=listOf("c")))
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            val created = db.jdbcTemplate.queryForObject("select incident_id from photo where asset='c'",Long::class.java)!!
            assertNotEquals(id,created)
            // Recognition starts over: the plate is cleared, a manual brand stays, the new case starts empty.
            assertEquals("",db.jdbcTemplate.queryForObject("select plate from incident where id=$id",String::class.java))
            assertEquals("Audi",db.jdbcTemplate.queryForObject("select brand from incident where id=$id",String::class.java))
            assertEquals("",db.jdbcTemplate.queryForObject("select brand||plate from incident where id=$created",String::class.java))
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from photo where incident_id=$id",Int::class.java))
            assertEquals("REVIEW",db.jdbcTemplate.queryForObject("select state from incident where id=$created",String::class.java))
            assertEquals(1,db.jdbcTemplate.queryForObject(
                "select count(*) from audit_log where action='incident.split' and incident_id=$id",Int::class.java))
            worker.mergeReview()
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from incident",Int::class.java))
            assertEquals(created,db.jdbcTemplate.queryForObject("select incident_id from photo where asset='c'",Long::class.java))
            // An automatic brand is cleared too, so both cases are recognised again from scratch.
            val later = Instant.parse("2026-12-09T07:00:00Z")
            listOf(Asset("d",later),Asset("e",later.plusSeconds(6))).forEach { worker.save(it,Car(),byteArrayOf(1)) }
            worker.backfillGps(listOf(Asset("d",later,Gps(54.41491,18.56475)),Asset("e",later,Gps(54.41498,18.56467))))
            worker.mergeReview()
            val second = db.jdbcTemplate.queryForObject("select incident_id from photo where asset='d'",Long::class.java)!!
            db.jdbcTemplate.update("update incident set brand='Opel',plate='GD11111' where id=$second")
            panel.decide(second,Decision(revision(second),"SPLIT",photos=listOf("e")))
            assertEquals("",db.jdbcTemplate.queryForObject("select brand||plate from incident where id=$second",String::class.java))

            val mergeStart = Instant.parse("2026-12-14T12:00:00Z")
            worker.save(Asset("merge-a",mergeStart),Car(),byteArrayOf(1))
            worker.save(Asset("merge-b",mergeStart.plusSeconds(5)),Car(),byteArrayOf(2))
            val selected = db.query("""select distinct i.id,i.revision from incident i join photo p on p.incident_id=i.id
                where p.asset in ('merge-a','merge-b')""",emptyMap<String,Any>()) { rs,_ ->
                rs.getLong("id") to rs.getLong("revision")
            }.toMap()
            assertEquals(2,selected.size)
            val target = selected.keys.min()
            assertFails { panel.merge(selected + (target to -1L)) }
            assertEquals(target,panel.merge(selected).getValue("id"))
            assertEquals(2,db.jdbcTemplate.queryForObject(
                "select count(*) from photo where asset in ('merge-a','merge-b') and incident_id=$target",Int::class.java))
        }
    }
}
