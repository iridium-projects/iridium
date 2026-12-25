package io.iridium4j.bench.tasks.model;

public record Task(
    long id,
    String title,
    String description,
    String priority,
    boolean completed,
    String createdAt) {
}
