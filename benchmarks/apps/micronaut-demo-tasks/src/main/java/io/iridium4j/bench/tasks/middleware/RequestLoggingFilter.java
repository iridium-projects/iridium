package io.iridium4j.bench.tasks.middleware;

import io.micronaut.http.HttpRequest;
import io.micronaut.http.MutableHttpResponse;
import io.micronaut.http.annotation.RequestFilter;
import io.micronaut.http.annotation.ResponseFilter;
import io.micronaut.http.annotation.ServerFilter;
import jakarta.inject.Singleton;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.UUID;

@Singleton
@ServerFilter("/**")
public class RequestLoggingFilter {

  private static final Logger LOG = LoggerFactory.getLogger(RequestLoggingFilter.class);
  private static final String REQUEST_ID_HEADER = "X-Request-Id";
  private static final String RESPONSE_TIME_HEADER = "X-Response-Time-Ms";
  private static final String REQUEST_ID_ATTR = RequestLoggingFilter.class.getName() + ".requestId";
  private static final String START_ATTR = RequestLoggingFilter.class.getName() + ".startNanos";

  @RequestFilter
  public void filterRequest(final HttpRequest<?> request) {
    final String incomingId = request.getHeaders().get(REQUEST_ID_HEADER);
    final String requestId = (incomingId == null || incomingId.isBlank())
        ? UUID.randomUUID().toString()
        : incomingId;
    request.setAttribute(REQUEST_ID_ATTR, requestId);
    request.setAttribute(START_ATTR, System.nanoTime());
  }

  @ResponseFilter
  public void filterResponse(final HttpRequest<?> request, final MutableHttpResponse<?> response) {
    final Object requestIdObj = request.getAttribute(REQUEST_ID_ATTR).orElse(null);
    final String requestId = requestIdObj == null
        ? UUID.randomUUID().toString()
        : String.valueOf(requestIdObj);
    final long startNanos = request.getAttribute(START_ATTR, Long.class).orElse(System.nanoTime());
    final long elapsedMs = (System.nanoTime() - startNanos) / 1_000_000L;

    LOG.info("[{}] {} {} -> {} ({} ms)",
        requestId, request.getMethod(), request.getPath(), response.getStatus().getCode(), elapsedMs);

    response.header(REQUEST_ID_HEADER, requestId);
    response.header(RESPONSE_TIME_HEADER, Long.toString(elapsedMs));
  }
}
