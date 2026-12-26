# Web Server

`WebServer` is a service-provider interface: `iridium-web` defines the contract, and a separate component supplies the listening server. The default implementation is embedded Undertow; any implementation discovered through `ServiceLoader` can replace it.

## SPI

`io.iridium4j.web.webserver.WebServer` declares the server contract:

```java
void start(int port, String host);
void registerRoutes();
byte[] exchange(String baseUrl, String method, String path, String contentType, byte[] body);
default void stop();
static Optional<WebServer> find();
static WebServer load();
```

- `start(port, host)` binds and starts the server. A `null` host means the implementation default.
- `registerRoutes()` loads generated routes into the running server.
- `exchange(...)` performs an outbound HTTP request and returns the response body.
- `stop()` stops the server and releases its listening resources (default no-op).
- `find()` returns the `WebServer` bean from `BeanPool` or the first `ServiceLoader` implementation if present.
- `load()` delegates to `find()` and throws if no implementation is on the classpath.

`WebRegistrar` (`@Internal`) is the companion SPI for route population:

```java
void register(Router router);
```

`Router.load()` iterates `ServiceLoader.load(WebRegistrar.class)` and calls each registrar. Generated code supplies one `WebRegistrarGenerated`.

## Discovery and failure

`WebServer.load()` lazily reads the first `ServiceLoader.load(WebServer.class)` hit and caches it:

```java
static final WebServer SERVER = ServiceLoader.load(WebServer.class).findFirst()
    .orElseThrow(() -> new IllegalStateException("No WebServer implementation on classpath"));
```

If no provider is on the classpath, `load()` throws `IllegalStateException("No WebServer implementation on classpath")`. Discovery is driven by `META-INF/services/io.iridium4j.web.webserver.WebServer`; the Undertow component registers `io.iridium4j.web.undertow.UndertowWebServer`.

## Lifecycle integration and reload

`WebServerLifecycle` (`@Internal`, `@ServiceProvider` for `ApplicationLifecycle`) owns web server startup, shutdown, and route reload:

- `start()`: calls `WebServer.find()`. If empty, it skips startup cleanly so headless apps can run without a web server. Otherwise it reads `iridium.server.host` (default `0.0.0.0`) and `iridium.server.port` (default `8080`) via `ConfigLookup`, starts the server, and registers routes (stopping the server if route registration fails).
- `stop()`: stops the running server instance. `ShutdownEvent` publication and `EventBus` draining are handled separately by `EventBusLifecycle` in `iridium-event`.
- `reload()`: calls `registerRoutes()` on the running (or discovered) server.
- `keepAlive()`: returns `true` while a server is running.

Hot reloading looks up the active `Iridium` instance in `BeanPool` (or creates one if absent) and calls `reload()`, which reinitializes `BeanPool`, re-registers the `Iridium` instance, and notifies active (or discovered) `ApplicationLifecycle` participants in ascending priority order (`ValidationLifecycle` at `-100`, then `WebServerLifecycle` at `0`); see [../hot-reloading.md](../hot-reloading.md).

## Startup

`new io.iridium4j.Iridium(args).run()` is the application entry point:

```java
new Iridium(args).run();
```

It prepares configuration through discovered `ConfigInitializer` providers, prints the startup banner, calls `BeanPool.initialize()`, registers the `Iridium` instance in `BeanPool`, starts discovered `ApplicationLifecycle` participants in ascending priority order, installs a shutdown hook to stop them in reverse order, and blocks while any participant requests `keepAlive()`.

The Gradle plugin supplies the `io.iridium4j.Main` launcher, which delegates directly to `new Iridium(args).run()`.

## Plugging in an implementation

Provide a class implementing `WebServer` and list it in:

```text
META-INF/services/io.iridium4j.web.webserver.WebServer
```

```yaml
kind: component
name: my-web-server
provides: web-server
```

Packaging it as an Iridium component makes it available to the assembler; the first provider found wins. The default provider (`iridium-web-undertow`) runs bodyless handlers inline on the Undertow IO thread and dispatches handlers that read a request body or are marked with `@Blocking` to virtual threads, caps request bodies at 1,048,576 bytes (`413 Payload Too Large`), maps handler exceptions to `500 Internal Server Error`, and returns the router's `404` for unmatched routes.

`@Blocking` can be placed on a controller class or method, or used as a meta-annotation on an integration annotation (for example `@JdbcBlocking` annotated with `@Blocking`). Blocking middleware can set `@Middleware(blocking = true)`, override `MiddlewareHandler.blocking()`, or be annotated with `@Blocking`. Its `@ConfigurationProperties("iridium.server")` `WebServerConfig` is injected into the server bean through a `@Bean` factory; set `iridium.server.offload-all=true` in configuration (file, `IRIDIUM_SERVER_OFFLOAD_ALL` environment variable, CLI flag, or system property) to dispatch every handler to a virtual thread, for example when bodyless handlers perform blocking I/O. `WebServer.load()` resolves the server bean from `BeanPool` when available, falling back to `ServiceLoader` outside a running application container. See [../reference/modules.md](../reference/modules.md) for module names.

See also: [routing.md](routing.md), [middleware.md](middleware.md), [../hot-reloading.md](../hot-reloading.md), [../actuator.md](../actuator.md), [../architecture.md](../architecture.md).
