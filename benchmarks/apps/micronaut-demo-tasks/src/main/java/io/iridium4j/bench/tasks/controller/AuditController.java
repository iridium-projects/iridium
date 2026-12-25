package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.event.TaskAuditListener;
import io.iridium4j.bench.tasks.model.AuditEntry;
import io.iridium4j.bench.tasks.model.AuditListResponse;
import io.micronaut.http.MediaType;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Produces;
import io.micronaut.http.annotation.QueryValue;

import java.util.List;

@Controller("/api/audit")
public class AuditController {

  private final TaskAuditListener audit;

  public AuditController(final TaskAuditListener audit) {
    this.audit = audit;
  }

  @Get
  @Produces(MediaType.APPLICATION_JSON)
  public AuditListResponse recent(@QueryValue(defaultValue = "20") final int limit) {
    final List<AuditEntry> entries = audit.recent(limit);
    return new AuditListResponse(entries, entries.size());
  }
}
