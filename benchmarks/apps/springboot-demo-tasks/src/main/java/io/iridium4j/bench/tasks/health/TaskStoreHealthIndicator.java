package io.iridium4j.bench.tasks.health;

import io.iridium4j.bench.tasks.service.TaskService;
import org.springframework.boot.health.contributor.Health;
import org.springframework.boot.health.contributor.HealthIndicator;
import org.springframework.stereotype.Component;

@Component("taskStore")
public class TaskStoreHealthIndicator implements HealthIndicator {

  private final TaskService tasks;

  public TaskStoreHealthIndicator(final TaskService tasks) {
    this.tasks = tasks;
  }

  @Override
  public Health health() {
    final int count = tasks.count();
    final int max = tasks.maxTasks();
    final int utilization = max > 0 ? (int) Math.round((count * 100.0) / max) : 100;

    final Health.Builder builder = count >= max ? Health.outOfService() : Health.up();
    return builder
        .withDetail("taskCount", count)
        .withDetail("maxTasks", max)
        .withDetail("utilizationPercent", utilization)
        .build();
  }
}
