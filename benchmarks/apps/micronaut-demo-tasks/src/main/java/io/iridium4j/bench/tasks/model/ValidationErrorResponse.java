package io.iridium4j.bench.tasks.model;

import io.micronaut.serde.annotation.Serdeable;

import java.util.List;

@Serdeable
public record ValidationErrorResponse(int status, String error, List<FieldViolation> violations) {
}
