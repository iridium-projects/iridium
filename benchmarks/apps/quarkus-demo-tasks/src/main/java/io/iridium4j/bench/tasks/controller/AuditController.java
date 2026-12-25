package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.event.TaskAuditListener;
import io.iridium4j.bench.tasks.model.AuditEntry;
import io.iridium4j.bench.tasks.model.AuditListResponse;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.QueryParam;
import jakarta.ws.rs.core.MediaType;

import java.util.List;

@Path("/api/audit")
@ApplicationScoped
public class AuditController {

  private final TaskAuditListener audit;

  @Inject
  public AuditController(final TaskAuditListener audit) {
    this.audit = audit;
  }

  @GET
  @Produces(MediaType.APPLICATION_JSON)
  public AuditListResponse recent(@QueryParam("limit") @jakarta.ws.rs.DefaultValue("20") final int limit) {
    final List<AuditEntry> entries = audit.recent(limit);
    return new AuditListResponse(entries, entries.size());
  }
}
