package io.iridium4j.bench.tasks.model;

import java.util.List;

public record TaskListResponse(List<Task> tasks, int total) {
}
