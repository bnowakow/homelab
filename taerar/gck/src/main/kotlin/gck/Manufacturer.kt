package gck

import org.springframework.boot.ApplicationArguments
import org.springframework.boot.ApplicationRunner
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import tools.jackson.databind.ObjectMapper
import java.io.File
import java.text.Normalizer

private val names = listOf(
    "Alfa Romeo", "Aston Martin", "Audi", "BMW", "BYD", "Chevrolet", "Chrysler", "Citroën",
    "Cupra", "Dacia", "Dodge", "DS", "Fiat", "Ford", "Honda", "Hyundai", "Jaguar", "Jeep",
    "Kia", "Land Rover", "Lexus", "Mazda", "Mercedes-Benz", "MG", "MINI", "Mitsubishi",
    "Nissan", "Opel", "Peugeot", "Porsche", "Renault", "SEAT", "Škoda", "Subaru", "Suzuki",
    "Tesla", "Toyota", "Vauxhall", "Volkswagen", "Volvo"
)

private fun key(text: String) = Normalizer.normalize(text, Normalizer.Form.NFD)
    .replace(Regex("\\p{M}"), "").uppercase().replace(Regex("[-\\s]+"), " ").trim()

private val badges = names.associateBy(::key) + mapOf(
    "VW" to "Volkswagen", "MERCEDES" to "Mercedes-Benz",
    "ASTRA" to "Opel", "CORSA" to "Opel", "INSIGNIA" to "Opel", "ZAFIRA" to "Opel",
    "OCTAVIA" to "Škoda", "FABIA" to "Škoda", "GOLF" to "Volkswagen", "PASSAT" to "Volkswagen",
    "COROLLA" to "Toyota", "YARIS" to "Toyota", "CIVIC" to "Honda", "FOCUS" to "Ford"
)

fun manufacturer(value: String): String {
    val text = key(value)
    // An explicit make takes precedence over a shared model name (e.g. Vauxhall Astra).
    return names.firstOrNull { text == key(it) || text.startsWith(key(it) + " ") }
        ?: badges[text] ?: badges[text.substringBefore(' ')].orEmpty()
}

fun fromLabels(labels: List<String>): String =
    labels.map(::manufacturer).filter(String::isNotBlank).distinct().singleOrNull().orEmpty()

data class BrandCorrection(val id: Long, val asset: String, val brand: String)

@Component
class BrandCorrections(private val db: NamedParameterJdbcTemplate, private val json: ObjectMapper) : ApplicationRunner {
    override fun run(args: ApplicationArguments) {
        val file = File("run/brand-corrections.json")
        if (!file.isFile) return
        val corrections = json.readValue(file, Array<BrandCorrection>::class.java)
        for (c in corrections) {
            require(c.brand.trim().length in 1..60)
            db.update("""update incident set brand=:brand, revision=revision+1
                where id=:id and state='REVIEW' and trim(brand)=''
                and exists(select 1 from photo where incident_id=:id and asset=:asset)""",
                mapOf("brand" to c.brand.trim(), "id" to c.id, "asset" to c.asset))
        }
        file.renameTo(File("run/brand-corrections.applied.json"))
    }
}
