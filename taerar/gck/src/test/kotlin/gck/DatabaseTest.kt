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
            val worker = Worker(db, DataSourceTransactionManager(ds), JsonMapper.builder().build())
            val panel = Panel(db)
            val car = Car("Ford","GD12345")
            val t = Instant.parse("2026-12-13T09:00:00Z")
            worker.save(Asset("abc",t),car,byteArrayOf(1))
            worker.save(Asset("def",t.plusSeconds(120),Gps(54.4,18.55)),car,byteArrayOf(2))
            assertFails { worker.save(Asset("abc",t),car,byteArrayOf(1)) }
            worker.backfillGps(listOf(Asset("abc",t,Gps(54.4,18.55)),Asset("def",t,Gps(54.0,18.0))))
            assertEquals(2,db.jdbcTemplate.queryForObject("select count(*) from photo where latitude=54.4",Int::class.java))
            assertEquals(1,(panel.list()["rows"] as List<*>).size)
            panel.decide(1, Decision(2,"BRAND",brand="Opel"))
            assertEquals("Opel",db.jdbcTemplate.queryForObject("select brand from incident",String::class.java))
            assertEquals("REVIEW",db.jdbcTemplate.queryForObject("select state from incident",String::class.java))
            assertFails { panel.decide(1, Decision(2,"BRAND",brand="Ford")) }
            val review = Decision(3,"READY","Ford","GD12345",1,"31","od 10:00 do 10:02",listOf("abc","def"),true)
            panel.decide(1,review)
            assertFails { panel.decide(1,review) }
            assertEquals("READY",db.jdbcTemplate.queryForObject("select state from incident",String::class.java))
            db.jdbcTemplate.update("update incident set state='DRAFT' where id=1")
            panel.decide(1,Decision(4,"SENT"))
            assertEquals(1,db.jdbcTemplate.queryForObject("select count(*) from incident where sent_at is not null",Int::class.java))
            worker.save(Asset("ghi",t.plusSeconds(600),Gps(54.4,18.55)),car,byteArrayOf(3))
            val nextId = db.jdbcTemplate.queryForObject("select id from incident where state='REVIEW'",Long::class.java)!!
            assertEquals(1,LocationHints(db).hint(nextId,listOf("ghi")).nearby)
            panel.decide(nextId,review.copy(revision=1, photos=listOf("ghi")))
            val portal = Portal(db,JsonMapper.builder().build())
            val pending = panel.status().single()
            assertEquals(nextId,pending["id"])
            assertEquals(1L,pending["position"])
            assertNotNull(pending["blockedUntil"])
            assertNull(portal.claim(65))
            assertEquals(1,db.jdbcTemplate.queryForObject("select count(*) from incident where state='READY'",Int::class.java))
            db.jdbcTemplate.update("update incident set sent_at=current_timestamp - interval '65 minutes' where state='SENT'")
            assertNull(portal.claim(90))
            assertEquals(nextId,portal.claim(65)?.get("id"))
        }
    }
}
