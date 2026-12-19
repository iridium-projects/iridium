# Iridium

Iridium is a small, full-stack Java framework — "Hardwired Java". It is inspired
by Spring Boot but built to stay small: dependency injection, configuration,
HTTP, validation, serialization, events, logging, WebSockets, and data are wired
at compile time and discovered at startup through generated registrars and
`ServiceLoader`, not classpath scanning or reflection. An application is a set of
`@Component` classes plus controllers; the Gradle plugin supplies the default
server, JSON, and XML components and a fat JAR.

Group `cc.asylum`, framework version `27.0.0`. Requires Java 25 and Gradle 9.

## Key features

- Compile-time dependency injection: `@Component`, `@Bean`, and a single
  process-wide `BeanPool`; generated `BeanRegistrar` classes do the wiring.
- Configuration binding from arguments, environment, system properties, and
  `application.yml` / `application.properties`, via `@Value` and
  `@ConfigurationProperties`.
- Annotation-based HTTP routing with `@RestController` and `@GET`, `@POST`,
  `@PUT`, `@PATCH`, `@DELETE`, `@HEAD`, `@OPTIONS`, `@PUSH`.
- Request binding with `@PathVariable`, `@RequestParam`, `@RequestHeader`,
  `@CookieValue`, and `@RequestBody`.
- Generated Bean Validation–style constraints (`@NotNull`, `@Email`, `@Size`, …).
- Pluggable serialization: JSON and XML through discovered mapper components.
- In-process events with `@Event` and `@Subscribe`.
- SLF4J 2.0 logging with a minimal built-in binding.
- WebSockets via `@WSController` and generated endpoint registrars.
- Data access annotations and a Jimmer-backed extension.
- Hot reloading through a Java agent that rebuilds beans, validation, and routes.
- A Gradle plugin that wires processors, the default stack, and packaging.

## Quick start

```kotlin
plugins {
    id("cc.asylum.iridium") version "27.0.0"
}
```

The plugin defaults `application.mainClass` to `cc.asylum.iridium.Main`, so no
bootstrap class is needed.

```yaml
iridium:
  server:
    host: 0.0.0.0
    port: 8080
```

```java
@RestController
public final class HelloController {

    @GET("/hello")
    public Response<?> hello(@RequestParam(defaultValue = "world") final String name) {
        return Response.ok("Hello, " + name + "!");
    }
}
```

```bash
./gradlew run
```

Default stack: Undertow (`web-server`), Avaje JSON (`json`), Jackson XML (`xml`).
Any slot can be replaced by depending on a different component.

## Requirements

- Java 25
- Gradle 9

## Documentation

Start with the overview pages, then read the area you are changing.

**Overview**

- [Getting started](getting-started.md)
- [Architecture](architecture.md)
- [Docs index (this page)](index.md)

**Core**

- [Dependency injection](core/dependency-injection.md)
- [Result](core/result.md)
- [Configuration](core/configuration.md)
- [Events](core/events.md)
- [Logging](core/logging.md)
- [Shutdown](core/shutdown.md)

**Web**

- [Routing](web/routing.md)
- [Binding](web/binding.md)
- [Responses](web/responses.md)
- [Middleware](web/middleware.md)
- [HTTP clients](web/http-clients.md)
- [Web server](web/webserver.md)

**Cross-cutting**

- [Validation](validation.md)
- [Serialization](serialization.md)
- [WebSockets](websockets.md)

**Integrations and operations**

- [OpenAPI](openapi.md)
- [Actuator](actuator.md)
- [Hot reloading](hot-reloading.md)
- [Data](data.md)

**Build and extension model**

- [Code generation](codegen.md)
- [Gradle plugin](gradle-plugin.md)
- [Forgery](forgery.md)
- [Templates](templates.md)

**Reference**

- [Modules](reference/modules.md)
- [Versioning](versioning.md)

## See also

- [Getting started](getting-started.md)
- [Architecture](architecture.md)
- [Module reference](reference/modules.md)
- [Gradle plugin](gradle-plugin.md)
