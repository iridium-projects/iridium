package io.iridium4j.bench.tasks.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

@ConfigurationProperties("tasks")
public record TaskConfig(
    @DefaultValue("100") int maxTasks,
    @DefaultValue("MEDIUM") String defaultPriority,
    @DefaultValue("true") boolean seedSampleData) {
}
