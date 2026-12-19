# Middleware

Middleware intercepts requests before they reach a route handler. It is an ordered, functional chain around the terminal handler. A middleware decides whether to continue by calling the continuation it receives.

## Interface

`cc.asylum.iridium.web.middleware.Middleware` is a `@FunctionalInterface`:

```java
Response<?> handle(Request request, Next next) throws Exception;

default int priority() {
  return 0;
}

interface Next {
  Response<?> proceed() throws Exception;
}
```

## Writing middleware

A middleware is registered when it is a `@Component` class assignable to `Middleware` and has exactly one constructor, the same construction rule as any bean.

```java
@Component
public final class RequestId implements Middleware {
  private final Tracer tracer;

  public RequestId(final Tracer tracer) {
    this.tracer = tracer;
  }

  @Override
  public int priority() {
    return -10;
  }

  @Override
  public Response<?> handle(final Request request, final Next next) throws Exception {
    final String id = request.header("X-Request-Id");
    tracer.record(id);
    return next.proceed();
  }
}
```

`RequestId` runs before default-priority middleware because its priority is `-10`.

## Ordering and execution

`Router` collects middleware via `use(Middleware)` and lazily builds a chain sorted with `Comparator.comparingInt(Middleware::priority)`. Lower numbers run first. The sorted list is cached until the next `use` call.

`MiddlewareChain` wraps the terminal handler: `invoke` builds a `Next` for index `0`; each step calls `middleware.handle(request, next(index + 1))`, and the final step calls the handler.

Consequences:

- Middleware always runs in the chain, before the handler.
- A middleware that returns without calling `next.proceed()` short-circuits the chain; the handler never runs.
- An empty chain invokes the handler directly.
- An exception from any middleware or the handler propagates out of the router.
- There is no order annotation and no name-based ordering; ordering is the numeric `priority()` only.

```text
priority -10  ->  priority 0  ->  handler
                 \-- no proceed -> response returned early
```

## Registration

`WebModel` discovers `@Component` classes assignable to `Middleware` in the processing round. The generated `WebRegistrarGenerated` constructs each from the bean pool and calls `router.use(...)` before registering controller routes. Programs can also register middleware directly:

```java
router.use((request, next) -> {
  if (request.header("Authorization") == null) {
    return Response.status(401).build();
  }
  return next.proceed();
});
```

See also: [routing.md](routing.md), [responses.md](responses.md), [webserver.md](webserver.md), [../core/dependency-injection.md](../core/dependency-injection.md).
