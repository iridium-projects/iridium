package io.iridium4j.bench.tasks.service;

import io.iridium4j.bench.tasks.config.TaskConfig;
import io.iridium4j.bench.tasks.event.TaskChangedEvent;
import io.iridium4j.bench.tasks.model.CreateTaskRequest;
import io.iridium4j.bench.tasks.model.Task;
import io.iridium4j.bench.tasks.model.UpdateTaskRequest;
import io.micronaut.context.event.ApplicationEventPublisher;
import jakarta.inject.Singleton;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

@Singleton
public class TaskService {

  private static final Logger LOG = LoggerFactory.getLogger(TaskService.class);

  private final TaskConfig config;
  private final ApplicationEventPublisher<TaskChangedEvent> events;
  private final ConcurrentHashMap<Long, Task> store = new ConcurrentHashMap<>();
  private final AtomicLong idSequence = new AtomicLong(0);

  public TaskService(final TaskConfig config, final ApplicationEventPublisher<TaskChangedEvent> events) {
    this.config = config;
    this.events = events;
    if (config.seedSampleData()) {
      seed();
    }
  }

  public List<Task> list(final Optional<Boolean> completed, final Optional<String> priority) {
    return store.values().stream()
        .filter(task -> completed.map(flag -> task.completed() == flag).orElse(true))
        .filter(task -> priority.map(p -> task.priority().equalsIgnoreCase(p)).orElse(true))
        .sorted(Comparator.comparingLong(Task::id))
        .toList();
  }

  public Optional<Task> findById(final long id) {
    return Optional.ofNullable(store.get(id));
  }

  public Optional<Task> create(final CreateTaskRequest request) {
    if (store.size() >= config.maxTasks()) {
      return Optional.empty();
    }
    final long id = idSequence.incrementAndGet();
    final String priority = request.priority() == null || request.priority().isBlank()
        ? config.defaultPriority()
        : request.priority();
    final String description = request.description() == null ? "" : request.description();
    final Task task = new Task(
        id,
        request.title(),
        description,
        priority,
        false,
        Instant.now().toString());
    store.put(id, task);
    publish("CREATED", task);
    return Optional.of(task);
  }

  public Optional<Task> update(final UpdateTaskRequest request) {
    final Task existing = store.get(request.id());
    if (existing == null) {
      return Optional.empty();
    }
    final String priority = request.priority() == null || request.priority().isBlank()
        ? existing.priority()
        : request.priority();
    final String description = request.description() == null ? "" : request.description();
    final Task updated = new Task(
        existing.id(),
        request.title(),
        description,
        priority,
        request.completed(),
        existing.createdAt());
    store.put(updated.id(), updated);
    publish("UPDATED", updated);
    return Optional.of(updated);
  }

  public Optional<Task> complete(final long id) {
    final Task existing = store.get(id);
    if (existing == null) {
      return Optional.empty();
    }
    final Task completed = new Task(
        existing.id(),
        existing.title(),
        existing.description(),
        existing.priority(),
        true,
        existing.createdAt());
    store.put(id, completed);
    publish("COMPLETED", completed);
    return Optional.of(completed);
  }

  public boolean delete(final long id) {
    final Task removed = store.remove(id);
    if (removed == null) {
      return false;
    }
    publish("DELETED", removed);
    return true;
  }

  public int count() {
    return store.size();
  }

  public int maxTasks() {
    return config.maxTasks();
  }

  private void seed() {
    seedTask(
        "Explore Iridium compile-time DI",
        "Check generated BeanRegistrarGenerated and WebRegistrarGenerated classes.",
        "HIGH");
    seedTask(
        "Inspect OpenAPI documentation",
        "Open /api-docs in a browser or fetch /api-docs/openapi.json.",
        "MEDIUM");
    seedTask(
        "Check Actuator health and metrics",
        "Query /actuator/health, /actuator/info, and /actuator/metrics.",
        "LOW");
  }

  private void seedTask(final String title, final String description, final String priority) {
    final long id = idSequence.incrementAndGet();
    final Task task = new Task(id, title, description, priority, false, Instant.now().toString());
    store.put(id, task);
  }

  private void publish(final String action, final Task task) {
    events.publishEvent(new TaskChangedEvent(
        action,
        task.id(),
        task.title(),
        Instant.now().toString()));
  }
}
