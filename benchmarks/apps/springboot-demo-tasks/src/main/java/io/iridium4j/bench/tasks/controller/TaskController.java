package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.ApiError;
import io.iridium4j.bench.tasks.model.CreateTaskRequest;
import io.iridium4j.bench.tasks.model.Task;
import io.iridium4j.bench.tasks.model.TaskListResponse;
import io.iridium4j.bench.tasks.model.UpdateTaskRequest;
import io.iridium4j.bench.tasks.service.TaskService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.net.URI;
import java.util.List;
import java.util.Optional;

@RestController
@RequestMapping("/api/tasks")
public class TaskController {

  private final TaskService tasks;

  public TaskController(final TaskService tasks) {
    this.tasks = tasks;
  }

  @GetMapping
  public TaskListResponse list(
      @RequestParam(required = false) final Boolean completed,
      @RequestParam(required = false) final String priority) {
    final List<Task> items = tasks.list(Optional.ofNullable(completed), Optional.ofNullable(priority));
    return new TaskListResponse(items, items.size());
  }

  @GetMapping(value = "/xml", produces = MediaType.APPLICATION_XML_VALUE)
  public TaskListResponse listXml() {
    final List<Task> items = tasks.list(Optional.empty(), Optional.empty());
    return new TaskListResponse(items, items.size());
  }

  @GetMapping("/{id}")
  public ResponseEntity<?> get(@PathVariable("id") final long id) {
    return tasks.findById(id)
        .<ResponseEntity<?>>map(ResponseEntity::ok)
        .orElseGet(() -> ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found")));
  }

  @PostMapping
  public ResponseEntity<?> create(@Valid @RequestBody final CreateTaskRequest request) {
    return tasks.create(request)
        .<ResponseEntity<?>>map(created -> ResponseEntity.created(URI.create("/api/tasks/" + created.id()))
            .body(created))
        .orElseGet(() -> ResponseEntity.status(HttpStatus.CONFLICT)
            .body(new ApiError(409, "Task store capacity reached (" + tasks.maxTasks() + ")")));
  }

  @PutMapping
  public ResponseEntity<?> update(@Valid @RequestBody final UpdateTaskRequest request) {
    return tasks.update(request)
        .<ResponseEntity<?>>map(ResponseEntity::ok)
        .orElseGet(() -> ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + request.id() + " not found")));
  }

  @PatchMapping("/{id}/complete")
  public ResponseEntity<?> complete(@PathVariable("id") final long id) {
    return tasks.complete(id)
        .<ResponseEntity<?>>map(ResponseEntity::ok)
        .orElseGet(() -> ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found")));
  }

  @DeleteMapping("/{id}")
  public ResponseEntity<?> delete(@PathVariable("id") final long id) {
    return tasks.delete(id)
        ? ResponseEntity.noContent().build()
        : ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found"));
  }
}
