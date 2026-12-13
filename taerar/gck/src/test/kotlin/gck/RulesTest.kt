package gck

import kotlin.test.*
import java.time.Instant
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.kotlinModule

class RulesTest {
    private val car = Car("Ford","GD12345")
    private val validCase = Decision(2,"READY","Ford","GD12345",1,"33","13:00",listOf("a"),true)

    @Test fun grouping() {
        assertTrue(compatible(car,Car("",normalize("gd 12-345")),600))
        assertFalse(compatible(car,car,601))
        assertFalse(compatible(car,car.copy(brand="Fiat"),10))
        assertFalse(compatible(Car(),Car(),1))
        assertFalse(compatible(car,car.copy(plate="GD12346"),1))
    }

    @Test fun warsawDate() {
        assertEquals("2026-07-02 00:01",local(Instant.parse("2026-07-01T22:01:00Z"),"yyyy-MM-dd HH:mm"))
        assertEquals("2026-12-01 23:01",local(Instant.parse("2026-12-01T22:01:00Z"),"yyyy-MM-dd HH:mm"))
    }

    @Test fun confirmation() {
        assertTrue(valid(validCase))
        assertFalse(valid(validCase.copy(confirmed=false)))
        assertFalse(valid(validCase.copy(brand=" ")))
        assertFalse(valid(validCase.copy(plate="---")))
        assertFalse(valid(validCase.copy(photos=emptyList())))
        assertFalse(valid(validCase.copy(photos=listOf("a","a"))))
        assertFalse(valid(validCase.copy(photos=(1..6).map { it.toString() })))
    }

    @Test fun addresses() {
        assertTrue(valid(validCase.copy(building="31")))
        assertFalse(valid(validCase.copy(building="35")))
        assertTrue(valid(validCase.copy(bay=2,building="35")))
        assertEquals(listOf("37","21","19","19"),(3..6).map { bays.getValue(it).single() })
        assertNotEquals(side(5),side(6))
    }

    @Test fun metadata() {
        val mapper = JsonMapper.builder().addModule(kotlinModule()).build()
        val item = mapper.readValue("""[{"asset":"abc/1","taken":"2026-12-13T21:00:00.000Z"}]""",Array<Asset>::class.java).single()
        assertEquals("22:00",local(item.taken,"HH:mm"))
    }
}
