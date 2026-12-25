package io.iridium4j.bench.tasks.model;

import io.micronaut.serde.annotation.Serdeable;

@Serdeable
public record FieldViolation(String field, String message, String invalidValue) {
}
