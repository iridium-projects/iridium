# Configuration

Configuration is a process-wide map of strings. Values come from program arguments, environment variables, system properties, and classpath files. Beans receive already-converted values through `@Value` or `@ConfigurationProperties`, and the conversion code is generated at compile time.

## The `Config` API

`cc.asylum.iridium.config.Config` is the runtime access point. It is backed by `Sources`, which loads and layers the four sources. Arguments, system properties, and files are stored in a `SourceLayer`: a map of exact keys plus a map of canonical, relaxed keys. Environment variables are a separate map consulted between arguments and system properties. `ConfigFiles` fills the file layer; `Sources` checks the four sources in order.

| Method | Returns |
| --- | --- |
| `has(key)` | `true` when any source defines the key. |
| `find(key)` | The raw string, or `null` when absent or when loading failed. |
| `present(prefix)` | `true` when any key exists under the prefix. |
| `string`, `integer`, `longValue`, `doubleValue`, `floatValue`, `shortValue`, `byteValue`, `bool` | `Result<T, ConfigError>`; a required reader fails with `ConfigError.missing(key)`, a parse failure with `ConfigError.invalid(key, value)`. |
| The same readers with a fallback | `Result<T, ConfigError>`; the fallback is used when the key is absent. |
| `enumeration(key, type[, fallback])` | `Result<E, ConfigError>`; names are matched case-insensitively and trimmed. |
| `list(key, converter)` | `Result<List<T>, ConfigError>` from `key[0]`, `key[1]`, ... or a comma-separated value. |
| `indexed(prefix, factory)` | `Result<List<T>, ConfigError>` from consecutive indexed entries, stopping at the first missing index. |
| `map(prefix, converter)` | `Result<Map<String, T>, ConfigError>` from the direct children of the prefix. |

`Config.prepare(args)` stores the command-line arguments. Files are not read until the first read (`has`, `find`, `present`, or a typed reader); after that the resolved sources are cached. A later `prepare` call is a no-op once loading has happened, and there is no reload.

`IridiumConfigInitializer` is the `ConfigInitializer` service. `new Iridium(args).run()` loads discovered `ConfigInitializer` providers and calls `prepare(args)`; you do not call it yourself.

## Sources and layering

`Sources.get(key)` returns the first hit from these layers:

1. Program arguments.
2. Environment variables.
3. System properties.
4. Classpath files.

Files are the fallback layer, but profile files are merged into that same layer after the base files, so a profile key replaces a base key. A profile still loses to an argument, environment variable, or system property.

Arguments use `--key=value`. `--key value` also works when the next token does not start with `--`. A bare `--switch` becomes the string `true`.

Environment lookup is relaxed. For `server.port`, the candidate is `SERVER_PORT`. For `appName`, the candidates are `APP_NAME` and then `APPNAME`.

## Files

`ConfigFiles` reads these names from the classpath, in order:

1. `application.properties`
2. `application.yaml`
3. `application.yml`

For each selected profile it then reads the same three names with `-<profile>` inserted:

1. `application-<profile>.properties`
2. `application-<profile>.yaml`
3. `application-<profile>.yml`

Base files are loaded first, then each profile in list order. A missing file is skipped. An empty YAML document is skipped. A YAML root that is not a mapping fails with `<name> must be a mapping`; a read error fails with `Failed to read <name>`. Once a file fails, the failure is cached and later reads also fail: `has` is false, `find` is null, and typed readers return the error.

YAML is flattened to string keys. Nested maps use dots and lists use indexes:

```yaml
server:
  host: 0.0.0.0
  port: 8080

app:
  name: demo
  features:
    - alpha
    - beta
```

That becomes `server.host=0.0.0.0`, `server.port=8080`, `app.name=demo`, `app.features[0]=alpha`, and `app.features[1]=beta`. A null node is dropped.

## Keys and normalization

Within arguments, system properties, and files, matching is case-insensitive and `-` and `_` are ignored; dots and brackets stay structural. An exact key wins over the relaxed form. For example, `Server.Host` matches `server.host`.

Environment names are derived from the key by replacing `.`, `-`, and `_` with `_`, inserting `_` before an uppercase letter, and uppercasing the result. If a second compact form differs, it is tried as well. For example, `server.port` becomes `SERVER_PORT`; `appName` tries `APP_NAME` then `APPNAME`.

## Profiles

The profile list is the first non-blank value of:

1. Argument `iridium.profiles`
2. System property `iridium.profiles`
3. Environment variable `IRIDIUM_PROFILES`

Names are split on commas and trimmed. Each name must match `[A-Za-z0-9_-]+`; an invalid name makes loading fail with `Invalid configuration profile '<name>'`. A key named `iridium.profiles` inside `application.yml` is an ordinary value and does not select profiles.

```bash
java -jar app.jar --iridium.profiles=dev --server.port=9000
```

With profile `dev`, the loader reads the base files and then `application-dev.properties`, `application-dev.yaml`, and `application-dev.yml`. Later profiles replace earlier profile values inside the file layer.

## Binding with annotations

`@Value` (`cc.asylum.iridium.config.Value`) is placed on a constructor parameter. Its string must be a placeholder after trimming:

```java
@Component
public final class Server {
  public Server(
      @Value("${server.host:localhost}") final String host,
      @Value("${server.port:8080}") final int port) {
    // host and port are resolved when the bean is constructed
  }
}
```

`${key}` is required; `${key:default}` supplies a fallback. The placeholder default beats `@Default`. A value that is not a placeholder fails compilation with `@Value must be a placeholder like ${key} or ${key:default}`. `@Value` cannot inject a `@ConfigurationProperties` type; inject that type as its own constructor parameter.

`@ConfigurationProperties` (`cc.asylum.iridium.config.ConfigurationProperties`) marks a concrete, non-generic class or record as a bean bound from a prefix:

```java
@ConfigurationProperties("server")
public record ServerSettings(
    String host,
    @Default("8080") int port,
    @Default("false") boolean secure) {
}
```

```java
@Component
public final class Server {
  private final ServerSettings settings;

  public Server(final ServerSettings settings) {
    this.settings = settings;
  }
}
```

A `@ConfigurationProperties` type must have one public constructor, and the prefix may contain letters, digits, `.`, `-`, and `_` (no leading dot, trailing dot, or `..`). It cannot be combined with `@Component`: the processor reports `@ConfigurationProperties cannot be combined with @Component`.

`@Default` (`cc.asylum.iridium.config.Default`) declares a compile-time fallback on a constructor parameter or record component. An invalid default fails compilation with `invalid default '<value>'`; an enum default must be the exact constant name. `@Default` is not supported on collections, maps, or nested objects. `@Nullable` (`cc.asylum.iridium.validation.annotation.Nullable`) makes an absent scalar `null`, an `Optional<T>` empty, and an absent nested object `null`; it is not valid on a primitive.

## Binding walk

The processor walks the configuration type in declaration order. A root type gets its prefix from `@ConfigurationProperties`, and each constructor parameter or record component becomes `<prefix>.<member>` unless `@Value` replaces it with an explicit key. Nested objects recurse; a non-null nested object is only constructed when `Config.present(<prefix>)` is true. Collection items use `[i]` keys; map children are read directly under the prefix.

Supported value types are `String`, the primitive and boxed numeric types, `boolean`/`Boolean`, enums, `Optional<T>` of a supported type, `List<T>`, `Set<T>`, `Map<String, scalar>`, and a nested concrete class or record. `char` and arrays are not supported. Map keys must be `String`, map values must be scalar, and collection item types must be concrete.

The generated binding uses the `Config` typed readers and unwraps required values during bean construction. A missing required key therefore fails startup with a `NoSuchElementException`; an invalid value also fails at that point. Nullable and `Optional` values are the exceptions.

## See also

- [Result](result.md)
- [Dependency injection](dependency-injection.md)
- [Events](events.md)
- [Logging](logging.md)
- [Modules](../reference/modules.md)
