# Logging

Iridium ships an SLF4J 2.0 binding. Application code uses the standard SLF4J API, usually through `org.slf4j.Logger` or Lombok `@Slf4j`; it does not construct the Iridium logger types directly.

## SLF4J binding

`cc.asylum.iridium.log.LogProvider` implements `SLF4JServiceProvider` and reports the requested API version `2.0`. It registers `LoggerFactory` as the `ILoggerFactory`, a `BasicMarkerFactory`, and a `BasicMDCAdapter`. The service file is:

```text
META-INF/services/org.slf4j.spi.SLF4JServiceProvider
```

`LoggerFactory` creates one `cc.asylum.iridium.log.Logger` per name. `Logger` extends SLF4J's `AbstractLogger` and applies an integer threshold before formatting. `LoggerFormat` writes the final line to standard output. None of these types is normally used by application code.

```java
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class Greeter {
  private static final Logger log = LoggerFactory.getLogger(Greeter.class);

  public void greet() {
    log.info("Hello {}", "world");
  }
}
```

With Lombok:

```java
@Slf4j
@Component
public final class Greeter {
  public void greet() {
    log.info("Hello {}", "world");
  }
}
```

## Levels

Levels are read from JVM system properties and the environment, not from `application.yml` and not through `Config`:

| Setting | Source |
| --- | --- |
| Root level | System property `iridium.log.level`, else environment `IRIDIUM_LOG_LEVEL`, else `INFO` |
| Per-logger level | System property `iridium.log.level.<logger name>` |

The longest matching logger-name prefix wins. For example, `cc.asylum.iridium` overrides the root for all Iridium loggers, while `cc.asylum.iridium.web` overrides only that package.

```bash
java -Diridium.log.level=INFO \
     -Diridium.log.level.cc.asylum.iridium=DEBUG \
     -jar app.jar
```

```bash
IRIDIUM_LOG_LEVEL=DEBUG java -jar app.jar
```

Accepted names are `ALL`, `TRACE`, `DEBUG`, `INFO`, `WARN` (or `WARNING`), `ERROR`, and `OFF` (or `NONE`). An unrecognized value uses the fallback `INFO`. `ALL` maps to the minimum threshold and `OFF`/`NONE` to the maximum.

Thresholds are resolved when `LoggerFactory` is constructed, which happens when SLF4J initializes. A later property change does not affect existing loggers. Markers are ignored by the enabled checks: `isDebugEnabled(marker)` is the same as `isDebugEnabled()`.

## Formatting

`LoggerFormat.write` serializes writes through one lock and prints to `System.out`. There is no file appender, JSON layout, or configurable pattern. The fixed line is:

```text
yyyy-MM-dd HH:mm LEVEL [thread] logger - message
```

For example:

```text
2026-10-13 18:04 INFO [main] cc.asylum.iridium.web.Iridium - Iridium application listening on 0.0.0.0:8080
```

The timestamp is local time with minute precision and no seconds. The level token is wrapped in ANSI color codes: red for `ERROR`, yellow for `WARN`, green for `INFO`, cyan for `DEBUG`, and white for `TRACE`. The rest of the line is not colored. `ERROR` goes to the same stream as `INFO`.

SLF4J `{}` placeholders are expanded before `LoggerFormat` sees the message. A throwable passed to the logging call is printed after the line as a stack trace. The `BasicMDCAdapter` is installed, but MDC values are not part of the fixed format.

There is no configuration key for the format. Changing the layout requires replacing the SLF4J provider.

## See also

- [Configuration](configuration.md)
- [Shutdown](shutdown.md)
- [Dependency injection](dependency-injection.md)
- [Getting started](../getting-started.md)
- [Architecture](../architecture.md)
