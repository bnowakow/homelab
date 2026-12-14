import java.time.Instant
import java.util.concurrent.TimeUnit

plugins {
    kotlin("jvm") version "2.3.21"
    kotlin("plugin.spring") version "2.3.21"
    id("org.springframework.boot") version "4.1.3"
    id("io.spring.dependency-management") version "1.1.7"
}

group = "pl.bnowakowski"
version = "0.1.0-SNAPSHOT"
repositories { mavenCentral() }
kotlin {
    jvmToolchain(17)
    compilerOptions { freeCompilerArgs.addAll("-Xjsr305=strict", "-Xannotation-default-target=param-property") }
}
dependencies {
    implementation("org.springframework.boot:spring-boot-starter-batch")
    implementation("org.springframework.boot:spring-boot-starter-jdbc")
    implementation("org.springframework.boot:spring-boot-starter-flyway")
    implementation("org.springframework.boot:spring-boot-starter-webmvc")
    implementation("org.flywaydb:flyway-database-postgresql")
    implementation("org.jetbrains.kotlin:kotlin-reflect")
    implementation("tools.jackson.module:jackson-module-kotlin")
    runtimeOnly("org.postgresql:postgresql")
    testImplementation("org.springframework.boot:spring-boot-starter-test")
    testImplementation("org.jetbrains.kotlin:kotlin-test-junit5")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    testImplementation("org.testcontainers:testcontainers-postgresql")
}
tasks.test { useJUnitPlatform() }
tasks.bootJar { archiveFileName.set("gck.jar") }

// The panel shows <version>+<commit> in the lower left corner. The commit is read at build time, and
// "-dirty" marks a build made with uncommitted changes in this project.
fun git(vararg args: String): String? = runCatching {
    val process = ProcessBuilder("git", *args).directory(projectDir).redirectErrorStream(true).start()
    if (!process.waitFor(5, TimeUnit.SECONDS) || process.exitValue() != 0) null
    else process.inputStream.bufferedReader().readText().trim()
}.getOrNull()

fun buildCommit(): String {
    val commit = git("rev-parse","--short=8","HEAD")?.takeIf { it.isNotBlank() } ?: return "unknown"
    val dirty = git("status","--porcelain","--","."
    )?.isNotBlank() == true
    return if (dirty) "$commit-dirty" else commit
}

tasks.processResources {
    val timestamp = Instant.now().toString()
    val versionName = project.version.toString().removeSuffix("-SNAPSHOT")
    val commit = buildCommit()
    inputs.property("appBuildTimestamp", timestamp)
    inputs.property("appBuildVersion", versionName)
    inputs.property("appBuildCommit", commit)
    filesMatching("application.properties") {
        filter { line ->
            line.replace("\${appBuildTimestamp}", timestamp)
                .replace("\${appBuildVersion}", versionName)
                .replace("\${appBuildCommit}", commit)
        }
    }
}
