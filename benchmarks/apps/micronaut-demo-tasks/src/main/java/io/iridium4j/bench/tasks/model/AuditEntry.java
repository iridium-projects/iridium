package io.iridium4j.bench.tasks.model;

import io.micronaut.serde.annotation.Serdeable;

@Serdeable
public record AuditEntry(String action, long taskId, String title, String timestamp) {
}
