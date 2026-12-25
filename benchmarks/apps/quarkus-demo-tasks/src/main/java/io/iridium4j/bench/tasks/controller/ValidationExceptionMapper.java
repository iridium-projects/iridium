package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.FieldViolation;
import io.iridium4j.bench.tasks.model.ValidationErrorResponse;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.ConstraintViolationException;
import jakarta.ws.rs.core.Response;
import jakarta.ws.rs.ext.ExceptionMapper;
import jakarta.ws.rs.ext.Provider;

import java.util.List;

@Provider
public class ValidationExceptionMapper implements ExceptionMapper<ConstraintViolationException> {

  @Override
  public Response toResponse(final ConstraintViolationException exception) {
    final List<FieldViolation> violations = exception.getConstraintViolations().stream()
        .map(this::toViolation)
        .toList();
    return Response.status(Response.Status.BAD_REQUEST)
        .entity(new ValidationErrorResponse(400, "Validation failed", violations))
        .build();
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
