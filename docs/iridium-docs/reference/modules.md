# Modules

All framework modules share group `io.iridium4j` and version `27.0.0`. Each is a
separate project or subproject in the workspace. "Depends on" lists declared
compile/runtime dependencies unless noted.

## Framework

Project `iridium-framework` (`iridium`).

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-core | `io.iridium4j:iridium-core` | `io.iridium4j.core` | Bottom module: beans, lifecycle SPI, result, internal fence | `BeanPool`, `BeanRegistrar`, `ApplicationLifecycle`, `ConfigLookup`, `@Component`, `@Middleware`, `@Bean`, `Result`, `Ok`, `Err`, `Unit`, `@Internal` | SLF4J API; codegen compile-only |
| iridium-codegen | `io.iridium4j:iridium-codegen` | `io.iridium4j.codegen` | Annotation-processor support and registrar writing | `Register`, `Service`, `Processor`, `Processing`, `BeanContributor`, `BeanRegistration`, `ArgumentBinder`, `ServiceProcessor`, `Generated` | Forgery Jodist |
| iridium-web | `io.iridium4j:iridium-web` | `io.iridium4j.web` | Controllers, router, responses, middleware, web server SPI & lifecycle, HTTP clients | `@RestController`, `@GET` … `@PUSH`, `@PathVariable`, `@RequestParam`, `@RequestBody`, `Response`, `Router`, `WebServer`, `WebServerLifecycle`, `@HttpClient` | core, validation, serialization; codegen compile-only |
| iridium-config | `io.iridium4j:iridium-config` | `io.iridium4j.config` | Layered configuration and binding | `Config`, `@Value`, `@ConfigurationProperties`, `@Default`, `IridiumConfigInitializer`, `Sources`, `ConfigContributor`, `ValueBinder` | core, validation; SnakeYAML; codegen compile-only |
| iridium-event | `io.iridium4j:iridium-event` | `io.iridium4j.event` | In-process event bus | `EventBus`, `EventDefinition`, `@Event`, `@Subscribe`, `EventHandler`, `EventLane`, `EventWorker` | core, config, JCTools; codegen compile-only |
| iridium-log | `io.iridium4j:iridium-log` | `io.iridium4j.log` | Log4j 2 SLF4J 2.0 binding and config-driven log levels | `LogConfig`, `LogConfigurer`, `LogLevels` | core, config, SLF4J API, Log4j 2, Disruptor; codegen compile-only |
| iridium-validation | `io.iridium4j:iridium-validation` | `io.iridium4j.validation` | Generated constraints and escaping | `Validation`, `@Valid`, `Validator`, `ValidationRegistrar`, `ConstraintViolation`, `@NotNull`, `@Email`, `@Size`, `@EscapeHtml` | core, serialization; codegen compile-only |
| iridium-serialization | `io.iridium4j:iridium-serialization` | `io.iridium4j.serialization` | Serialization SPI and generated targets | `@Serializable`, `Serializers`, `ObjectMapper`, `JsonMapper`, `XMLMapper`, `SerializationTarget`, `SerializationType` | core; codegen compile-only |
| iridium-data | `io.iridium4j:iridium-data` | `io.iridium4j.data` | Data entity annotations | `@Entity`, `@Id`, `@Column` | core, config; codegen compile-only |
| iridium-ws | `io.iridium4j:iridium-ws` | `io.iridium4j`, `io.iridium4j.ws`, `io.iridium4j.annotation`, `io.iridium4j.session` | WebSocket endpoints and routing | `@WSController`, `WebSocketRouter`, `WebSocketEndpoint`, `WebSocketCodec`, `@OnOpen`, `@OnMessage`, `@OnClose`, `@OnError`, `@SendTo` | core, messaging, validation, serialization; codegen compile-only |
| iridium-messaging | `io.iridium4j:iridium-messaging` | `io.iridium4j`, `io.iridium4j.factory` | Transport-neutral messaging types | `Message`, `Session`, `SessionFactory` | core; codegen compile-only |

## Components

Applied with the `io.iridium4j.component` plugin; each fills one framework slot.

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-web-undertow | `io.iridium4j:iridium-web-undertow` | `io.iridium4j.web.undertow` | Default `web-server` component | `UndertowWebServer`, `UndertowClients` | Undertow core, SLF4J JUL |
| iridium-json-avaje | `io.iridium4j:iridium-json-avaje` | `io.iridium4j.json` | Default `json` component | `AvajeJsonMapper`, `AvajeSerializationContributor` | Avaje Jsonb; Avaje jsonb generator |
| iridium-xml-jackson | `io.iridium4j:iridium-xml-jackson` | `io.iridium4j.xml` | Default `xml` component | `JacksonXmlMapper`, `JacksonXmlSerializationContributor` | Jackson dataformat XML |

## Extensions

Applied with the `io.iridium4j.extension` plugin; opt in from an app with a normal
dependency.

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-openapi | `io.iridium4j:iridium-openapi` | `io.iridium4j.web.openapi` | OpenAPI metadata and route registration | `OpenApiController`, `OpenApiService`, `OpenApiConfig`, `@OpenApi`, `OpenApiProcessor` | iridium-web, swagger-core |
| iridium-actuator | `io.iridium4j:iridium-actuator` | `io.iridium4j.actuator` | Health, info, and JVM metrics endpoints | `ActuatorController`, `HealthIndicator`, `Health`, `HealthService`, `InfoService`, `JvmMetricsService`, `ActuatorConfiguration` | iridium-web, iridium-openapi |
| iridium-data-jimmer | `io.iridium4j:iridium-data-jimmer` | `io.iridium4j.data` | Jimmer-backed repositories and data source | `DataClients`, `DataSettings`, `Repository`, `CrudRepository`, `SpecRepository`, specs, `Dialects` | Jimmer SQL, Jackson databind, HikariCP; Jimmer APT |
| iridium-hot-reloading | `io.iridium4j:iridium-hot-reloading` | `io.iridium4j.reloading` | Java agent that reloads classes and calls `Iridium.reload()` on the active `Iridium` bean | `HotReloadingAgent`, `Reloader`, `ClassWatcher` | Iridium core and iridium |

## Build and generation

| Project | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-gradle | `io.iridium4j:iridium-gradle-plugin` | `io.iridium4j.gradle` | Gradle app, component, and extension plugins | `IridiumPlugin` (`io.iridium4j`), `ExtensionPlugin` (`io.iridium4j.extension`), `ComponentPlugin` (`io.iridium4j.component`), `Resolver`, `Defaults`, `Wiring` | Shadow plugin |
| iridium (bootstrap & aggregate) | `io.iridium4j:iridium` | `io.iridium4j` | Application entry point, startup banner, and umbrella artifact re-exporting default framework modules | `Main`, `Iridium`, `Banner` | iridium-core, iridium-event, iridium-log, iridium-web, iridium-config, iridium-validation, iridium-serialization |
| iridium-bom | `io.iridium4j:iridium-bom` | — | Version platform for framework and component modules | — | — |
| forgery-api | `io.iridium4j:forgery-api` | `io.iridium4j.forgery` | Java source-generation model and API | `Forgery`, `SourceFile`, `SourceFileBuilder`, model/expr/stmt/type/member | — |
| forgery-jodist | `io.iridium4j:forgery-jodist` | `io.iridium4j.forgery.jodist` | Jodist-backed source renderer | `JodistBackend`, `JavaFileRenderer`, `TypeRenderer`, `MemberRenderer` | forgery-api, Jodist |

## Templates and examples

| Project | Coordinate | Purpose |
|---|---|---|
| iridium-component-template | `io.iridium4j:iridium-component-template` | Starting point for a component; applies `io.iridium4j.component` and declares a slot |
| iridium-extension-template | `io.iridium4j:iridium-extension-template` | Starting point for an extension; applies `io.iridium4j.extension` and can add processors |
| iridium-demo-hello | example app | Sample application with controllers, validation, configuration, and the default stack |

## Supporting projects

| Project | Purpose |
|---|---|
| iridium-page | Static documentation/landing page |
| website | Next.js site |
| iridium-docs | This documentation set |

## See also

- [Architecture](../architecture.md)
- [Gradle plugin](../gradle-plugin.md)
- [Code generation](../codegen.md)
- [Forgery](../forgery.md)
- [Templates](../templates.md)
