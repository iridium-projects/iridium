package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.FieldViolation;
import io.iridium4j.bench.tasks.model.ValidationErrorResponse;
import io.micronaut.http.HttpRequest;
import io.micronaut.http.HttpResponse;
import io.micronaut.context.annotation.Primary;
import io.micronaut.http.annotation.Produces;
import io.micronaut.http.server.exceptions.ExceptionHandler;
import jakarta.inject.Singleton;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.ConstraintViolationException;

import java.util.List;

@Primary
@Produces
@Singleton
public class ValidationExceptionHandler
    implements ExceptionHandler<ConstraintViolationException, HttpResponse<?>> {

  @Override
  public HttpResponse<?> handle(
      final HttpRequest request,
      final ConstraintViolationException exception) {
    final List<FieldViolation> violations = exception.getConstraintViolations().stream()
        .map(this::toViolation)
        .toList();
    return HttpResponse.badRequest(new ValidationErrorResponse(400, "Validation failed", violations));
  }

  private FieldViolation toViolation(final ConstraintViolation<?> violation) {
    final String path = violation.getPropertyPath().toString();
    final int dot = path.lastIndexOf('.');
    final String field = dot >= 0 ? path.substring(dot + 1) : path;
    return new FieldViolation(
        field,
        violation.getMessage(),
        violation.getInvalidValue() == null ? null : String.valueOf(violation.getInvalidValue()));
  }
}
