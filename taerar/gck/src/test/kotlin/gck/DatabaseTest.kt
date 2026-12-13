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
            worker.save(Asset("def",t.plusSeconds(120)),car,byteArrayOf(2))
            assertFails { worker.save(Asset("abc",t),car,byteArrayOf(1)) }
            assertEquals(1,(panel.list()["rows"] as List<*>).size)
            val review = Decision(2,"READY","Ford","GD12345",1,"31","od 10:00 do 10:02",listOf("abc","def"),true)
            panel.decide(1,review)
            assertFails { panel.decide(1,review) }
            assertEquals("READY",db.jdbcTemplate.queryForObject("select state from incident",String::class.java))
        }
    }
}
