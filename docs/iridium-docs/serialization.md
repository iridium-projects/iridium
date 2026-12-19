# Serialization

Iridium serialization is split into a small core SPI and pluggable format components. The core module `iridium-serialization` defines the mapper contract, the `@Serializable` annotation and the typed target model. JSON and XML are supplied by separate components (`iridium-json-avaje` and `iridium-xml-jackson`) that are discovered at runtime with `ServiceLoader`.

## Formats and annotations

`@Serializable` marks a type for generation of typed serialization targets. It has `CLASS` retention, targets types, and takes an array of `Serializable.Format` values that defaults to `JSON`.

```java
@Serializable({ Serializable.Format.JSON, Serializable.Format.XML })
public record Customer(String id, String name) {
}
```

The annotation processor generates one target per selected format, named after the type:

| Format | Generated type |
|---|---|
| `JSON` | `<Type>JsonSerializationTarget` |
| `XML` | `<Type>XmlSerializationTarget` |

Each generated class implements `SerializationTarget<T>`, exposes a public static `TYPE` field of type `SerializationType<T>`, and carries the value, its class and its format. `@Serializable` types must be `public`; otherwise the processor reports an error and generates nothing.

Supporting types:

- `SerializationTarget<T>` — a value paired with its `Class<T>` and `Serializable.Format`.
- `SerializationType<T>` — a type token with `type()`, `format()` and `wrap(value)`. Create one with `SerializationType.of(type, format, wrapper)`.
- `ValueTarget<T>` — the immutable default target implementation (`type`, `value`, `format`).
- `SerializationTargetModel` — the model handed to format contributors during code generation.

## Object mappers

`ObjectMapper` is the runtime contract for one format:

```java
public interface ObjectMapper {
  Serializable.Format format();

  <T> Result<String, Exception> serialize(SerializationTarget<T> target);
  <T> Result<byte[], Exception> serializeBytes(SerializationTarget<T> target);

  <T> Result<SerializationTarget<T>, Exception> deserialize(String content, SerializationType<T> type);
  <T> Result<SerializationTarget<T>, Exception> deserializeBytes(byte[] content, SerializationType<T> type);

  Result<String, Exception> serialize(Object value);
  Result<byte[], Exception> serializeBytes(Object value);
  <T> Result<T, Exception> deserialize(String content, Class<T> type);
  <T> Result<T, Exception> deserializeBytes(byte[] content, Class<T> type);
  <T> Result<T, Exception> deserialize(byte[] content, Class<T> type);
}
```

The last five are convenience defaults that wrap the value in a `ValueTarget` or build a `SerializationType`. `JsonMapper` and `XMLMapper` are `@Component` sub-interfaces that fix `format()` to `JSON` and `XML` respectively.

`Serializers` is the entry point for the configured mappers. It caches one implementation per format, loaded through `ServiceLoader`:

```java
Serializers.json(); // JsonMapper, or IllegalStateException when absent
Serializers.xml();  // XMLMapper, or IllegalStateException when absent
```

The failure message tells you to add the matching format component.

## JSON and XML components

| Component | Provides | Service file | Implementation |
|---|---|---|---|
| `iridium-json-avaje` | JSON | `META-INF/services/cc.asylum.iridium.serialization.json.JsonMapper` | `AvajeJsonMapper` (Avaje Jsonb) |
| `iridium-xml-jackson` | XML | `META-INF/services/cc.asylum.iridium.serialization.xml.XMLMapper` | `JacksonXmlMapper` (Jackson XML) |

`AvajeJsonMapper` delegates to `Jsonb.instance()` or an explicit `Jsonb`. It rejects any target whose format is not `JSON`. Compile-time support comes from `AvajeSerializationContributor`, which adds an Avaje `@Json.Import` annotation to a generated helper class unless the type already declares `@Json`.

`JacksonXmlMapper` delegates to a Jackson `XmlMapper` and rejects non-`XML` targets. `JacksonXmlSerializationContributor` declares support for `XML` and performs no additional code generation.

The Gradle app plugin wires the defaults by slot: `json` → `iridium-json-avaje`, `xml` → `iridium-xml-jackson`. You can replace either slot with another component, or depend on a component directly.

## Choosing a format over HTTP

Controller methods select a response format with `@Produces`:

```java
@GET("/customers")
@Produces(ResponseType.XML)
public Response<Customer> customers() {
  return Response.ok(new Customer("42", "Ada"));
}
```

Only `ResponseType.JSON` (the default) and `ResponseType.XML` are accepted by `@Produces`; other values are compile-time errors. For an XML-producing method the generated handler converts the returned response to `ResponseType.XML`.

`ResponseWriter` serializes the body by `ResponseType`:

| Response type | Content type | Mapper |
|---|---|---|
| `JSON` | `application/json` | `Serializers.json()` |
| `XML` | `application/xml` | `Serializers.xml()` |
| `TEXT` | `text/plain; charset=utf-8` | none |
| `BYTES` | `application/octet-stream` | none |

A response with an explicit `Content-Type` header keeps that header. When no type is set, `ResponseType.of(body)` infers `BYTES` for `byte[]`, `TEXT` for `CharSequence`, and `JSON` for everything else. Request bodies bound as objects are decoded with the JSON mapper; generated HTTP clients also encode and decode JSON through `Serializers.json()`.

## Codec contributor SPI

Format-specific code generation is supplied by `SerializationContributor` implementations:

```java
public interface SerializationContributor {
  Set<Serializable.Format> formats();
  void contribute(Processing processing, SerializationTargetModel target);
  default void finish(Processing processing) {}
}
```

`SerializationProcessor` is a `@Service` annotation processor. For every type annotated with `@Serializable` it:

1. writes the base target with `SerializationWriter` (rejecting non-public types);
2. finds the contributors whose `formats()` contain the selected format;
3. calls `contribute(...)` for each, then `finish(...)` once at the end of processing.

If no contributor handles a selected format, compilation fails with:

```text
no serialization contributor for format XML; add the matching iridium format component
```

The contributor SPI and the `ObjectMapper` discovery are independent: the first runs at compile time, the second at runtime. A new format component normally ships both an `ObjectMapper` (plus service file) and a `SerializationContributor`.

## Plugging serialization in

1. Depend on `iridium-serialization` (transitively through `iridium-web` or `iridium-ws`).
2. Add the format component jars, or let the app plugin's `json`/`xml` slots provide them.
3. Annotate the types you want typed targets for with `@Serializable`.
4. Let the annotation processor run; `Serializers` resolves the mappers on first use at runtime.

To add a custom format, implement `ObjectMapper` (or a `JsonMapper`/`XMLMapper` sub-interface), register it under the matching `META-INF/services` file, and supply a `SerializationContributor` so `@Serializable` can generate targets for it.

## See also

- [Web responses](web/responses.md)
- [Web HTTP clients](web/http-clients.md)
- [WebSockets](websockets.md)
- [Gradle plugin](gradle-plugin.md)
- [Reference: modules](reference/modules.md)
