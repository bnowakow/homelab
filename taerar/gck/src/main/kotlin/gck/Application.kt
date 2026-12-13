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
class Clock(private val operator: JobOperator, private val hourly: Job) {
    @Scheduled(fixedRate = 3600000, initialDelay = 5000)
    fun run() {
        operator.start(hourly, JobParametersBuilder().addString("run", UUID.randomUUID().toString()).toJobParameters())
    }
}
