package io.iridium4j.bench.tasks.model;

import io.iridium4j.bench.tasks.service.HtmlEscaper;
import io.micronaut.serde.annotation.Serdeable;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

@Serdeable
public record CreateTaskRequest(
    @NotBlank @Size(min = 2, max = 120) String title,
    @Size(max = 500) String description,
    @Pattern(regexp = "LOW|MEDIUM|HIGH") String priority) {

  public CreateTaskRequest {
    title = HtmlEscaper.escape(title);
    description = HtmlEscaper.escape(description);
  }
}
