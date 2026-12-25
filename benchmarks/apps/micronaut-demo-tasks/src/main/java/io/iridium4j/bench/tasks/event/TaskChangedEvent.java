package io.iridium4j.bench.tasks.event;

public record TaskChangedEvent(
    String action,
    long taskId,
    String title,
    String timestamp) {
}
