# HTTP Clients

Annotate an interface with `@HttpClient` and the annotation processor generates an implementation class. Generated methods call `HttpClients` runtime helpers, which route every exchange through the loaded `WebServer`.

## Declaring a client

`@HttpClient` targets `TYPE`, is retained at `CLASS`, and is meta-annotated `@Register(suffix = "Client")`. Both members are required:

```java
@HttpClient(value = "github", url = "https://api.github.com")
public interface Github {
  @RequestMapping("/users/{login}")
  User user(@PathVariable final String login);

  @RequestMapping(value = "/repos", method = RequestMethod.POST)
  void create(@RequestBody final Repo repo);
}
```

- `value()` — the client bean name.
- `url()` — the base URL prepended to every path; it must not be empty (`@HttpClient url must not be empty`).

The processor writes `<SimpleName>Client` in the interface's package, implementing the interface. Because `@HttpClient` is a `@Register(suffix = "Client")` annotation, the generated class is registered as a bean, with the same `@Register` wiring used for every other component.

## Method mapping

`@RequestMapping` targets `METHOD`, is retained at `CLASS`, and declares:

| Member | Default | Meaning |
|---|---|---|
| `value()` | required | request path, may contain `{name}` placeholders |
| `contentType()` | `""` | content type of the request body; blank means infer |
| `method()` | `RequestMethod.GET` | HTTP method |

`RequestMethod` enumerates `DELETE`, `GET`, `HEAD`, `OPTIONS`, `PATCH`, `POST`, `PUSH`, `PUT`.

Only interfaces are processed. Default and static methods are skipped. Every remaining method must carry `@RequestMapping`, otherwise generation reports `@HttpClient methods require @RequestMapping` and skips that method. If no method can be emitted, no class is written. An empty path is `@RequestMapping value must not be empty`, and more than one body parameter is `only one request body parameter is allowed`.

## Parameters

Client parameters reuse the request-binding annotations. The generated method treats each parameter by its `BindingSource`:

| Source | Effect |
|---|---|
| `PATH` | substitutes the matching `{name}` placeholder |
| `BODY` | the request body, at most one |
| `QUERY`, `HEADER`, `COOKIE`, or unannotated | appended as an encoded query parameter |

A header or cookie parameter is sent as a **query parameter** on a client, which differs from controller binding. Path variables are substituted as-is; query values are URL-encoded with `HttpClients.query` (UTF-8, spaces become `+`). An unbound `{token}` becomes an empty string; a `{` with no closing `}` is left as literal text.

```java
// conceptually generated path construction
final String path = "/users/" + login + "?page=" + HttpClients.query(page);
```

## Request and response bodies

Generated methods use these `HttpClients` helpers:

| Helper | Behavior |
|---|---|
| `bytes(Object)` | `null` → `null`; `byte[]` passes through; anything else is JSON-serialized |
| `contentTypeOf(String declared, Object body)` | blank declared type falls back by body kind |
| `exchange(baseUrl, method, path, contentType, body)` | delegates to `WebServer.load().exchange(...)` |
| `json(byte[], Class<T>)` | `null`/empty → `null`; otherwise JSON-deserialized |
| `text(byte[])` | UTF-8 decode |
| `query(Object)` | URL-encode; `null` → `""` |

Content-type fallback for a body under `contentTypeOf`:

| Body | Type |
|---|---|
| `null` | `null` |
| `byte[]` | `application/octet-stream` |
| `String` | `text/plain; charset=utf-8` |
| anything else | `application/json` |

A non-blank declared `contentType()` always wins.

Return decoding:

| Method return | Decode |
|---|---|
| `void` | nothing |
| `byte[]` | raw response body |
| `String` | `HttpClients.text` |
| primitive or other type | `HttpClients.json` |

JSON is handled through `Serializers.json()`, so a JSON mapper component must be on the classpath.

## Interceptors

`RequestInterceptor` is a `@FunctionalInterface` hook that can inspect and mutate an outgoing request:

```java
@FunctionalInterface
public interface RequestInterceptor {
  void apply(RequestTemplate template);

  interface RequestTemplate {
    String method();
    String url();
    RequestTemplate url(String url);
    String path();
    RequestTemplate path(String path);
    Map<String, String> headers();
    RequestTemplate header(String name, String value);
    byte[] body();
    RequestTemplate body(byte[] body);
  }
}
```

The interface and mutable `RequestTemplate` view are part of the public surface. The current generator binds methods directly to `HttpClients.exchange` and does not invoke interceptors, so treat them as an extension point rather than a wired pipeline.

## Error decoding and the transport

`ErrorDecoder` converts a failed response into an exception:

```java
Exception decode(int status, String reason, byte[] body);
```

`ErrorDecoder.DEFAULT` returns an `IllegalStateException` formatted as `status reason` plus `": " + body` when the body is non-empty.

Generated clients call `WebServer.exchange`, so the transport and its failure behavior come from the installed server. The default Undertow implementation:

- maps `DELETE`, `GET`, `HEAD`, `OPTIONS`, `PATCH`, `POST`, `PUT`; unknown verbs such as `TRACE` and `PUSH` are sent as `GET`;
- treats a blank path as `/`;
- enforces a 60-second connect/read/write/request timeout and a 1,048,576-byte response cap;
- does not pool connections;
- throws `IllegalStateException` with status, reason, and body for responses with status `>= 400`.

See also: [webserver.md](webserver.md), [responses.md](responses.md), [../serialization.md](../serialization.md), [../codegen.md](../codegen.md), [../gradle-plugin.md](../gradle-plugin.md).
