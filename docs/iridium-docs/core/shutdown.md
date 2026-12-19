# Shutdown

Shutdown is a list of `ShutdownHook` beans. The JVM hook registered by `Iridium.run` calls `WebServer.stop()`, which collects every hook from the bean pool, sorts them, and runs them. The runtime order is ascending: the smallest priority number runs first.

## How shutdown is triggered

`cc.asylum.iridium.web.Iridium.run` registers a JVM shutdown hook after the server starts and routes are registered:

```java
Runtime.getRuntime().addShutdownHook(new Thread(server::stop, "iridium-shutdown"));
```

The thread is named `iridium-shutdown`. `WebServer.stop()` is a default method:

```java
default void stop() {
  BeanPool.instance().all(ShutdownHook.class).stream()
      .sorted(Comparator.comparingInt(ShutdownHook::priority))
      .forEach(ShutdownHook::run);
}
```

Because the sort is `comparingInt`, a hook with priority `-1` runs before one with priority `0`, and `0` runs before `1000`. Hooks with the same priority keep their pool insertion order. If a hook throws, later hooks are not run and the exception escapes on the shutdown thread.

A concrete server can add its own work around this. `UndertowWebServer.stop()` calls `WebServer.super.stop()` to run the hooks, then stops the Undertow listener.

## `ShutdownHook`

`ShutdownHook` (`cc.asylum.iridium.core.hook.ShutdownHook`) is a public functional interface, not an `@Internal` type:

```java
public interface ShutdownHook {
  void run();

  default int priority() {
    return 0;
  }
}
```

Implement it and register the instance as a bean:

```java
@Component
public final class Metrics implements ShutdownHook {
  @Override
  public void run() {
    flush();
  }

  @Override
  public int priority() {
    return 100;
  }
}
```

`WebServer.stop()` discovers this bean through `BeanPool.instance().all(ShutdownHook.class)`, so an explicit `ShutdownHook` bean participates in the same ordering as generated hooks.

## `@OnShutdown`

`@OnShutdown` (`cc.asylum.iridium.core.hook.OnShutdown`) marks a method to be wrapped in a generated hook. It has method target, `CLASS` retention, and `priority()` defaulting to `0`.

```java
@Component
public final class Database {
  @OnShutdown(priority = -100)
  public void close() {
    // runs before hooks at the default priority
  }
}
```

`ShutdownContributor` processes the method after ordinary components. It:

1. Requires the enclosing type to carry `@Register`; otherwise the compile error is `@OnShutdown methods must be declared on a @Register type`.
2. Requires the enclosing bean name to be claimed; otherwise `no bean registered for '<name>'`.
3. Registers an additional bean under `<owner qualified name>.<method>`, for example `app.Database.close`.
4. Nests a private static class `<SimpleName><CapitalizedMethod>Hook`, for example `DatabaseCloseHook`, implementing `ShutdownHook`.
5. Generates `run()` as `BeanPool.instance().get(Database.class).close()` and `priority()` as the annotation value.

The generated hook does not replace the owner bean; it is an extra bean in the pool. The annotated method is called from the generated nested class, so it must be accessible to that generated code (normally `public`).

## Runtime hooks

- `EventBus.stop()` is an `@OnShutdown` method with the default priority `0`. It stops the event workers, joins them, and drains the lanes on the shutdown thread. See [Events](events.md).
- A module can register a `ShutdownHook` bean directly. The data module, for example, exposes a hook at priority `1000` to close its data source after lower-priority hooks have run.

## Ordering example

| Priority | Hook | Runs |
| --- | --- | --- |
| `-100` | `Database.close` (`@OnShutdown`) | First |
| `0` | `EventBus.stop`, other default hooks | Next |
| `100` | Explicit `Metrics` bean | Next |
| `1000` | Data source shutdown hook | Last |

## See also

- [Dependency injection](dependency-injection.md)
- [Events](events.md)
- [Web server](../web/webserver.md)
- [Logging](logging.md)
- [Architecture](../architecture.md)
