# Middleware

Middleware intercepts requests before they reach a route handler. It is an ordered, functional chain around the terminal handler. A middleware decides whether to continue by calling the continuation it receives.

## Interface

`io.iridium4j.web.middleware.MiddlewareHandler` is a `@FunctionalInterface`:

```java
Response<?> handle(Request request, Next next) throws Exception;

default boolean blocking() {
  return false;
}

interface Next {
  Response<?> proceed() throws Exception;
}
```

## Writing middleware

A middleware is registered when it is a class annotated with `@Middleware` (`io.iridium4j.core.component.Middleware`), assignable to `MiddlewareHandler`, and has exactly one constructor, the same construction rule as any bean.

```java
@Middleware(priority = -10)
public final class RequestId implements MiddlewareHandler {
  private final Tracer tracer;

  public RequestId(final Tracer tracer) {
    this.tracer = tracer;
  }

  @Override
  public Response<?> handle(final Request request, final Next next) throws Exception {
    final String id = request.header("X-Request-Id");
    tracer.record(id);
    return next.proceed();
  }
}
```

`RequestId` runs before default-priority middleware because its `@Middleware(priority = -10)` priority is `-10` (default is `0`). Blocking middleware can set `@Middleware(blocking = true)`, override `MiddlewareHandler.blocking()`, or add `@Blocking`.

## Ordering and execution

`Router` collects middleware via `use(MiddlewareHandler, int)` and `use(MiddlewareHandler, boolean, int)`, storing each handler with its priority in a `MiddlewareEntry`. It lazily builds a chain sorted by `MiddlewareEntry::compareTo` (ascending priority; lower numbers run first). The sorted list is cached until the next `use` call.

`MiddlewareChain` wraps the terminal handler: `invoke` builds a `Next` for index `0`; each step calls `middlewareHandler.handle(request, next(index + 1))`, and the final step calls the handler.

Consequences:

- Middleware always runs in the chain, before the handler.
- A middleware that returns without calling `next.proceed()` short-circuits the chain; the handler never runs.
- An empty chain invokes the handler directly.
- An exception from any middleware or the handler propagates out of the router.
- Ordering is driven by the numeric priority passed to `@Middleware(priority = ...)` (or `router.use(..., priority)`).

```text
priority -10  ->  priority 0  ->  handler
                 \-- no proceed -> response returned early
```

## Registration

`WebModel` discovers `@Middleware` classes assignable to `MiddlewareHandler` in the processing round. The generated `WebRegistrarGenerated` constructs each from the bean pool and calls `router.use(...)` with its blocking flag and annotation priority before registering controller routes. Programs can also register middleware directly:

```java
router.use((request, next) -> {
  if (request.header("Authorization") == null) {
    return Response.status(401).build();
  }
  return next.proceed();
}, 0);
```

See also: [routing.md](routing.md), [responses.md](responses.md), [webserver.md](webserver.md), [../core/dependency-injection.md](../core/dependency-injection.md).
