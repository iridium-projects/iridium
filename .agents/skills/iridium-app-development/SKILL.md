---
name: iridium-app-development
description: >-
  Develops, configures, debugs, and tests Iridium applications (including
  demos/* and templates/iridium-project-template) using the io.iridium4j
  Gradle plugin, OpenAPI-first controllers, compile-time DI, and devtools tasks.
  Use when building or modifying Iridium apps, configuring the iridium { } DSL,
  or running iridiumDev, iridiumBeanGraph, iridiumGenerateOpenApi, or iridiumInfo.
---

# Iridium App Development

## Plugin & Default Runtime Stack

Apply the application plugin in `build.gradle.kts`:

```kotlin
plugins {
    id("io.iridium4j") version "27.0.0"
}
```

- Default `mainClass`: `io.iridium4j.Main` (no bootstrap class required).
- Default server config keys (`application.yml`, env vars, sysprops, or CLI args):
  - `iridium.server.host` (default `0.0.0.0`)
  - `iridium.server.port` (default `8080`)
  - `iridium.server.offload-all` (default `false`)
- Default WebSocket config keys (when `iridium-ws` is enabled):
  - `iridium.ws.host` (default `0.0.0.0`)
  - `iridium.ws.port` (default `8081`)
  - `iridium.ws.max-frame-size` (default `65536`, clamped `>= 1024`)
  - `iridium.ws.client.url` (optional default outbound client target URL)
- Dynamic component slots: default providers are wired dynamically from `requires` declared in `META-INF/iridium/module.properties` (`iridium-web` -> `iridium-web-undertow`, `iridium-serialization` -> `iridium-json-avaje` + `iridium-xml-jackson`). WebSockets are opt-in: add `implementation("io.iridium4j:iridium-ws")` (or a `websocket` component) to dynamically wire `iridium-netty-websocket` and mirror the `iridium-ws` processor.
- Packaging: plain `jar` is disabled by default; `shadowJar` builds a fat JAR
  with `mergeServiceFiles()` so multiple `META-INF/services` registrars survive
  packaging, and excludes `META-INF/iridium/**`.

## Gradle DSL & Devtools

See [gradle-dsl-and-devtools.md](./references/gradle-dsl-and-devtools.md) for
every `iridium { ... }` property, default value, and task option.

Common tasks:

```bash
./gradlew iridiumInfo            # Print resolved version, components, extensions, processors
./gradlew iridiumDev             # Run with hot-reloading Java agent (iridium-hot-reloading)
./gradlew iridiumBeanGraph       # Write build/bean-graph.json + SVG/PNG UML diagrams
./gradlew iridiumGenerateOpenApi # Generate API interfaces & models from OpenAPI spec
./gradlew shadowJar              # Build fat JAR
./gradlew run                    # Run application
```

## Application Patterns & Pitfalls

### Dependency Injection
- Use `@Component` and `@Bean`. Hook startup/shutdown lifecycle via
  `@Subscribe` on `StartupEvent` / `ShutdownEvent` (`io.iridium4j.event.*`).
- Every `@Register` type (including `@RestController`, `@WSController`,
  `@Component`, `@Middleware`) must have **exactly one constructor**.
- Constructor parameters resolve from `BeanPool` by type (`T` -> `get`,
  `List<T>` -> `all`, `Optional<T>` -> `find`) unless bound by an
  `ArgumentBinder` (such as `@Value`). There are no qualifiers, scopes, or
  proxies.

### HTTP Routing & Threading Pitfall
- Controllers use `@RestController` with `@GET`, `@POST`, `@PUT`, `@PATCH`,
  `@DELETE`, `@HEAD`, `@OPTIONS`, `@PUSH`.
- **Critical Undertow pitfall:** Handlers without a request body execute
  **inline on the Undertow IO thread**; body-reading handlers dispatch to
  virtual threads. If a bodyless handler performs blocking I/O, annotate the
  method or controller with `@Blocking` (or meta-annotation), or set
  `iridium.server.offload-all=true` (`IRIDIUM_SERVER_OFFLOAD_ALL=true` /
  `--iridium.server.offload-all=true`).

### OpenAPI Contract-First Controllers
Pattern from [demos/iridium-demo-tasks](../../../demos/iridium-demo-tasks/build.gradle.kts):

```kotlin
iridium {
    openApi {
        inputSpec.set(layout.projectDirectory.file("src/main/resources/openapi/tasks-api.yaml"))
        basePackage.set("io.iridium4j.demo.tasks")
        openApiAnnotations.set(true)
    }
}
```

`compileJava` automatically depends on `iridiumGenerateOpenApi`. Generated
`*Api` interfaces carry `@Register(inherited = true)`, so implementing
controllers (like [TaskController.java](../../../demos/iridium-demo-tasks/src/main/java/io/iridium4j/demo/tasks/controller/TaskController.java))
are registered as beans automatically without repeating route annotations.

### Config, Validation, Events, Middleware
- **Config:** Lookup order is program args > env vars > system properties >
  classpath (`application.yml` / `application.yaml` / `application.properties`,
  base then profile). Bind with `@ConfigurationProperties` / `@Value` constructor
  DI (avoid manual `Config.*` / `ConfigLookup` calls); missing required values
  fail startup via `unwrap()`.
- **Validation:** Use `@Valid`, constraint annotations (`@NotNull`, `@Email`,
  `@Size`, ...), and `@EscapeHtml`. Call `Validation.validate(obj)` (returns
  `Result`) and `Validation.escape(obj)`.
- **Events:** Mark types with `@Event` and handlers with `@Subscribe`.
  `EventBus.publish(...)` returns a `Result` (a full lane is an error value,
  not an exception).
- **Middleware:** Annotate a `MiddlewareHandler` implementation with
  `@Middleware(priority = ...)` (default `0`). Runs in ascending priority order;
  may short-circuit by not calling `next.proceed()`.

## Fast In-Process Integration Testing

Follow [TaskApiTest.java](../../../demos/iridium-demo-tasks/src/test/java/io/iridium4j/demo/tasks/TaskApiTest.java)
to test routing, middleware, validation, serialization, async events, actuator,
and OpenAPI without binding a socket:

```java
BeanPool.initialize();
final Router router = Router.load();
final Response<?> resp = router.dispatch(
    new Request("GET", "/api/tasks", Map.of(), Map.of(), Map.of(), null));
```

## Verification

1. `./gradlew iridiumInfo` — confirm expected slots, extensions, and processors.
2. `./gradlew test` — run unit and in-process router integration tests.
3. `./gradlew shadowJar` — confirm fat JAR packages with merged service files.
4. `./gradlew iridiumBeanGraph` — inspect `build/bean-graph.json` for any
   unresolved dependencies when wiring changes.
