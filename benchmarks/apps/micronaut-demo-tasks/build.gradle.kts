plugins {
    id("io.micronaut.application") version "5.1.0"
    id("com.gradleup.shadow") version "9.6.1"
}

group = "io.iridium4j.bench.tasks"
version = "1.0.0"

repositories {
    mavenCentral()
}

java {
    toolchain {
        languageVersion = JavaLanguageVersion.of(25)
    }
}

dependencies {
    implementation(platform("io.micronaut.platform:micronaut-platform:5.2.10"))
    implementation("io.micronaut:micronaut-http-server-netty")
    implementation("io.micronaut.serde:micronaut-serde-jackson")
    annotationProcessor("io.micronaut.serde:micronaut-serde-processor")
    implementation("io.micronaut.validation:micronaut-validation")
    annotationProcessor("io.micronaut.validation:micronaut-validation-processor")
    runtimeOnly("ch.qos.logback:logback-classic")
}

application {
    mainClass = "io.iridium4j.bench.tasks.MicronautTasksApplication"
}

micronaut {
    version = "5.2.10"
    runtime("netty")
    testRuntime("junit5")
    processing {
        incremental(true)
        annotations("io.iridium4j.bench.tasks.*")
    }
}

tasks.shadowJar {
    archiveClassifier.set("all")
    mergeServiceFiles()
}
