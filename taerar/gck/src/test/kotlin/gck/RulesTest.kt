package gck

import kotlin.test.*
import java.time.Instant
import tools.jackson.databind.json.JsonMapper
import tools.jackson.module.kotlin.kotlinModule

class RulesTest {
    private val car = Car("Ford","GD12345")
    private val validCase = Decision(2,"READY","Ford","GD12345",1,"33","13:00",listOf("a"),true)

    @Test fun manufacturerOnly() {
        assertEquals("Opel",manufacturer("OPEL Astra H"))
        assertEquals("Opel",fromLabels(listOf("ASTRA","123","OPEL")))
        assertEquals("Opel",fromLabels(listOf("ASTRA")))
        assertEquals("Vauxhall",manufacturer("Vauxhall Astra"))
        assertEquals("Land Rover",manufacturer("Land Rover Discovery"))
        assertEquals("Mercedes-Benz",manufacturer("Mercedes-Benz C200"))
        assertEquals("",fromLabels(listOf("ASTRA","VOLVO")))
        assertEquals("",manufacturer("unknown"))
        assertEquals("Škoda",manufacturer("Octavia RS"))
        assertEquals("Volkswagen",manufacturer("T-Roc"))
        assertEquals("Toyota",manufacturer("RAV4 Hybrid"))
        assertEquals("Renault",fromLabels(listOf("RENAULT","CLIO")))
        assertEquals("Hyundai",fromLabels(listOf("HYUNDAI i30 N LINE","123")))
        assertEquals("",fromLabels(listOf("ULICA OPACKA POLO MARKET")))
    }

    @Test fun badgesInNoisyLabels() {
        assertEquals("Škoda",fromLabels(listOf("TSI","OCTAVIA RS","123")))
        assertEquals("Volkswagen",fromLabels(listOf("T-ROC","4MOTION")))
        assertEquals("Toyota",fromLabels(listOf("HYBRID","COROLLA")))
        assertEquals("Kia",fromLabels(listOf("KIA","CEED")))
        assertEquals("MINI",manufacturer("Mini Cooper"))
        assertEquals("",fromLabels(listOf("STOP","TSI")))
        assertEquals("",fromLabels(listOf("PARKING","AWF")))
    }

    @Test fun agentsFallBackInOrder() {
        val calls = mutableListOf<String>()
        val ok = firstSuccess(listOf<Pair<String,() -> Int>>(
            "Codex" to { calls += "Codex"; error("brak logowania") },
            "Claude" to { calls += "Claude"; 7 }))
        assertEquals(Outcome.Done("Claude",7),ok)
        assertEquals(listOf("Codex","Claude"),calls)
        val failed = firstSuccess(listOf<Pair<String,() -> Int>>(
            "Codex" to { error("a") }, "Claude" to { error("b") }))
        assertEquals(listOf("Codex: a","Claude: b"),(failed as Outcome.Failed).errors)
        assertEquals("""{"brand":"Opel"}""",jsonObject("Sure:\n```json\n{\"brand\":\"Opel\"}\n```"))
        assertFails { jsonObject("no json") }
    }

    @Test fun throttleConfiguration() {
        assertEquals(65,minimumMinutes(emptyMap()))
        assertEquals(80,minimumMinutes(mapOf("GCK_MIN_INTERVAL_MINUTES" to "80")))
        for (invalid in listOf("0","-1","bad","")) {
            assertFails { minimumMinutes(mapOf("GCK_MIN_INTERVAL_MINUTES" to invalid)) }
        }
    }

    @Test fun gpsHints() {
        val here = Gps(54.4,18.55)
        fun known(id: Long, bay: Int = 2, delta: Double = 0.0) =
            ConfirmedLocation(id,bay,here.copy(lat=here.lat+delta))
        val history = (1L..3L).map { known(it) }
        assertEquals(2,suggestBay(listOf(here),history).bay)
        assertEquals("learning",suggestBay(listOf(here),List(5) { known(1) }).reason)
        assertEquals("learning",suggestBay(listOf(here),history.take(2)+known(4,2,.001)).reason)
        assertEquals("ambiguous",suggestBay(listOf(here),history+known(4,3)).reason)
        assertEquals("spread",suggestBay(listOf(here,here.copy(lat=54.41)),history).reason)
        assertEquals("missing",suggestBay(emptyList(),history).reason)
        assertFalse(Gps(0.0,0.0).valid())
        assertFalse(Gps(Double.NaN,18.0).valid())
    }

    @Test fun readyQueueFinishesAfterEachInterval() {
        val now = java.time.Instant.parse("2026-12-14T10:00:00Z")
        fun minutes(done: java.time.Instant?) = done?.let { java.time.Duration.between(now,it).toMinutes() }
        assertNull(readyDoneAt(now,null,65,0,false))
        assertEquals(0L,minutes(readyDoneAt(now,null,65,1,false)))
        assertEquals(130L,minutes(readyDoneAt(now,null,65,3,false)))
        assertEquals(15L + 65,minutes(readyDoneAt(now,now.minusSeconds(50 * 60),65,2,false)))
        assertEquals(0L,minutes(readyDoneAt(now,now.minusSeconds(70 * 60),65,1,false)))
        assertEquals(65L,minutes(readyDoneAt(now,now.minusSeconds(70 * 60),65,1,true)))
    }

    @Test fun carStayingInTheSameSpotJoinsItsCase() {
        val first = java.time.Instant.parse("2026-12-02T18:20:05Z")
        val earlier = Asset("a",first,Gps(54.41497,18.56468))
        val later = Asset("b",first.plusSeconds(22 * 60),Gps(54.414955,18.56460))
        assertTrue(nearbyParking(later,earlier,first,Car("Audi","GSP3W68"),Car("Audi")))
        assertTrue(nearbyParking(later,earlier,first,Car("Audi"),Car("Audi","GSP3W68")))
        assertFalse(nearbyParking(later,earlier,first,Car("Audi","GSP3W68"),Car("Audi","GD11111")))
        assertFalse(nearbyParking(later,earlier,first,Car("Audi","GSP3W68"),Car("Opel")))
        assertFalse(nearbyParking(later,earlier,first,Car("","GSP3W68"),Car()))
        assertFalse(nearbyParking(later.copy(taken=first.plusSeconds(61 * 60)),earlier,first,Car("Audi"),Car("Audi")))
        assertFalse(nearbyParking(later.copy(gps=Gps(54.4155,18.5646)),earlier,first,Car("Audi"),Car("Audi")))
    }

    @Test fun nearbyParkingCoversMultipleAngles() {
        val start = java.time.Instant.parse("2026-12-13T17:37:58Z")
        val front = Asset("front",start,Gps(54.4157,18.5634))
        val rear = Asset("rear",start.plusSeconds(24),Gps(54.4158,18.5634))
        val known = Car("Opel","GD12345")
        assertTrue(nearbyParking(rear,front,start,known,Car()))
        assertFalse(nearbyParking(rear,front,start,known,Car("Opel","GD12346")))
        assertFalse(nearbyParking(rear,front,start,known,Car("Ford")))
        assertFalse(nearbyParking(rear.copy(gps=null),front,start,known,Car()))
        assertFalse(nearbyParking(rear,front,start.minusSeconds(80),known,Car()))
    }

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
        assertTrue(valid(validCase.copy(building="33")))
        assertFalse(valid(validCase.copy(building="31")))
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
