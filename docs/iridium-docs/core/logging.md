# Logging

Iridium uses **Log4j 2** behind the standard **SLF4J 2.0** API (`log4j-slf4j2-impl`), with LMAX Disruptor included on the runtime classpath for async loggers. Application code uses `org.slf4j.Logger` or Lombok `@Slf4j` as usual.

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

## Configuring levels in `application.yaml`

`iridium-log` defines a `@ConfigurationProperties("iridium.log")` record (`LogConfig`) and a `@Component` (`LogConfigurer`) that applies your configured levels to Log4j 2 when the bean pool initializes.

```yaml
iridium:
  log:
    root: INFO
    level:
      cc.asylum.iridium: DEBUG
      com.example.app: TRACE
```

You can also set `root` inside `iridium.log.level` or use nested YAML packages:

```yaml
iridium:
  log:
    level:
      root: WARN
      cc.asylum.iridium: DEBUG
```

Because `LogConfig` is backed by `iridium-config`, profile files (`application-dev.yaml`), CLI arguments, environment variables, and system properties all work with standard precedence:

```bash
java -jar app.jar --iridium.profiles=dev --iridium.log.level.com.example.app=TRACE
```

Before `BeanPool` initializes, the default `log4j2.xml` also honors `-Diridium.log.level=...` and `IRIDIUM_LOG_LEVEL=...` (defaulting to `INFO`).

Accepted level names are `ALL`, `TRACE`, `DEBUG`, `INFO`, `WARN` (or `WARNING`), `ERROR`, `FATAL`, and `OFF` (or `NONE`), matched case-insensitively. Blank or unrecognized values are ignored.

## Customizing the format (`log4j2.xml`)

`iridium-log` ships a default `log4j2.xml` that prints ANSI-colored console output to `System.out`:

```text
yyyy-MM-dd HH:mm:ss.SSS LEVEL [thread] logger - message
```

To customize the layout, add file or rolling appenders, enable JSON output, or configure `<AsyncRoot>` / `<AsyncLogger>`, place your own `log4j2.xml` (or `log4j2.yaml` / `log4j2.properties`) in `src/main/resources/`. Application resources take precedence over the default configuration in `iridium-log`.

## Runtime adjustment

`cc.asylum.iridium.log.LogLevels` exposes static helpers (`setRoot`, `set`, `apply`, `parse`) for programmatically changing Log4j 2 levels at runtime.

## See also

- [Configuration](configuration.md)
- [Shutdown](shutdown.md)
- [Dependency injection](dependency-injection.md)
- [Getting started](../getting-started.md)
- [Architecture](../architecture.md)
