package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.ApiError;
import io.iridium4j.bench.tasks.model.CreateTaskRequest;
import io.iridium4j.bench.tasks.model.Task;
import io.iridium4j.bench.tasks.model.TaskListResponse;
import io.iridium4j.bench.tasks.model.UpdateTaskRequest;
import io.iridium4j.bench.tasks.service.HtmlEscaper;
import io.iridium4j.bench.tasks.service.TaskService;
import io.micronaut.http.HttpResponse;
import io.micronaut.http.HttpStatus;
import io.micronaut.http.MediaType;
import io.micronaut.http.annotation.Body;
import io.micronaut.http.annotation.Consumes;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Delete;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Patch;
import io.micronaut.http.annotation.PathVariable;
import io.micronaut.http.annotation.Post;
import io.micronaut.http.annotation.Produces;
import io.micronaut.http.annotation.Put;
import io.micronaut.http.annotation.QueryValue;
import jakarta.validation.Valid;

import java.util.List;
import java.util.Optional;

@Controller("/api/tasks")
public class TaskController {

  private final TaskService tasks;

  public TaskController(final TaskService tasks) {
    this.tasks = tasks;
  }

  @Get
  @Produces(MediaType.APPLICATION_JSON)
  public TaskListResponse list(
      @QueryValue final Optional<Boolean> completed,
      @QueryValue final Optional<String> priority) {
    final List<Task> items = tasks.list(completed, priority);
    return new TaskListResponse(items, items.size());
  }

  @Get("/xml")
  @Produces(MediaType.APPLICATION_XML)
  public String listXml() {
    final List<Task> items = tasks.list(Optional.empty(), Optional.empty());
    final StringBuilder xml = new StringBuilder(512);
    xml.append("<TaskListResponse><tasks>");
    for (final Task task : items) {
      xml.append("<task>")
          .append("<id>").append(task.id()).append("</id>")
          .append("<title>").append(HtmlEscaper.escape(task.title())).append("</title>")
          .append("<description>").append(HtmlEscaper.escape(task.description())).append("</description>")
          .append("<priority>").append(task.priority()).append("</priority>")
          .append("<completed>").append(task.completed()).append("</completed>")
          .append("<createdAt>").append(task.createdAt()).append("</createdAt>")
          .append("</task>");
    }
    xml.append("</tasks><total>").append(items.size()).append("</total></TaskListResponse>");
    return xml.toString();
  }

  @Get("/{id}")
  @Produces(MediaType.APPLICATION_JSON)
  public HttpResponse<?> get(@PathVariable("id") final long id) {
    return tasks.findById(id)
        .<HttpResponse<?>>map(HttpResponse::ok)
        .orElseGet(() -> HttpResponse.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found")));
  }

  @Post
  @Consumes(MediaType.APPLICATION_JSON)
  @Produces(MediaType.APPLICATION_JSON)
  public HttpResponse<?> create(@Valid @Body final CreateTaskRequest request) {
    return tasks.create(request)
        .<HttpResponse<?>>map(created -> HttpResponse.status(HttpStatus.CREATED)
            .header("Location", "/api/tasks/" + created.id())
            .body(created))
        .orElseGet(() -> HttpResponse.status(HttpStatus.CONFLICT)
            .body(new ApiError(409, "Task store capacity reached (" + tasks.maxTasks() + ")")));
  }

  @Put
  @Consumes(MediaType.APPLICATION_JSON)
  @Produces(MediaType.APPLICATION_JSON)
  public HttpResponse<?> update(@Valid @Body final UpdateTaskRequest request) {
    return tasks.update(request)
        .<HttpResponse<?>>map(HttpResponse::ok)
        .orElseGet(() -> HttpResponse.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + request.id() + " not found")));
  }

  @Patch("/{id}/complete")
  @Produces(MediaType.APPLICATION_JSON)
  public HttpResponse<?> complete(@PathVariable("id") final long id) {
    return tasks.complete(id)
        .<HttpResponse<?>>map(HttpResponse::ok)
        .orElseGet(() -> HttpResponse.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found")));
  }

  @Delete("/{id}")
  @Produces(MediaType.APPLICATION_JSON)
  public HttpResponse<?> delete(@PathVariable("id") final long id) {
    return tasks.delete(id)
        ? HttpResponse.noContent()
        : HttpResponse.status(HttpStatus.NOT_FOUND)
            .body(new ApiError(404, "Task " + id + " not found"));
  }
}
