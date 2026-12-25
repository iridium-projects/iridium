package io.iridium4j.bench.tasks.model;

public record AuditEntry(String action, long taskId, String title, String timestamp) {
}
