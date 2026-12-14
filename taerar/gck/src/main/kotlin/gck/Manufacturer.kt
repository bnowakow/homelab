package gck

import org.springframework.boot.ApplicationArguments
import org.springframework.boot.ApplicationRunner
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate
import org.springframework.stereotype.Component
import tools.jackson.databind.ObjectMapper
import java.io.File
import java.text.Normalizer

private val names = listOf(
    "Alfa Romeo", "Aston Martin", "Audi", "Bentley", "BMW", "BYD", "Cadillac", "Chevrolet", "Chrysler",
    "Citroën", "Cupra", "Dacia", "Daewoo", "Dodge", "DS", "Ferrari", "Fiat", "Ford", "Genesis", "Honda",
    "Hyundai", "Infiniti", "Isuzu", "Iveco", "Jaguar", "Jeep", "Kia", "Lamborghini", "Lancia", "Land Rover",
    "Lexus", "Lynk & Co", "Maserati", "Mazda", "Mercedes-Benz", "MG", "MINI", "Mitsubishi", "Nissan", "Opel",
    "Peugeot", "Polestar", "Porsche", "Renault", "Saab", "SEAT", "Škoda", "Smart", "SsangYong", "Subaru",
    "Suzuki", "Tesla", "Toyota", "Vauxhall", "Volkswagen", "Volvo", "Xpeng", "Zeekr"
)

private fun key(text: String) = Normalizer.normalize(text, Normalizer.Form.NFD)
    .replace(Regex("\\p{M}"), "").uppercase().replace(Regex("[-\\s]+"), " ").trim()

private fun models(make: String, vararg list: String) = list.associate { it.uppercase() to make }

// Model names are often the only readable badge. Only distinctive, unambiguous names belong here.
private val modelBadges = models("Opel", "ASTRA", "CORSA", "INSIGNIA", "ZAFIRA", "MOKKA", "CROSSLAND", "GRANDLAND",
    "VECTRA", "MERIVA", "ADAM", "KARL", "COMBO", "VIVARO", "MOVANO", "AGILA", "MERIVA", "ANTARA") +
    models("Volkswagen", "VW", "GOLF", "PASSAT", "POLO", "TIGUAN", "TOUAREG", "TOURAN", "ARTEON", "CADDY", "SHARAN",
        "T-ROC", "T-CROSS", "TAIGO", "JETTA", "BORA", "LUPO", "FOX", "AMAROK", "TRANSPORTER", "CRAFTER", "ID.3",
        "ID.4", "ID.5", "ID.7", "BEETLE", "SCIROCCO", "TOUAN") +
    models("Škoda", "OCTAVIA", "FABIA", "SUPERB", "KODIAQ", "KAROQ", "KAMIQ", "SCALA", "RAPID", "ROOMSTER",
        "YETI", "CITIGO", "ENYAQ", "ELROQ") +
    models("Toyota", "COROLLA", "YARIS", "AURIS", "AVENSIS", "RAV4", "RAV 4", "C-HR", "CAMRY", "PRIUS", "HILUX",
        "LAND CRUISER", "AYGO", "VERSO", "PROACE", "SUPRA", "BZ4X") +
    models("Honda", "CIVIC", "ACCORD", "JAZZ", "CR-V", "HR-V", "FR-V", "LEGEND") +
    models("Ford", "FOCUS", "FIESTA", "MONDEO", "KUGA", "ECOSPORT", "S-MAX", "GALAXY", "TRANSIT", "MUSTANG",
        "PUMA", "RANGER", "EXPLORER", "C-MAX", "B-MAX") +
    models("Fiat", "PUNTO", "PANDA", "TIPO", "DOBLO", "DUCATO", "BRAVO", "STILO", "SEICENTO", "CINQUECENTO",
        "FIORINO", "500X", "500L") +
    models("Renault", "CLIO", "MEGANE", "SCENIC", "LAGUNA", "CAPTUR", "KADJAR", "KOLEOS", "TWINGO", "TRAFIC",
        "MASTER", "ARKANA", "AUSTRAL", "ZOE") +
    models("Peugeot", "PARTNER", "EXPERT", "BOXER", "RIFTER") +
    models("Citroën", "BERLINGO", "XSARA", "PICASSO", "JUMPY", "JUMPER", "SPACETOURER") +
    models("Kia", "CEED", "RIO", "SPORTAGE", "SORENTO", "STONIC", "NIRO", "PICANTO", "STINGER", "XCEED",
        "EV6", "EV9", "VENGA", "SOUL") +
    models("Hyundai", "I10", "I20", "I30", "I40", "IX35", "IONIQ", "TUCSON", "KONA", "SANTA FE", "BAYON", "GETZ") +
    models("Mazda", "CX-3", "CX-30", "CX-5", "CX-60", "MX-5", "MAZDA2", "MAZDA3", "MAZDA6", "MAZDA 3", "MAZDA 6") +
    models("Nissan", "QASHQAI", "JUKE", "MICRA", "NOTE", "X-TRAIL", "LEAF", "NAVARA", "PRIMERA", "ALMERA") +
    models("Mercedes-Benz", "MERCEDES", "SPRINTER", "VITO", "CLASSE", "KLASSE") +
    models("BMW", "X1", "X3", "X5", "X6") +
    models("Audi", "A3", "A4", "A5", "A6", "A7", "A8", "Q2", "Q3", "Q5", "Q7", "Q8", "E-TRON") +
    models("Seat", "IBIZA", "LEON", "ATECA", "ARONA", "TOLEDO", "ALHAMBRA", "ALTEA") +
    models("Suzuki", "SWIFT", "VITARA", "IGNIS", "BALENO", "SX4", "JIMNY", "SPLASH") +
    models("Mitsubishi", "OUTLANDER", "ASX", "LANCER", "COLT", "PAJERO", "L200", "ECLIPSE") +
    models("Volvo", "XC40", "XC60", "XC90", "V40", "V50", "V60", "V70", "V90", "S60", "S80", "S90") +
    models("Dacia", "SANDERO", "DUSTER", "LOGAN", "JOGGER", "SPRING", "LODGY", "DOKKER") +
    models("Subaru", "FORESTER", "IMPREZA", "LEGACY", "OUTBACK", "XV") +
    models("Mini", "COOPER") +
    models("Jeep", "WRANGLER", "RENEGADE", "COMPASS", "CHEROKEE", "GRAND CHEROKEE") +
    models("Land Rover", "DEFENDER", "DISCOVERY", "FREELANDER", "EVOQUE", "VELAR") +
    models("Tesla", "MODEL 3", "MODEL S", "MODEL X", "MODEL Y") +
    models("Lexus", "RX", "NX", "UX", "CT200H", "IS300H")

private val badges = names.associateBy(::key) + mapOf("MERCEDES" to "Mercedes-Benz", "VW" to "Volkswagen") +
    modelBadges.mapKeys { key(it.key) }.mapValues { entry -> names.first { key(it) == key(entry.value) } }

fun manufacturer(value: String): String {
    val text = key(value)
    // An explicit make takes precedence over a shared model name (e.g. Vauxhall Astra).
    return names.firstOrNull { text == key(it) || text.startsWith(key(it) + " ") }
        ?: badges[text] ?: badges[text.substringBefore(' ')].orEmpty()
}

/** Makes found in free text such as OCR lines. Models count only in short lines, because of shop signs and street names. */
fun manufacturersIn(line: String): Set<String> {
    val text = key(line)
    val tokens = text.split(' ').filter(String::isNotEmpty)
    val found = mutableSetOf<String>()
    manufacturer(text).takeIf(String::isNotBlank)?.let(found::add)
    for (name in names) {
        val k = key(name)
        if (k.length >= 3 && (" $text ").contains(" $k ")) found += name
    }
    if (tokens.size <= 2) tokens.mapNotNull { badges[it] }.forEach(found::add)
    return found
}

fun fromLabels(labels: List<String>): String =
    labels.flatMap(::manufacturersIn).distinct().singleOrNull().orEmpty()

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
