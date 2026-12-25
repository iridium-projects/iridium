package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.service.TaskService;
import io.micronaut.http.MediaType;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Produces;

import java.util.LinkedHashMap;
import java.util.Map;

@Controller("/actuator")
public class HealthController {

  private final TaskService tasks;

  public HealthController(final TaskService tasks) {
    this.tasks = tasks;
  }

  @Get("/health")
  @Produces(MediaType.APPLICATION_JSON)
  public Map<String, Object> health() {
    final int count = tasks.count();
    final int max = tasks.maxTasks();
    final int utilization = max > 0 ? (int) Math.round((count * 100.0) / max) : 100;
    final String status = count >= max ? "OUT_OF_SERVICE" : "UP";

    final Map<String, Object> details = new LinkedHashMap<>();
    details.put("taskCount", count);
    details.put("maxTasks", max);
    details.put("utilizationPercent", utilization);

    final Map<String, Object> taskStore = new LinkedHashMap<>();
    taskStore.put("status", status);
    taskStore.put("details", details);

    final Map<String, Object> components = new LinkedHashMap<>();
    components.put("taskStore", taskStore);

    final Map<String, Object> body = new LinkedHashMap<>();
    body.put("status", status);
    body.put("details", Map.of("components", components));
    return body;
  }
}
