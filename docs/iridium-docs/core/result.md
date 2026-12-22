# Result

`Result<T, E>` is a sealed interface with two implementations, `Ok<T, E>` and `Err<T, E>`. It carries either a success value or an error value. Framework APIs use it for failures that callers are expected to handle; startup and programming errors still throw.

## Creating results

```java
Result<User, ConfigError> user = Result.ok(new User("ada"));
Result<User, ConfigError> missing = Result.err(ConfigError.missing("user.name"));
Result<String, IOException> read = Result.of(() -> Files.readString(path));
```

`Ok` and `Err` are records. Neither accepts a null payload: the compact constructors throw `IllegalArgumentException` with `Ok value must not be null` or `Err value must not be null`.

`Result.of(ThrowingSupplier<T, X>)` runs the supplier and converts a thrown `Throwable` to `Err`. The cast to `X` is unchecked, so the declared error type is a promise rather than a runtime check.

## Reading and transforming

| Method | On `Ok` | On `Err` |
| --- | --- | --- |
| `isOk()` / `isErr()` | `true` / `false` | `false` / `true` |
| `unwrap()` | The value. | Throws `NoSuchElementException`: `Called unwrap() on Err: <error>` |
| `unwrapErr()` | Throws `NoSuchElementException`: `Called unwrapErr() on Ok: <value>` | The error. |
| `unwrapOr(fallback)` | The value. | `fallback`. |
| `unwrapOrElse(fn)` | The value. | `fn.apply(error)`. |
| `map(fn)` | `Ok(fn.apply(value))`. | The same error. |
| `mapErr(fn)` | The same value. | `Err(fn.apply(error))`. |
| `flatMap(fn)` | The `Result` returned by `fn.apply(value)`. | The same error. |
| `ifOk(action)` | Runs `action`, returns this. | Returns this unchanged. |
| `ifErr(action)` | Returns this unchanged. | Runs `action`, returns this. |
| `ok()` | `Optional.of(value)`. | `Optional.empty()`. |
| `err()` | `Optional.empty()`. | `Optional.of(error)`. |

`map`, `mapErr`, and `flatMap` leave the other branch untouched. `ifOk` and `ifErr` are terminal side-effect hooks that return the same result, so they can be chained.

```java
Result<Integer, ConfigError> port = Config.integer("server.port");

String label = port
    .map(value -> "port " + value)
    .unwrapOr("port 8080");

port.ifErr(error -> log.warn("Using default port: {}", error));
```

## Unit

`Unit` is a record with no components. `Unit.INSTANCE` is the shared instance. Use `Result<Unit, E>` when success carries no value.

## Where Result appears

| API | Result type |
| --- | --- |
| `Config.string`, `integer`, `longValue`, `doubleValue`, `floatValue`, `shortValue`, `byteValue`, `bool`, `enumeration` | `Result<T, ConfigError>` |
| `Config.list`, `indexed`, `map` | `Result<... , ConfigError>` |
| `EventBus.publish(Object)` | `Result<Unit, Exception>` |
| `EventBus.publish(EventDefinition<E>, E)` | `Result<Unit, QueueOverflowException>` |

`Config` uses `ConfigError.missing(key)` for an absent required key and `ConfigError.invalid(key, value)` for a value that does not parse. Its `find`, `has`, and `present` methods return a raw string, boolean, or boolean instead.

Not every framework operation uses `Result`. `BeanPool.initialize()` returns `void`; a registrar failure escapes as a runtime exception. `WebServer.start`, `registerRoutes`, and `stop` also return `void`. Generated `@Value` and `@ConfigurationProperties` bindings read through `Config` and call `unwrap()` at startup, so a missing required configuration value fails startup with a `NoSuchElementException`; it does not reach your code as a `Result`.

## Exceptions and the startup boundary

Use `Result` when failure is an expected outcome that the caller can choose to handle: missing configuration, an unknown event type, a full event queue. Use exceptions for programming errors and unrecoverable startup failures.

`new Iridium(args).run()` is the boundary. It prepares configuration, calls `BeanPool.initialize()`, and starts discovered `ApplicationLifecycle` participants (such as `WebServerLifecycle`, which reads `iridium.server.host` and `iridium.server.port` via `ConfigLookup`) directly, letting their exceptions propagate after rolling back already-started participants.

Inside the event bus, a handler exception is caught on the worker thread; it does not turn the original `publish` result into an error. See [Events](events.md).

## See also

- [Dependency injection](dependency-injection.md)
- [Configuration](configuration.md)
- [Events](events.md)
- [Getting started](../getting-started.md)
- [Architecture](../architecture.md)
