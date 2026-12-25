package io.iridium4j.bench.tasks.model;

import io.micronaut.serde.annotation.Serdeable;

@Serdeable
public record Task(
    long id,
    String title,
    String description,
    String priority,
    boolean completed,
    String createdAt) {
}
