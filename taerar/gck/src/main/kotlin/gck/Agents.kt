package gck

import org.slf4j.LoggerFactory
import tools.jackson.databind.json.JsonMapper
import java.io.File
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration
import java.util.Base64
import java.util.concurrent.TimeUnit

/** Outcome of trying agents one after another. */
sealed interface Outcome<out T> {
    data class Done<T>(val agent: String, val value: T) : Outcome<T>
    data class Failed(val errors: List<String>) : Outcome<Nothing> {
        val summary get() = errors.joinToString("; ")
    }
}

/** Runs the attempts in order and stops at the first one that returns a value without throwing. */
fun <T : Any> firstSuccess(attempts: List<Pair<String, () -> T>>): Outcome<T> {
    val errors = mutableListOf<String>()
    for ((name, attempt) in attempts) {
        try {
            return Outcome.Done(name, attempt())
        } catch (error: Exception) {
            errors += "$name: ${error.message ?: error.javaClass.simpleName}".lines().first().take(200)
        }
    }
    return Outcome.Failed(errors)
}

/** Extracts the first JSON object from free-form agent output. */
fun jsonObject(text: String): String {
    val start = text.indexOf('{')
    val end = text.lastIndexOf('}')
    require(start in 0 until end) { "Brak JSON w odpowiedzi" }
    return text.substring(start, end + 1)
}

/**
 * Non-interactive Claude Code and Codex CLIs, then (for a single image) a local Ollama vision model.
 * Claude is tried first, Codex second, Ollama last.
 * A launchd service has a minimal PATH, so known install locations are searched too.
 */
@org.springframework.stereotype.Component
class Agents {
    private val settings get() = config
    private val directory = File(".").absoluteFile
    private val log = LoggerFactory.getLogger(javaClass)

    private fun binary(setting: String, name: String, extra: List<String>): String {
        val home = System.getProperty("user.home")
        val candidates = listOfNotNull(settings[setting]?.takeIf { it.isNotBlank() }) +
            System.getenv("PATH").orEmpty().split(':').filter { it.isNotBlank() }.map { "$it/$name" } +
            extra.map { it.replace("~", home) }
        return candidates.firstOrNull { File(it).canExecute() } ?: error("Nie znaleziono polecenia $name")
    }

    private fun codex() = binary("CODEX_BIN", "codex", listOf(
        "/Applications/Codex.app/Contents/Resources/codex",
        "/Applications/ChatGPT.app/Contents/Resources/codex",
        "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
        "~/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
        "/opt/homebrew/bin/codex", "/usr/local/bin/codex"))

    private fun claude() = binary("CLAUDE_BIN", "claude", listOf(
        "~/.local/bin/claude", "~/.claude/local/claude", "/opt/homebrew/bin/claude", "/usr/local/bin/claude"))

    /**
     * Runs one task; [parse] failing counts as the agent failing, so the next agent is tried.
     *  [images] are attached; [command] limits Claude to that one shell command
     * (for example `build/archive`), and a null value makes the task read-only.
     */
    fun <T : Any> claudeFirst(task: String, images: List<File> = emptyList(), command: String? = null,
                              parse: (String) -> T): Outcome<T> =
        firstSuccess(listOfNotNull(
            "Claude" to { parse(run(claude(), false, task, images, command)) },
            "Codex" to { parse(run(codex(), true, task, images, command)) },
            // Ollama only describes a photo; it cannot run build/archive.
            if (command == null && images.size == 1) "Ollama" to { parse(ollama(task, images.single())) } else null
        )).also { if (it is Outcome.Failed) log.warn("Agenci nie wykonali zadania: {}", it.summary) }

    private val http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build()
    private val mapper = JsonMapper.builder().build()
    private val ollamaUrl = "http://127.0.0.1:11434"
    @Volatile private var ollamaReady: String? = null

    private fun ollamaCall(path: String, body: String?, timeout: Duration): String {
        val request = HttpRequest.newBuilder(URI(ollamaUrl + path)).timeout(timeout).let {
            if (body == null) it.GET() else it.header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body))
        }.build()
        val response = http.send(request, HttpResponse.BodyHandlers.ofString())
        check(response.statusCode() in 200..299) { "HTTP ${response.statusCode()}" }
        return response.body()
    }

    /** Uses OLLAMA_MODEL (default gemma3:4b) and downloads it first when Ollama does not have it yet. */
    private fun ollamaModel(): String {
        ollamaReady?.let { return it }
        val wanted = settings["OLLAMA_MODEL"]?.takeIf { it.isNotBlank() } ?: "gemma3:4b"
        val installed = mapper.readTree(ollamaCall("/api/tags", null, Duration.ofSeconds(10)))
            .path("models").values().map { it.path("name").asString() }
        if (installed.none { it == wanted || it == "$wanted:latest" }) {
            log.info("Model {} nie jest zainstalowany w Ollama. Pobieram go, to może potrwać.", wanted)
            ollamaCall("/api/pull", mapper.writeValueAsString(mapOf("model" to wanted, "stream" to false)),
                Duration.ofHours(2))
            log.info("Pobrano model {}.", wanted)
        }
        return wanted.also { ollamaReady = it }
    }

    private fun ollama(task: String, image: File): String {
        val payload = mapOf("model" to ollamaModel(), "stream" to false, "keep_alive" to "30m",
            "options" to mapOf("temperature" to 0), "prompt" to task,
            "images" to listOf(Base64.getEncoder().encodeToString(image.readBytes())))
        // Reasoning models answer far faster without a thinking phase, but not every model accepts the flag.
        val body = try {
            ollamaCall("/api/generate", mapper.writeValueAsString(payload + ("think" to false)), Duration.ofMinutes(10))
        } catch (_: Exception) {
            ollamaCall("/api/generate", mapper.writeValueAsString(payload), Duration.ofMinutes(10))
        }
        return mapper.readTree(body).path("response").asString().trim().also { check(it.isNotEmpty()) { "pusta odpowiedź" } }
    }

    private fun run(bin: String, codex: Boolean, task: String, images: List<File>, command: String?): String {
        val output = File.createTempFile("gck-agent", ".txt")
        try {
            val args = mutableListOf(bin)
            if (codex) {
                // Never the default xhigh effort from ~/.codex/config.toml.
                val effort = settings["CODEX_EFFORT"]?.takeIf { it in setOf("low", "medium", "high") } ?: "low"
                args += listOf("exec", "-c", "model_reasoning_effort=$effort", "-C", directory.path, "--skip-git-repo-check",
                    "--sandbox", if (command == null) "read-only" else "workspace-write",
                    "--output-last-message", output.path)
                images.forEach { args += listOf("-i", it.path) }
            } else {
                args += listOf("-p", "--output-format", "text", "--permission-mode", "default",
                    "--allowedTools", if (command == null) "Read" else "Read,Bash($command:*)")
                images.map { it.parentFile.path }.distinct().forEach { args += listOf("--add-dir", it) }
            }
            // The prompt goes on stdin: -i, --add-dir and --allowedTools take variadic values.
            val prompt = if (codex || images.isEmpty()) task
                else task + "\n\nImages to inspect with the Read tool:\n" + images.joinToString("\n") { it.path }
            // Codex writes its answer to --output-last-message; Claude prints it on stdout.
            val process = ProcessBuilder(args).directory(directory).redirectError(ProcessBuilder.Redirect.DISCARD)
                .redirectOutput(if (codex) ProcessBuilder.Redirect.DISCARD else ProcessBuilder.Redirect.to(output)).start()
            process.outputStream.bufferedWriter().use { it.write(prompt) }
            if (!process.waitFor(5, TimeUnit.MINUTES)) {
                process.destroyForcibly()
                error("przekroczono czas")
            }
            check(process.exitValue() == 0) { "kod wyjścia ${process.exitValue()}" }
            return output.readText().trim().also { check(it.isNotEmpty()) { "pusta odpowiedź" } }
        } finally { output.delete() }
    }
}
