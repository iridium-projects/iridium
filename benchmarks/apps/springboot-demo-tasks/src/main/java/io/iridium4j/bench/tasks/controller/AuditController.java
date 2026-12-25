package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.event.TaskAuditListener;
import io.iridium4j.bench.tasks.model.AuditEntry;
import io.iridium4j.bench.tasks.model.AuditListResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/audit")
public class AuditController {

  private final TaskAuditListener audit;

  public AuditController(final TaskAuditListener audit) {
    this.audit = audit;
  }

  @GetMapping
  public AuditListResponse recent(@RequestParam(defaultValue = "20") final int limit) {
    final List<AuditEntry> entries = audit.recent(limit);
    return new AuditListResponse(entries, entries.size());
  }
}
