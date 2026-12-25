package io.iridium4j.bench.tasks.middleware;

import jakarta.annotation.Priority;
import jakarta.ws.rs.container.ContainerRequestContext;
import jakarta.ws.rs.container.ContainerRequestFilter;
import jakarta.ws.rs.container.ContainerResponseContext;
import jakarta.ws.rs.container.ContainerResponseFilter;
import jakarta.ws.rs.ext.Provider;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.util.UUID;

@Provider
@Priority(1)
public class RequestLoggingFilter implements ContainerRequestFilter, ContainerResponseFilter {

  private static final Logger LOG = LoggerFactory.getLogger(RequestLoggingFilter.class);
  private static final String REQUEST_ID_HEADER = "X-Request-Id";
  private static final String RESPONSE_TIME_HEADER = "X-Response-Time-Ms";
  private static final String REQUEST_ID_PROP = RequestLoggingFilter.class.getName() + ".requestId";
  private static final String START_PROP = RequestLoggingFilter.class.getName() + ".startNanos";
  private static final String METHOD_PROP = RequestLoggingFilter.class.getName() + ".method";
  private static final String PATH_PROP = RequestLoggingFilter.class.getName() + ".path";

  @Override
  public void filter(final ContainerRequestContext requestContext) throws IOException {
    final String incomingId = requestContext.getHeaderString(REQUEST_ID_HEADER);
    final String requestId = (incomingId == null || incomingId.isBlank())
        ? UUID.randomUUID().toString()
        : incomingId;
    requestContext.setProperty(REQUEST_ID_PROP, requestId);
    requestContext.setProperty(START_PROP, System.nanoTime());
    requestContext.setProperty(METHOD_PROP, requestContext.getMethod());
    requestContext.setProperty(PATH_PROP, requestContext.getUriInfo().getPath());
  }

  @Override
  public void filter(
      final ContainerRequestContext requestContext,
      final ContainerResponseContext responseContext) throws IOException {
    final Object requestIdObj = requestContext.getProperty(REQUEST_ID_PROP);
    final String requestId = requestIdObj == null
        ? UUID.randomUUID().toString()
        : String.valueOf(requestIdObj);
    final Object startObj = requestContext.getProperty(START_PROP);
    final long startNanos = startObj instanceof Long value ? value : System.nanoTime();
    final long elapsedMs = (System.nanoTime() - startNanos) / 1_000_000L;
    final String method = String.valueOf(requestContext.getProperty(METHOD_PROP));
    final String path = String.valueOf(requestContext.getProperty(PATH_PROP));

    LOG.info("[{}] {} {} -> {} ({} ms)",
        requestId, method, path, responseContext.getStatus(), elapsedMs);

    responseContext.getHeaders().putSingle(REQUEST_ID_HEADER, requestId);
    responseContext.getHeaders().putSingle(RESPONSE_TIME_HEADER, Long.toString(elapsedMs));
  }
}
