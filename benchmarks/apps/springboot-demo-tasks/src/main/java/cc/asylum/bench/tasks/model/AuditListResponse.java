package cc.asylum.bench.tasks.model;

import java.util.List;

public record AuditListResponse(List<AuditEntry> entries, int total) {
}
