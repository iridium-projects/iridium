package io.iridium4j.bench.tasks.model;

import java.util.List;

public record ValidationErrorResponse(int status, String error, List<FieldViolation> violations) {
}
