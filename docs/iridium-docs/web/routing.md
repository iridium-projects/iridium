# Routing

Controllers are beans whose methods are compiled into routes. `@RestController` marks the class, HTTP mapping annotations mark the methods, and an annotation processor emits a `WebRegistrar` that registers every route with the `Router`.

## Controllers

`@RestController` is itself meta-annotated with `@Register`, so the annotated class is constructed and placed in the bean pool like any other component. It has one member, `value()`, the route prefix:

```java
@RestController("/api")
public final class Users {
  private final Store store;

  public Users(final Store store) {
    this.store = store;
  }

  @GET("/users/{id}")
  public Response<User> one(@PathVariable final long id) {
    return Response.ok(store.get(id));
  }

  @POST("/users")
  public Response<?> create(@RequestBody final User user) {
    return Response.created("/api/users/" + user.id()).body(user);
  }
}
```

- Retention is `CLASS`; target is `TYPE`.
- `value()` defaults to `""`.
- The class must have exactly one constructor, the same rule as any `@Register` type. Otherwise generation reports `type must have exactly one constructor`.
- A class implementing a `@RestController` interface is also registered as a bean unless it is abstract or already carries a `@Register` meta-annotation.

## HTTP mapping annotations

Each mapping annotation fixes one HTTP verb through the `@HttpMapping` meta-annotation and exposes a `value()` for the method path relative to the controller prefix. Retention is `CLASS`; target is `METHOD`.

| Annotation | Verb |
|---|---|
| `@GET` | `GET` |
| `@POST` | `POST` |
| `@PUT` | `PUT` |
| `@PATCH` | `PATCH` |
| `@DELETE` | `DELETE` |
| `@HEAD` | `HEAD` |
| `@OPTIONS` | `OPTIONS` |
| `@PUSH` | `PUSH` |

`@HttpMapping` has a single `method()` member and is retained at `RUNTIME` as an annotation type. Controllers never reference it directly.

### Response type

`@Produces` declares the serialization of object bodies. It targets `METHOD`, is retained at `CLASS`, and defaults to `ResponseType.JSON`:

```java
@GET("/users/{id}")
@Produces(ResponseType.XML)
public Response<User> one(@PathVariable final long id) {
  return Response.ok(store.get(id));
}
```

Only `JSON` and `XML` are accepted. Any other value is a compile error (`@Produces supports only ResponseType.JSON and ResponseType.XML`). The generated handler rewrites a response to XML only when its current type is `JSON`, so `String` and `byte[]` responses keep their text and binary types.

## Paths and matching

The registered path is `Paths.join(prefix, methodPath)` and is normalized before storage:

- Both sides have surrounding `/` trimmed; empty plus empty yields `/`.
- `/api` plus `/users` yields `/api/users`.
- `Paths.normalize` turns `null` or `""` into `/`, adds a leading `/`, and removes a trailing `/` when the path is longer than `/`.

At dispatch the router normalizes the request method to upper case, strips the query string from the path, and normalizes it.

A path containing no `{` is **exact** and matched by a direct `method path` lookup. Everything else is a **variable** route:

- A segment of the form `{name}` captures the corresponding request segment as a path variable. A segment such as `{name` without a closing `}` is treated literally.
- The number of segments must match.
- Exact routes are tried first. Then variable routes are scanned in registration order and the first match wins.
- No match produces `Response.notFound().build()` — status `404` with a `null` body.

```java
router.register("GET", "/users/{id}", request -> Response.ok(request.pathVariable("id")));
```

`Router.readsBody(method, path)` only consults the exact-route table. The Undertow server uses it to decide whether to attach the request input stream, so a variable route does not receive a body from that server.

## Router, Route, Handler, Request

`Router` (`@Internal`, also a `@Component`) is the central registry and dispatcher:

```java
public void register(String method, String path, Handler handler);
public void use(MiddlewareHandler middlewareHandler, int priority);
public void use(MiddlewareHandler middlewareHandler, boolean blocking, int priority);
public Response<?> dispatch(Request request) throws Exception;
public boolean readsBody(String method, String path);
public static Router load();
```

- `register` builds a `Route`, normalizes the path, indexes exact routes, and appends variable routes to a per-method list.
- `use` adds a middleware and invalidates the cached chain.
- `dispatch` matches and invokes the handler through the middleware chain.
- `load` creates a router and runs every `WebRegistrar` discovered through `ServiceLoader`.

`Route` stores the normalized method, path, parsed segments, and path-variable names, and exposes `match(String[] actual)`, `exact()`, and `readsBody()`.

`Handler` is a functional interface:

```java
Response<?> handle(Request request) throws Exception;
default boolean readsBody() { return false; }
```

When a handler reports `readsBody() == true` and the request has no materialized body, the router reads the input stream (closing it) and attaches the bytes. A missing input becomes an empty byte array.

`Request` is an immutable request value exposing `method()`, `path()`, `segments()`, `header(name)`, `headers(name)` (case-insensitive), `query(name)`, `queryParameters()`, `pathVariable(name)`, `pathVariables()`, `body()`, and `input()`. `withPathVariables` and `withBody` return modified copies.

## Generated registration

`WebProcessor` supports `@RestController`, `@Component`, and `@Middleware`. `WebModel` scans root types for:

- classes annotated `@RestController`;
- `@Middleware` classes assignable to `MiddlewareHandler`.

It emits one `WebRegistrarGenerated` implementing `WebRegistrar`:

1. each middleware is constructed from the bean pool and passed to `router.use(...)`;
2. each mapped controller method gets a generated nested `Handler` class that resolves the controller from `BeanPool.instance().get(...)`;
3. each handler is passed to `router.register(verb, joinedPath, handler)`.

The generated handler is named `<Controller><Method>Handler` and returns the controller call as `Response<?>`; a controller method must therefore return `Response`.

```java
// conceptually emitted
public final class WebRegistrarGenerated implements WebRegistrar {
  @Override
  public void register(final Router router) {
    router.use(new AuthMiddleware(pool.get(...)), false, 0);
    router.register("GET", "/api/users/{id}", new UsersOneHandler());
  }
}
```

See also: [binding.md](binding.md), [responses.md](responses.md), [middleware.md](middleware.md), [webserver.md](webserver.md), [../openapi.md](../openapi.md).
