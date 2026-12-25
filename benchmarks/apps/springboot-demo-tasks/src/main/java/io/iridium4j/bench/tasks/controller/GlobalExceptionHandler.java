package io.iridium4j.bench.tasks.controller;

import io.iridium4j.bench.tasks.model.ApiError;
import io.iridium4j.bench.tasks.model.FieldViolation;
import io.iridium4j.bench.tasks.model.ValidationErrorResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.List;

@RestControllerAdvice
public class GlobalExceptionHandler {

  @ExceptionHandler(MethodArgumentNotValidException.class)
  public ResponseEntity<ValidationErrorResponse> onValidation(
      final MethodArgumentNotValidException ex) {
    final List<FieldViolation> violations = ex.getBindingResult().getFieldErrors().stream()
        .map(FieldError::getField)
        .map(field -> ex.getBindingResult().getFieldError(field))
        .map(error -> new FieldViolation(
            error.getField(),
            error.getDefaultMessage() == null ? "invalid" : error.getDefaultMessage(),
            error.getRejectedValue() == null ? null : String.valueOf(error.getRejectedValue())))
        .toList();
    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
        .body(new ValidationErrorResponse(400, "Validation failed", violations));
  }

  @ExceptionHandler(HttpMessageNotReadableException.class)
  public ResponseEntity<ApiError> onUnreadable(final HttpMessageNotReadableException ex) {
    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
        .body(new ApiError(400, "Malformed request body"));
  }
}
