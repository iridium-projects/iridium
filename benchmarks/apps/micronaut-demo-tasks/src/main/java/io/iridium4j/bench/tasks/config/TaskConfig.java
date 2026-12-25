package io.iridium4j.bench.tasks.config;

import io.micronaut.context.annotation.ConfigurationProperties;
import io.micronaut.core.bind.annotation.Bindable;

@ConfigurationProperties("tasks")
public record TaskConfig(
    @Bindable(defaultValue = "100") int maxTasks,
    @Bindable(defaultValue = "MEDIUM") String defaultPriority,
    @Bindable(defaultValue = "true") boolean seedSampleData) {
}
