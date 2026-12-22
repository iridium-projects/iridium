# Modules

All framework modules share group `cc.asylum` and version `27.0.0`. Each is a
separate project or subproject in the workspace. "Depends on" lists declared
compile/runtime dependencies unless noted.

## Framework

Project `iridium-framework` (`iridium`).

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-core | `cc.asylum:iridium-core` | `cc.asylum.iridium.core` | Bottom module: beans, lifecycle SPI, result, internal fence | `BeanPool`, `BeanRegistrar`, `ApplicationLifecycle`, `ConfigLookup`, `@Component`, `@Bean`, `Result`, `Ok`, `Err`, `Unit`, `@Internal` | SLF4J API; codegen compile-only |
| iridium-codegen | `cc.asylum:iridium-codegen` | `cc.asylum.iridium.codegen` | Annotation-processor support and registrar writing | `Register`, `Service`, `Processor`, `Processing`, `BeanContributor`, `BeanRegistration`, `ArgumentBinder`, `ServiceProcessor`, `Generated` | Forgery Jodist |
| iridium-web | `cc.asylum:iridium-web` | `cc.asylum.iridium.web` | Controllers, router, responses, middleware, web server SPI & lifecycle, HTTP clients | `@RestController`, `@GET` … `@PUSH`, `@PathVariable`, `@RequestParam`, `@RequestBody`, `Response`, `Router`, `WebServer`, `WebServerLifecycle`, `@HttpClient` | core, validation, serialization; codegen compile-only |
| iridium-config | `cc.asylum:iridium-config` | `cc.asylum.iridium.config` | Layered configuration and binding | `Config`, `@Value`, `@ConfigurationProperties`, `@Default`, `IridiumConfigInitializer`, `Sources`, `ConfigContributor`, `ValueBinder` | core, validation; SnakeYAML; codegen compile-only |
| iridium-event | `cc.asylum:iridium-event` | `cc.asylum.iridium.event` | In-process event bus | `EventBus`, `EventDefinition`, `@Event`, `@Subscribe`, `EventHandler`, `EventLane`, `EventWorker` | core, config, JCTools; codegen compile-only |
| iridium-log | `cc.asylum:iridium-log` | `cc.asylum.iridium.log` | Log4j 2 SLF4J 2.0 binding and config-driven log levels | `LogConfig`, `LogConfigurer`, `LogLevels` | core, config, SLF4J API, Log4j 2, Disruptor; codegen compile-only |
| iridium-validation | `cc.asylum:iridium-validation` | `cc.asylum.iridium.validation` | Generated constraints and escaping | `Validation`, `@Valid`, `Validator`, `ValidationRegistrar`, `ConstraintViolation`, `@NotNull`, `@Email`, `@Size`, `@EscapeHtml` | core, serialization; codegen compile-only |
| iridium-serialization | `cc.asylum:iridium-serialization` | `cc.asylum.iridium.serialization` | Serialization SPI and generated targets | `@Serializable`, `Serializers`, `ObjectMapper`, `JsonMapper`, `XMLMapper`, `SerializationTarget`, `SerializationType` | core; codegen compile-only |
| iridium-data | `cc.asylum:iridium-data` | `cc.asylum.iridium.data` | Data entity annotations | `@Entity`, `@Id`, `@Column` | core, config; codegen compile-only |
| iridium-ws | `cc.asylum:iridium-ws` | `cc.asylum.iridium`, `cc.asylum.iridium.ws`, `cc.asylum.iridium.annotation`, `cc.asylum.iridium.session` | WebSocket endpoints and routing | `@WSController`, `WebSocketRouter`, `WebSocketEndpoint`, `WebSocketCodec`, `@OnOpen`, `@OnMessage`, `@OnClose`, `@OnError`, `@SendTo` | core, messaging, validation, serialization; codegen compile-only |
| iridium-messaging | `cc.asylum:iridium-messaging` | `cc.asylum.iridium`, `cc.asylum.iridium.factory` | Transport-neutral messaging types | `Message`, `Session`, `SessionFactory` | core; codegen compile-only |

## Components

Applied with the `iridium.component` plugin; each fills one framework slot.

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-web-undertow | `cc.asylum:iridium-web-undertow` | `cc.asylum.iridium.web.undertow` | Default `web-server` component | `UndertowWebServer`, `UndertowClients` | Undertow core, SLF4J JUL |
| iridium-json-avaje | `cc.asylum:iridium-json-avaje` | `cc.asylum.iridium.json` | Default `json` component | `AvajeJsonMapper`, `AvajeSerializationContributor` | Avaje Jsonb; Avaje jsonb generator |
| iridium-xml-jackson | `cc.asylum:iridium-xml-jackson` | `cc.asylum.iridium.xml` | Default `xml` component | `JacksonXmlMapper`, `JacksonXmlSerializationContributor` | Jackson dataformat XML |

## Extensions

Applied with the `iridium.extension` plugin; opt in from an app with a normal
dependency.

| Module | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-openapi | `cc.asylum:iridium-openapi` | `cc.asylum.iridium.web.openapi` | OpenAPI metadata and route registration | `OpenApiController`, `OpenApiService`, `OpenApiConfig`, `@OpenApi`, `OpenApiProcessor` | iridium-web, swagger-core |
| iridium-actuator | `cc.asylum:iridium-actuator` | `cc.asylum.iridium.actuator` | Health, info, and JVM metrics endpoints | `ActuatorController`, `HealthIndicator`, `Health`, `HealthService`, `InfoService`, `JvmMetricsService`, `ActuatorConfiguration` | iridium-web, iridium-openapi |
| iridium-data-jimmer | `cc.asylum:iridium-data-jimmer` | `cc.asylum.iridium.data` | Jimmer-backed repositories and data source | `DataClients`, `DataSettings`, `Repository`, `CrudRepository`, `SpecRepository`, specs, `Dialects` | Jimmer SQL, Jackson databind, HikariCP; Jimmer APT |
| iridium-hot-reloading | `cc.asylum:iridium-hot-reloading` | `cc.asylum.iridium.reloading` | Java agent that reloads classes and calls `Iridium.reload()` on the active `Iridium` bean | `HotReloadingAgent`, `Reloader`, `ClassWatcher` | Iridium core and iridium |

## Build and generation

| Project | Coordinate | Package(s) | Purpose | Key types | Depends on |
|---|---|---|---|---|---|
| iridium-gradle | `cc.asylum:iridium-gradle-plugin` | `cc.asylum.iridium.gradle` | Gradle app, component, and extension plugins | `IridiumPlugin` (`cc.asylum.iridium`), `ExtensionPlugin` (`iridium.extension`), `ComponentPlugin` (`iridium.component`), `Resolver`, `Defaults`, `Wiring` | Shadow plugin |
| iridium (bootstrap & aggregate) | `cc.asylum:iridium` | `cc.asylum.iridium` | Application entry point, startup banner, and umbrella artifact re-exporting default framework modules | `Main`, `Iridium`, `Banner` | iridium-core, iridium-event, iridium-log, iridium-web, iridium-config, iridium-validation, iridium-serialization |
| iridium-bom | `cc.asylum:iridium-bom` | — | Version platform for framework and component modules | — | — |
| forgery-api | `cc.asylum:forgery-api` | `cc.asylum.forgery` | Java source-generation model and API | `Forgery`, `SourceFile`, `SourceFileBuilder`, model/expr/stmt/type/member | — |
| forgery-jodist | `cc.asylum:forgery-jodist` | `cc.asylum.forgery.jodist` | Jodist-backed source renderer | `JodistBackend`, `JavaFileRenderer`, `TypeRenderer`, `MemberRenderer` | forgery-api, Jodist |

## Templates and examples

| Project | Coordinate | Purpose |
|---|---|---|
| iridium-component-template | `cc.asylum:iridium-component-template` | Starting point for a component; applies `iridium.component` and declares a slot |
| iridium-extension-template | `cc.asylum:iridium-extension-template` | Starting point for an extension; applies `iridium.extension` and can add processors |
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
