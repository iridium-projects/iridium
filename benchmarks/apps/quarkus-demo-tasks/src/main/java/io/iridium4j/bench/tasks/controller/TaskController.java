package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.ApiError;
import io.iridium4j.bench.tasks.model.CreateTaskRequest;
import io.iridium4j.bench.tasks.model.Task;
import io.iridium4j.bench.tasks.model.TaskListResponse;
import io.iridium4j.bench.tasks.model.UpdateTaskRequest;
import io.iridium4j.bench.tasks.service.HtmlEscaper;
import io.iridium4j.bench.tasks.service.TaskService;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.DELETE;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.PATCH;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.PUT;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.PathParam;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.QueryParam;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

import java.util.List;
import java.util.Optional;

@Path("/api/tasks")
@ApplicationScoped
public class TaskController {

  private final TaskService tasks;

  @Inject
  public TaskController(final TaskService tasks) {
    this.tasks = tasks;
  }

  @GET
  @Produces(MediaType.APPLICATION_JSON)
  public TaskListResponse list(
      @QueryParam("completed") final Boolean completed,
      @QueryParam("priority") final String priority) {
    final List<Task> items = tasks.list(Optional.ofNullable(completed), Optional.ofNullable(priority));
    return new TaskListResponse(items, items.size());
  }

  @GET
  @Path("/xml")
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

  @GET
  @Path("/{id}")
  @Produces(MediaType.APPLICATION_JSON)
  public Response get(@PathParam("id") final long id) {
    return tasks.findById(id)
        .map(task -> Response.ok(task).build())
        .orElseGet(() -> Response.status(Response.Status.NOT_FOUND)
            .entity(new ApiError(404, "Task " + id + " not found"))
            .build());
  }

  @POST
  @Consumes(MediaType.APPLICATION_JSON)
  @Produces(MediaType.APPLICATION_JSON)
  public Response create(@Valid final CreateTaskRequest request) {
    return tasks.create(request)
        .map(created -> Response.status(Response.Status.CREATED)
            .header("Location", "/api/tasks/" + created.id())
            .entity(created)
            .build())
        .orElseGet(() -> Response.status(Response.Status.CONFLICT)
            .entity(new ApiError(409, "Task store capacity reached (" + tasks.maxTasks() + ")"))
            .build());
  }

  @PUT
  @Consumes(MediaType.APPLICATION_JSON)
  @Produces(MediaType.APPLICATION_JSON)
  public Response update(@Valid final UpdateTaskRequest request) {
    return tasks.update(request)
        .map(updated -> Response.ok(updated).build())
        .orElseGet(() -> Response.status(Response.Status.NOT_FOUND)
            .entity(new ApiError(404, "Task " + request.id() + " not found"))
            .build());
  }

  @PATCH
  @Path("/{id}/complete")
  @Produces(MediaType.APPLICATION_JSON)
  public Response complete(@PathParam("id") final long id) {
    return tasks.complete(id)
        .map(completed -> Response.ok(completed).build())
        .orElseGet(() -> Response.status(Response.Status.NOT_FOUND)
            .entity(new ApiError(404, "Task " + id + " not found"))
            .build());
  }

  @DELETE
  @Path("/{id}")
  @Produces(MediaType.APPLICATION_JSON)
  public Response delete(@PathParam("id") final long id) {
    return tasks.delete(id)
        ? Response.noContent().build()
        : Response.status(Response.Status.NOT_FOUND)
            .entity(new ApiError(404, "Task " + id + " not found"))
            .build();
  }
}
