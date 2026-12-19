# Responses

A handler returns a `Response<T>`: an immutable status, header map, `ResponseType`, and body. The server serializes the body through `ResponseWriter`, which selects the encoding from the body and the response type rather than from the controller method signature.

## Response

`Response<T>` exposes `status()`, `headers()`, `responseType()`, `body()`, and `withResponseType(ResponseType)`.

Static factories:

| Call | Status | Notes |
|---|---|---|
| `Response.ok()` | `200` | returns a builder; body set later |
| `Response.ok(value)` | `200` | body `value`, type inferred with `ResponseType.of` |
| `Response.ok(value, responseType)` | `200` | explicit response type |
| `Response.status(int)` | given | returns a builder |
| `Response.badRequest()` | `400` | builder; body unset until `body` |
| `Response.notFound()` | `404` | builder |
| `Response.noContent()` | `204` | builder |
| `Response.created(location)` | `201` | builder with `Location: location` header |

`Response.BodyBuilder` provides:

```java
BodyBuilder header(String name, String value);
BodyBuilder responseType(ResponseType responseType);
<T> Response<T> body(T body);
<T> Response<T> build();
```

```java
return Response.ok(user);
return Response.status(201).header("Location", "/users/1").body(user);
return Response.noContent().build();
return Response.badRequest().body("missing name");
```

`header(name, value)` rejects `null` with `IllegalArgumentException("Header name and value must not be null")`. A later header with the same name replaces the earlier one, and the finished header map is unmodifiable.

## ResponseType

`ResponseType` maps each encoding to its `Content-Type` header:

| Constant | Header |
|---|---|
| `BYTES` | `application/octet-stream` |
| `TEXT` | `text/plain; charset=utf-8` |
| `XML` | `application/xml` |
| `JSON` | `application/json` |

`ResponseType.of(body)` selects: `null` or `byte[]` → `BYTES`; any `CharSequence` → `TEXT`; everything else → `JSON`.

## ResponseWriter

`ResponseWriter` (`@Internal`) serializes a `Response<?>`:

- `writeBody(Response<?>)` returns `Result<byte[], Exception>`.
- `writeBody(Response<?>, OutputStream)` throws on failure.
- `contentType(Response<?>)` resolves the `Content-Type`.

Body encoding by `ResponseType`:

| Body | Encoding |
|---|---|
| `null` | empty byte array |
| `byte[]` | the bytes |
| `CharSequence` | UTF-8 |
| object, `TEXT`/`JSON`/`XML` | UTF-8 text, or `Serializers.json()` / `Serializers.xml().serializeBytes(...)` |

For `BYTES`, a `CharSequence` is accepted and encoded as UTF-8; any other type is an error. For `TEXT`, either a `CharSequence` or `byte[]` is accepted.

Content type resolution order:

1. an explicit `Content-Type` header in any letter case, returned as written;
2. `null` when the body is `null` (the server then sends no content type);
3. otherwise the `header()` string of the response type.

JSON and XML serialization delegate to `Serializers`, which discovers a `JsonMapper` / `XMLMapper` component with `ServiceLoader`. `iridium-web` ships neither library; a missing mapper makes serialization fail (`No JsonMapper implementation on classpath; add the matching iridium format component`), which the Undertow server turns into `500 Internal Server Error`.

## Errors

- An unmatched route is `Response.notFound().build()`: `404`, `null` body.
- A handler exception propagates out of `Router.dispatch`; it is not converted into a response by the writer. The Undertow server maps it to `500 Internal Server Error`.
- `@Produces(ResponseType.XML)` rewrites an object response that is currently `JSON` to `XML`; other response types are left untouched.

## ErrorDecoder

`ErrorDecoder` is the client-side counterpart for failed responses:

```java
Exception decode(int status, String reason, byte[] body);
```

`ErrorDecoder.DEFAULT` returns an `IllegalStateException` whose message is `status reason` plus `": " + body` when the body is non-empty. Generated clients call `WebServer.exchange`, so the concrete error type and message come from the installed server implementation; the Undertow client throws `IllegalStateException` for statuses `>= 400`.

See also: [routing.md](routing.md), [binding.md](binding.md), [http-clients.md](http-clients.md), [../serialization.md](../serialization.md), [webserver.md](webserver.md).
