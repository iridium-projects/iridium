package io.iridium4j.bench.tasks.middleware;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.UUID;

@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class RequestLoggingFilter extends OncePerRequestFilter {

  private static final Logger LOG = LoggerFactory.getLogger(RequestLoggingFilter.class);
  private static final String REQUEST_ID_HEADER = "X-Request-Id";
  private static final String RESPONSE_TIME_HEADER = "X-Response-Time-Ms";

  @Override
  protected void doFilterInternal(
      final HttpServletRequest request,
      final HttpServletResponse response,
      final FilterChain filterChain) throws ServletException, IOException {
    final String incomingId = request.getHeader(REQUEST_ID_HEADER);
    final String requestId = (incomingId == null || incomingId.isBlank())
        ? UUID.randomUUID().toString()
        : incomingId;
    response.setHeader(REQUEST_ID_HEADER, requestId);

    final long startNanos = System.nanoTime();
    try {
      filterChain.doFilter(request, response);
    } finally {
      final long elapsedMs = (System.nanoTime() - startNanos) / 1_000_000L;
      LOG.info("[{}] {} {} -> {} ({} ms)",
          requestId, request.getMethod(), request.getRequestURI(), response.getStatus(), elapsedMs);
      if (!response.isCommitted()) {
        response.setHeader(RESPONSE_TIME_HEADER, Long.toString(elapsedMs));
      }
    }
  }
}
