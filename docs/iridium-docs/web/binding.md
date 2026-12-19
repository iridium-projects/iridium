# Request Binding

Controller parameters are bound from a `Request` by generated code. A parameter annotation selects the source; without one the body is assumed. `BindingSource` and `@RequestBinding` define the mapping, and `RequestConversion` converts raw strings or bytes into the declared parameter type.

## Binding annotations

All binding annotations target `PARAMETER`, are retained at `CLASS`, and are meta-annotated with `@RequestBinding(BindingSource.X)`.

| Annotation | `BindingSource` | Members |
|---|---|---|
| `@PathVariable` | `PATH` | `value()` default `""` |
| `@RequestParam` | `QUERY` | `value()`, `required()` default `true`, `defaultValue()` default `""` |
| `@RequestHeader` | `HEADER` | `value()`, `required()`, `defaultValue()` |
| `@CookieValue` | `COOKIE` | `value()`, `required()`, `defaultValue()` |
| `@RequestBody` | `BODY` | `required()` default `true` |

`BindingSource` is an enum: `PATH`, `QUERY`, `HEADER`, `COOKIE`, `BODY`. `@RequestBinding` is a `RUNTIME`-retained annotation-type meta-annotation with `BindingSource value()`.

An empty `value()` uses the parameter name, which is why controllers are compiled with `-parameters`. A parameter whose type is `Request` receives the current request unchanged. A parameter with no binding annotation is treated as the body.

```java
@GET("/search")
public Response<?> search(
    @RequestParam(defaultValue = "10") final int limit,
    @RequestHeader("X-Request-Id") final String requestId,
    @CookieValue(required = false) final String session,
    @PathVariable final long id) {
  return Response.ok(limit);
}
```

## Reading values

Generated handlers read values through the `Parameters` helper:

- `@PathVariable` → `request.pathVariable(name)`; the `defaultValue` fallback is applied when absent.
- `@RequestParam` → `request.query(name)`.
- `@RequestHeader` → `request.header(name)`; lookups are case-insensitive.
- `@CookieValue` → every `Cookie` header is split on `;`, trimmed, and matched by name before `=`.
- `@RequestBody` → `request.body()` bytes; `Parameters.bodyBytes` returns `null` for an absent or empty body, and `Parameters.text` decodes UTF-8.

## Required, optional, and defaults

`required()` defaults to `true`. For a required parameter with a `null` raw value the generated handler returns `400 Bad Request` with a plain-text message:

| Source | Message |
|---|---|
| `PATH` | `Missing required path variable '<name>'` |
| `HEADER` | `Missing required header '<name>'` |
| `COOKIE` | `Missing required cookie '<name>'` |
| `QUERY` | `Missing required query parameter '<name>'` |
| `BODY` | `Missing required request body` |

Behavior:

- A non-empty `defaultValue()` is used as the raw fallback and is converted like any other value. Defaults do not apply to a body parameter.
- `required = false`, or a declared `Optional<T>` type, suppresses the missing-value check.
- For an optional value the raw string is wrapped with `Optional.ofNullable`; boxed numeric/boolean types are additionally mapped through `parseLong`, `parseInt`, `parseDouble`, `parseFloat`, `parseBoolean`, `parseShort`, or `parseByte`.

## Type conversion

`RequestConversion` emits the conversion expressions:

| Declared type | Conversion |
|---|---|
| body `byte[]` | passed through |
| body `String` | `Parameters.text` (UTF-8) |
| primitive `boolean/byte/short/int/long/float/double` | `parseBoolean` / `parseByte` / `parseShort` / `parseInt` / `parseLong` / `parseFloat` / `parseDouble` |
| primitive `char` | `charAt(0)` |
| boxed `Boolean/Byte/Short/Integer/Long/Float/Double` | `valueOf` |
| `Character` | `charAt(0)` |
| `String` (non-body) | raw string |
| anything else | JSON via `Serializers.json().deserialize(...)` |

`ParsedConversion` is the record `(Class<?> owner, String method)` describing a static parse method used when mapping an `Optional` inner value. A conversion failure returns `400 Bad Request` with `Invalid <name>`, or `Invalid request body` for the body.

## Validation integration

`@Valid` on a parameter (retention `RUNTIME`, target `PARAMETER`) triggers cascaded checking in the generated handler. For such a parameter the writer:

1. calls `Validation.escape(value)`;
2. calls `Validation.validate(value)`;
3. on failure returns `Response.badRequest().body(violations)`.

`@Valid` does not recurse into nested fields on its own. See [validation.md](../validation.md) for the constraint set and messages.

```java
@POST("/users")
public Response<?> create(@Valid @RequestBody final User user) {
  return Response.ok(user);
}
```

## Body reading

A parameter annotated `@RequestBody`, or annotated with any `@RequestBinding` whose source is `BODY`, marks the generated handler as `readsBody() == true`. The router then reads the input stream (closing it) when the request body is not already materialized; a missing input yields an empty byte array. In the Undertow server the stream is attached only for exact routes, so a variable route does not receive a body.

See also: [routing.md](routing.md), [responses.md](responses.md), [../validation.md](../validation.md), [../serialization.md](../serialization.md).
