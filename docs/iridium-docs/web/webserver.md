# Web Server

`WebServer` is a service-provider interface: `iridium-web` defines the contract, and a separate component supplies the listening server. The default implementation is embedded Undertow; any implementation discovered through `ServiceLoader` can replace it.

## SPI

`cc.asylum.iridium.web.webserver.WebServer` declares the server contract:

```java
void start(int port, String host);
void registerRoutes();
byte[] exchange(String baseUrl, String method, String path, String contentType, byte[] body);
default void stop();
static WebServer load();
static void reload();
```

- `start(port, host)` binds and starts the server. A `null` host means the implementation default.
- `registerRoutes()` loads generated routes into the running server.
- `exchange(...)` performs an outbound HTTP request and returns the response body.
- `stop()` runs registered shutdown hooks.
- `load()` returns the single implementation on the classpath.
- `reload()` rebuilds runtime state and reloads routes.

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

If no provider is on the classpath, `load()` throws `IllegalStateException("No WebServer implementation on classpath")`. Discovery is driven by `META-INF/services/cc.asylum.iridium.web.webserver.WebServer`; the Undertow component registers `cc.asylum.iridium.web.undertow.UndertowWebServer`.

## Default stop and reload

The default `stop()` runs every `ShutdownHook` bean sorted by `priority()`:

```java
BeanPool.instance().all(ShutdownHook.class).stream()
    .sorted(Comparator.comparingInt(ShutdownHook::priority))
    .forEach(ShutdownHook::run);
```

`reload()` reinitializes the runtime and then reloads routes:

```java
BeanPool.initialize();
Validation.reset();
Validation.initialize();
load().registerRoutes();
```

This is the hook used by hot reloading; see [../hot-reloading.md](../hot-reloading.md).

## Startup

`Iridium.run(host, port, args)` is the application entry point:

```java
public static void run(String host, int port, String[] args);
```

It prints the startup banner, prepares configuration through the first `ConfigInitializer`, then:

1. `BeanPool.initialize()`;
2. `WebServer.load()`;
3. `server.start(port, host)`;
4. `server.registerRoutes()`;
5. installs a shutdown thread that calls `server.stop()`;
6. blocks the calling thread on a latch until interrupted.

The Gradle plugin supplies the `cc.asylum.iridium.Main` launcher, which resolves `iridium.server.host` (default `0.0.0.0`) and `iridium.server.port` (default `8080`).

## Plugging in an implementation

Provide a class implementing `WebServer` and list it in:

```text
META-INF/services/cc.asylum.iridium.web.webserver.WebServer
```

```yaml
kind: component
name: my-web-server
provides: web-server
```

Packaging it as an Iridium component makes it available to the assembler; the first provider found wins. The default provider (`iridium-web-undertow`) runs bodyless handlers inline on the Undertow IO thread and dispatches handlers that read a request body or are marked with `@Blocking` to virtual threads, caps request bodies at 1,048,576 bytes (`413 Payload Too Large`), maps handler exceptions to `500 Internal Server Error`, and returns the router's `404` for unmatched routes.

`@Blocking` can be placed on a controller class or method, or used as a meta-annotation on an integration annotation (for example `@JdbcBlocking` annotated with `@Blocking`). Blocking middleware can override `Middleware.blocking()` or be annotated with `@Blocking`. Its `@ConfigurationProperties("iridium.server")` `WebServerConfig` is injected into the server bean through a `@Bean` factory; set `iridium.server.offload-all=true` in configuration (file, `IRIDIUM_SERVER_OFFLOAD_ALL` environment variable, CLI flag, or system property) to dispatch every handler to a virtual thread, for example when bodyless handlers perform blocking I/O. `WebServer.load()` resolves the server bean from `BeanPool` when available, falling back to `ServiceLoader` outside a running application container. See [../reference/modules.md](../reference/modules.md) for module names.

See also: [routing.md](routing.md), [middleware.md](middleware.md), [../hot-reloading.md](../hot-reloading.md), [../actuator.md](../actuator.md), [../architecture.md](../architecture.md).
