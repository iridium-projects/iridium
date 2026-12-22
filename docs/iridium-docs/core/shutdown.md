# Shutdown & Application Lifecycle

Application startup, shutdown, and hot reload are coordinated by `ApplicationLifecycle` (`cc.asylum.iridium.core.lifecycle.ApplicationLifecycle`). The JVM shutdown hook registered by `new cc.asylum.iridium.Iridium(args).run()` (or an explicit `stop()` / `close()` call) stops all started participants in reverse priority order.

## `ApplicationLifecycle`

```java
package cc.asylum.iridium.core.lifecycle;

public interface ApplicationLifecycle {
  default int priority() {
    return 0;
  }

  default void start() {}

  default void stop() {}

  default void reload() {}

  default boolean keepAlive() {
    return false;
  }
}
```

Implementations may be registered as beans in `BeanPool` or as `ServiceLoader` providers (`@ServiceProvider` / `META-INF/services/cc.asylum.iridium.core.lifecycle.ApplicationLifecycle`). When both exist for the same concrete class, the `BeanPool` instance takes precedence.

Participants are started and reloaded in ascending `priority()` order (smallest number first) and stopped in reverse order (largest number first). If a participant fails during `start()`, already-started participants are rolled back in reverse order and any rollback failures are attached as suppressed exceptions.

## How shutdown is triggered

`cc.asylum.iridium.Iridium.start()` (called by `run()`) registers a JVM shutdown hook named `iridium-shutdown` whenever at least one lifecycle participant starts:

```java
Runtime.getRuntime().addShutdownHook(hook); // named "iridium-shutdown"
```

When the hook runs, it clears the active lifecycle list, calls `stop()` on each started participant in reverse priority order (logging any errors without skipping remaining participants), and releases the keep-alive latch.

## Built-in participants

| Priority | Participant | Module | Startup | Reload | Shutdown |
| --- | --- | --- | --- | --- | --- |
| `-100` | `ValidationLifecycle` | `iridium-validation` | — | `Validation.reset()` and `Validation.initialize()` | — |
| `0` | `WebServerLifecycle` | `iridium-web` | Reads `iridium.server.host` / `iridium.server.port` via `ConfigLookup`, starts discovered `WebServer`, registers routes, requests `keepAlive()` | Reloads routes | Calls `server.stop()` |
| `100` | `EventBusLifecycle` | `iridium-event` | Publishes `StartupEvent` synchronously | — | Publishes `ShutdownEvent` synchronously and stops `EventBus` |

Because shutdown reverses priority order, `EventBusLifecycle` (`100`) publishes `ShutdownEvent` and drains the event bus before `WebServerLifecycle` (`0`) stops the HTTP server.

## See also

- [Dependency injection](dependency-injection.md)
- [Events](events.md)
- [Web server](../web/webserver.md)
- [Logging](logging.md)
- [Architecture](../architecture.md)
