package gck

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.web.bind.annotation.*
import java.sql.ResultSet
import kotlin.math.*

data class Gps(val lat: Double, val lon: Double) {
    fun valid() = lat in -90.0..90.0 && lon in -180.0..180.0 && (lat != 0.0 || lon != 0.0)
    fun metres(other: Gps): Double {
        val north = Math.toRadians(other.lat - lat)
        val east = Math.toRadians(other.lon - lon) * cos(Math.toRadians((lat + other.lat) / 2))
        return 6_371_000 * hypot(north, east)
    }
}

fun ResultSet.gps(): Gps? {
    val lat = getDouble("latitude")
    if (wasNull()) return null
    val lon = getDouble("longitude")
    if (wasNull()) return null
    return Gps(lat,lon).takeIf { it.valid() }
}

data class ConfirmedLocation(val incident: Long, val bay: Int, val point: Gps)
data class BayHint(val bay: Int? = null, val nearby: Int = 0, val votes: Int = 0,
                   val reason: String = "missing")

private fun centre(points: List<Gps>): Gps? {
    val valid = points.filter { it.valid() }
    if (valid.isEmpty()) return null
    fun median(values: List<Double>): Double {
        val sorted = values.sorted()
        return (sorted[(sorted.size - 1)/2] + sorted[sorted.size/2]) / 2
    }
    val centre = Gps(median(valid.map { it.lat }),median(valid.map { it.lon }))
    // Ignore isolated bad fixes, but never average two separated clusters.
    return centre.takeIf { valid.count { it.metres(centre) <= 15 } > valid.size / 2 }
}

fun suggestBay(points: List<Gps>, history: List<ConfirmedLocation>): BayHint {
    if (points.isEmpty()) return BayHint()
    val here = centre(points) ?: return BayHint(reason="spread")
    val neighbours = history.groupBy { it.incident }.values.mapNotNull { photos ->
        val location = centre(photos.map { it.point }) ?: return@mapNotNull null
        photos.first().bay to here.metres(location)
    }.filter { it.second <= 25 }.sortedBy { it.second }
    if (neighbours.size < 3) return BayHint(nearby=neighbours.size,reason="learning")
    val closest = neighbours.take(5)
    val bay = closest.first().first
    val votes = closest.count { it.first == bay }
    val competing = neighbours.any { it.first != bay && it.second <= closest.first().second + 5 }
    if (competing || votes < 3 || votes * 5 < closest.size * 4)
        return BayHint(nearby=closest.size,reason="ambiguous")
    return BayHint(bay, closest.size, votes, "suggested")
}

@RestController
class LocationHints(private val db: NamedParameterJdbcTemplate) {
    @PostMapping("/queue/{id}/bay-hint")
    fun hint(@PathVariable id: Long, @RequestBody assets: List<String>): BayHint {
        if (assets.isEmpty() || assets.size > 5) return BayHint()
        val points = db.query("""select latitude,longitude from photo
            where incident_id=:id and asset in (:assets)""",mapOf("id" to id,"assets" to assets)) { rs,_ ->
            rs.gps()
        }.filterNotNull()
        if (points.isEmpty()) return BayHint()
        val history = db.query("""select i.id,i.bay,p.latitude,p.longitude from incident i
            join photo p on p.incident_id=i.id
            where i.id<>:id and i.state in ('READY','OPENING','DRAFT','ERROR','SENT')
            and i.street is null and i.bay is not null and p.selected and p.latitude is not null""",mapOf("id" to id)) { rs,_ ->
            rs.gps()?.let { ConfirmedLocation(rs.getLong("id"),rs.getInt("bay"),it) }
        }.filterNotNull()
        return suggestBay(points,history)
    }
}
