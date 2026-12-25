package io.iridium4j.bench.tasks.event;

import io.iridium4j.bench.tasks.model.AuditEntry;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.ObservesAsync;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedDeque;

@ApplicationScoped
public class TaskAuditListener {

  private static final Logger LOG = LoggerFactory.getLogger(TaskAuditListener.class);
  private static final int MAX_ENTRIES = 200;

  private final Deque<AuditEntry> entries = new ConcurrentLinkedDeque<>();

  public void onTaskChanged(@ObservesAsync final TaskChangedEvent event) {
    final AuditEntry entry = new AuditEntry(
        event.action(),
        event.taskId(),
        event.title(),
        event.timestamp());
    entries.addFirst(entry);
    while (entries.size() > MAX_ENTRIES) {
      entries.pollLast();
    }
    LOG.info("Audit event: action={} taskId={} title='{}'",
        event.action(), event.taskId(), event.title());
  }

  public List<AuditEntry> recent(final int limit) {
    final int cap = Math.max(1, Math.min(limit, MAX_ENTRIES));
    final List<AuditEntry> result = new ArrayList<>();
    for (final AuditEntry entry : entries) {
      if (result.size() >= cap) {
        break;
      }
      result.add(entry);
    }
    return List.copyOf(result);
  }
}
