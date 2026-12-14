package gck

import org.slf4j.LoggerFactory
import org.springframework.batch.core.configuration.annotation.EnableBatchProcessing
import org.springframework.batch.core.configuration.annotation.EnableJdbcJobRepository
import org.springframework.batch.core.job.Job
import org.springframework.batch.core.job.builder.JobBuilder
import org.springframework.batch.core.job.parameters.JobParametersBuilder
import org.springframework.batch.core.launch.JobOperator
import org.springframework.batch.core.repository.JobRepository
import org.springframework.batch.core.step.builder.StepBuilder
import org.springframework.batch.infrastructure.repeat.RepeatStatus
import org.springframework.batch.infrastructure.support.transaction.ResourcelessTransactionManager
import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.context.annotation.Bean
import org.springframework.scheduling.annotation.EnableScheduling
import org.springframework.scheduling.annotation.Scheduled
import org.springframework.stereotype.Component
import java.io.File
import java.util.UUID
import java.time.Instant
import java.util.concurrent.atomic.AtomicBoolean
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RestController

val config by lazy {
    File(".env").readLines().filter { '=' in it && !it.startsWith("#") }
        .associate { it.substringBefore('=') to it.substringAfter('=').trim() }
}

fun main(args: Array<String>) {
    runApplication<Application>(*args) {
        setDefaultProperties(config.filterKeys { it.startsWith("POSTGRES_") })
    }
}

@SpringBootApplication(proxyBeanMethods = false)
@EnableScheduling
@EnableBatchProcessing
@EnableJdbcJobRepository
class Application {
    @Bean
    fun hourly(repo: JobRepository, worker: Worker, portal: Portal): Job {
        val step = StepBuilder("scan", repo).tasklet({ _, _ ->
            val failures = listOf(worker::scan, worker::notifyPending, portal::prepare)
                .map { task ->
                    runCatching { task() }.onFailure { error ->
                        LoggerFactory.getLogger(Application::class.java).error("Etap {}: {}", task.name, error.javaClass.simpleName)
                    }
                }.count { it.isFailure }
            check(failures == 0) { "Błąd cyklu GCK. Sprawdź log etapów." }
            RepeatStatus.FINISHED
        }, ResourcelessTransactionManager()).build()
        return JobBuilder("gck", repo).start(step).build()
    }
}

@Component
class Clock(private val operator: JobOperator, private val hourly: Job, private val portal: Portal) {
    @Volatile final var nextCycle: Instant? = null
        private set
    private val manualRequested = AtomicBoolean()
    private val manualRunning = AtomicBoolean()

    fun requestPreparation() {
        if (!manualRunning.get()) manualRequested.set(true)
    }

    fun manualPending(): Boolean = manualRequested.get() || manualRunning.get()

    @Scheduled(fixedDelay = 1000)
    fun prepareRequested() {
        if (!manualRequested.getAndSet(false)) return
        manualRunning.set(true)
        try {
            portal.prepare()
        } finally {
            manualRunning.set(false)
        }
    }

    @Scheduled(fixedDelay = 60000, initialDelay = 30000)
    fun prepareWhenDue() {
        runCatching { portal.prepareIfDue() }.onFailure {
            LoggerFactory.getLogger(Clock::class.java).error("Automatyczne przygotowanie: {}", it.javaClass.simpleName)
        }
    }

    @Scheduled(fixedRate = 3600000, initialDelay = 5000)
    fun run() {
        nextCycle = (nextCycle ?: Instant.now()).plusSeconds(3600)
        operator.start(hourly, JobParametersBuilder().addString("run", UUID.randomUUID().toString()).toJobParameters())
    }
}

@RestController
class CyclePanel(private val clock: Clock, private val portal: Portal,
                 private val db: org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate) {
    @GetMapping("/cycle")
    fun status() = mapOf("cycle" to clock.nextCycle?.toEpochMilli(),
        "archive" to portal.nextArchive?.toEpochMilli(),
        "report" to portal.nextReportAllowed()?.toEpochMilli(), "pending" to clock.manualPending(), "waiting" to portal.waitingReason(),
        "readyCount" to portal.readyCount(), "readyDone" to portal.readyDoneAt()?.toEpochMilli())

    @PostMapping("/cycle/prepare")
    fun prepare() {
        audit(db,"cycle.prepare_now")
        clock.requestPreparation()
    }
}
