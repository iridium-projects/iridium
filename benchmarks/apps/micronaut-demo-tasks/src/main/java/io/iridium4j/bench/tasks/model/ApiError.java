package io.iridium4j.bench.tasks.model;

import io.micronaut.serde.annotation.Serdeable;

@Serdeable
public record ApiError(int status, String error) {
}
