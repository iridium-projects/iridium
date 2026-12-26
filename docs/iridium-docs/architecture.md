# Architecture

Iridium has two phases. At build time, annotation processors turn annotations
into Java source and `META-INF/services` files. At runtime, the launcher loads
those services, builds one bean pool, starts a discovered web server, and
dispatches requests. Nothing is wired by reflection or classpath scanning.

## Build time

```text
annotations -> processors -> generated registrars / validators / services
```

The codegen module provides the processor base (`Processor`), the service
writer (`ServiceProcessor`), and the bean-registration model
(`BeanContributor`, `BeanRegistration`, `ArgumentBinder`). Each module ships its
own processor:

| Module | Processor output |
|---|---|
| core | `BeanRegistrarGenerated` for `@Register` types, `@Bean` factories, and `@OnShutdown` hooks |
| web | `*WebRegistrar` for controllers and generated HTTP clients |
| config | `@Value` and `@ConfigurationProperties` reads; the `@Value` argument binder |
| validation | One `*Validator` per validated type and a `ValidationRegistrar` |
| serialization | `*SerializationTarget` types for `@Serializable` |
| event | `*Definition` classes and registration on `EventBus` |
| ws | `WebSocketRegistrar` entries for `@WSController` endpoints |

`@Register` is meta-annotated onto stereotypes such as `@Component`, `@Middleware`,
`@RestController`, `@WSController`, and `@HttpClient`. A processor collects the
root types, constructs each with `new Type(pool.get(ArgType.class))`, and writes
a `public final` registrar annotated `@Generated`. The registrar implements
`io.iridium4j.core.bean.BeanRegistrar` and is listed in:

```text
META-INF/services/io.iridium4j.core.bean.BeanRegistrar
```

`ServiceProcessor` writes the `META-INF/services` entries for `@Service` types
and, when one of them is an annotation processor, the incremental-processor list
under `META-INF/gradle/incremental.annotation.processors`. Other components and
extensions ship their own service files alongside their Java. The app plugin's
fat JAR calls `mergeServiceFiles()` so multiple registrar entries survive
packaging.

A contributor's `before` and `after` names are one dependency set. Contributors
that claim names before ordinary components (`FactoryContributor`,
`EventBusContributor`) use `before = BeanContributor.class`; the shutdown
contributor runs after components so its owner bean already exists.

## Runtime

```text
Main
  -> new Iridium(args).run()
       -> ConfigInitializer.prepare(args)
       -> print banner
       -> BeanPool.initialize()
            -> ServiceLoader<BeanRegistrar> -> registrar.register(pool)
       -> discover ApplicationLifecycle (BeanPool + ServiceLoader, sorted by priority)
       -> lifecycle.start() (ValidationLifecycle, WebServerLifecycle, EventBusLifecycle, ...)
       -> shutdown hook "iridium-shutdown" (stops started lifecycles in reverse order)
       -> await shutdown latch if any lifecycle requests keepAlive()
```

### Beans and the pool

`BeanPool` is a process-wide singleton that maps bean names to instances. Names
default to the decapitalized simple name; the registrar calls `put(name, bean)`.
`get(Class)` returns the single bean assignable to a type and throws when there
is no match or more than one; `all(Class)` returns every match. The pool caches
type resolutions and clears the cache on `put` and `clear`.

Because construction is generated, each `@Register` type must have exactly one
constructor. Constructor arguments are `pool.get(Type.class)` unless an
`ArgumentBinder` supplies an expression first — config's `@Value` binder is the
shipped one. There is no name-based injection, scope, qualifier, or proxy.

### Configuration

`Config.prepare(args)` records the arguments once; a second call is a no-op.
Files are read lazily on the first access. Lookups check four layers in order:
program arguments, environment variables, system properties, then classpath
files. Files load `application.yml`, `application.yaml`, or
`application.properties`, base first and then each profile. The loader flattens
YAML into dotted keys (`server.port`) and indexed lists (`features[0]`).

The config module supplies the `ConfigInitializer` service. `new Iridium(args).run()`
discovers and invokes `ConfigInitializer.prepare(args)` before initializing
beans or starting lifecycles. Required reads return `Result` with a missing-key
or invalid-value error.

### Web server discovery

`iridium-web` defines the `WebServer` interface but does not open a socket. A
component implements it and is listed in
`META-INF/services/io.iridium4j.web.webserver.WebServer`.
`WebServer.load()` takes the first `ServiceLoader` hit and throws
`No WebServer implementation on classpath` when none exists. The Gradle plugin
selects Undertow by default; another component can replace it.

### Request pipeline

```text
socket -> WebServer -> Router.dispatch(Request)
  -> exact route for "METHOD /path"
  -> else variable routes in registration order
  -> middleware chain (ascending priority)
  -> Handler -> Response<?>
  -> ResponseWriter -> bytes / text / JSON / XML
```

A route whose path has no `{` is exact and is tried first. Variable routes match
segment count and capture `{name}` segments. No match returns `404` with no
body. Middleware runs in ascending `@Middleware(priority = ...)` order and may short-circuit by not
calling `next.proceed()`. A handler exception propagates out of the router; the
server maps it to `500`. `ResponseWriter` selects bytes for `byte[]`, UTF-8 text
for `CharSequence`, and JSON or XML through the discovered `Serializers`
mappers. An explicit `Content-Type` header wins.

### Events

`@Event` marks an event type and `@Subscribe` marks a handler method. The event
processor writes an `EventDefinition` per event type and a line that registers
it on `EventBus`. Publishing does not scan for listeners. `EventBus.publish`
returns a `Result`; a full lane or stopped bus is an error value, not a throw.
Events are spread across lanes and processed by daemon worker threads. The bus
is constructed only when a `@Subscribe` method survives and the name `eventBus`
is free.

### Shutdown

`Iridium` (`AutoCloseable`) registers a JVM shutdown hook named
`iridium-shutdown` that stops all started `ApplicationLifecycle` participants in
reverse priority order (or can be stopped explicitly via `stop()` / `close()`).
`EventBusLifecycle` (priority `100`) publishes `ShutdownEvent` synchronously and
drains the event bus lanes before default-priority services such as
`WebServerLifecycle` (priority `0`) stop the HTTP server. `iridium.reload()`
rebuilds the bean pool, re-registers the `Iridium` instance, and calls
`reload()` on each lifecycle in ascending priority order (`ValidationLifecycle`
at `-100`, then `WebServerLifecycle` at `0`); the hot-reload agent calls it when
generated registrar or validator classes change.

## Module dependency direction

`iridium-core` is the bottom. It depends only on the SLF4J API; codegen and log
are compile-only. `iridium-serialization` sits directly above core;
`iridium-validation` depends on both; `iridium-config` depends on core and
validation; `iridium-web` depends on core, validation, and serialization.
`iridium-event` depends on core and config. `iridium-messaging` depends on core,
and `iridium-ws` builds on core, messaging, validation, and serialization.
`iridium-codegen` is processor support and is not a runtime library.

```text
core
  <- serialization
       <- validation
            <- config
            <- web
  <- event (core, config)
  <- messaging <- ws (core, messaging, validation, serialization)
```

The aggregate `io.iridium4j:iridium` re-exports web, serialization, log, codegen,
and config. The server, JSON, and XML implementations are separate components.

## Extension and component model

The framework has fixed slots. A **component** fills one slot and the app needs
exactly one provider per slot. The known slots are `web-server`, `json`, and
`xml`. A component applies the `io.iridium4j.component` plugin, declares
`provides`, and the plugin writes `META-INF/iridium/component.properties`. The
app plugin reads that descriptor at compile time; two declared providers of one
slot fail the build.

An **extension** is optional. OpenAPI, data, actuator, and hot reloading are
extensions. An extension applies `io.iridium4j.extension`, which pulls in the BOM,
core, and the standard processors; extra processors are declared in the
extension. The plugin writes `META-INF/iridium/extension.properties`. An app
opts in with a normal dependency, and the app plugin mirrors the extension onto
`annotationProcessor` and adds its processors.

## See also

- [Dependency injection](core/dependency-injection.md)
- [Configuration](core/configuration.md)
- [Routing](web/routing.md)
- [Web server](web/webserver.md)
- [Code generation](codegen.md)
- [Gradle plugin](gradle-plugin.md)
- [Module reference](reference/modules.md)
