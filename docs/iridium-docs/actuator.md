# Actuator

`iridium-actuator` adds a small Spring Boot–style operational surface to an Iridium application: aggregated health, application/runtime information and a snapshot of JVM metrics. It is an optional extension and needs no bootstrap code.

## Install

```kotlin
dependencies {
    implementation("io.iridium4j:iridium-actuator:27.0.0")
}
```

The extension is picked up automatically. The module declares `@RestController("/actuator")`, so its endpoints are registered like any other controller, and it also depends on `iridium-openapi` so the endpoints document themselves.

## Endpoints

| Endpoint | Description |
|---|---|
| `GET /actuator/health` | Aggregate health. `200` while up; `503` when down or out of service. |
| `GET /actuator/info` | Application, runtime and operating-system information. |
| `GET /actuator/metrics` | JVM metrics: uptime, memory, threads, classes, GC, processors, system and runtime data. |

`ActuatorController` is a `final` class with `@RestController("/actuator")` and constructor-injected `HealthService`, `InfoService` and `JvmMetricsService`. The health handler maps the aggregate status to an HTTP status with `HealthStatus.httpStatus()`.

## Health model

`HealthStatus` is an enum whose values map to HTTP status codes:

| Status | HTTP |
|---|---|
| `DOWN` | `503` |
| `OUT_OF_SERVICE` | `503` |
| `UP` | `200` |
| `UNKNOWN` | `200` |

`Health` is a record of `HealthStatus status` and an immutable `Map<String, Object> details`. Static factories create the common states:

```java
Health.up();
Health.down();
Health.outOfService();
Health.unknown();
Health.status(HealthStatus.UP);
```

`withDetail(name, value)` returns a copy with one more detail; `withException(throwable)` adds `error` (the exception's simple class name) and `message` details.

`HealthIndicator` is the functional contract for a check:

```java
@FunctionalInterface
public interface HealthIndicator {
  Health health();
}
```

Register an indicator as a bean to contribute it:

```java
@Component
public final class DatabaseHealthIndicator implements HealthIndicator {

  @Override
  public Health health() {
    return database.up()
        ? Health.up().withDetail("connections", database.connections())
        : Health.down().withDetail("reason", "connection refused");
  }
}
```

## HealthService

`HealthService` is a `@Component` that aggregates every `HealthIndicator` bean:

- with no indicators the result is `UP`;
- each indicator is checked; a `null` result becomes `UNKNOWN` and a thrown `RuntimeException` becomes `DOWN` with exception details;
- the aggregate status is the first present in the severity order `DOWN`, `OUT_OF_SERVICE`, `UP`, `UNKNOWN`;
- component names are derived from the indicator class: a trailing `HealthIndicator` is removed and the first character is lower-cased (for example `DatabaseHealthIndicator` → `database`);
- results are collected under the `components` detail key.

`healthService.response(health)` builds the response body. It always includes `status`; when `iridium.actuator.health-details` is `true` and details exist, it adds `details`:

```json
{ "status": "UP" }
```

```json
{
  "status": "UP",
  "details": {
    "components": {
      "database": {
        "status": "UP",
        "details": { "connections": 4 }
      }
    }
  }
}
```

## Configuration

`ActuatorConfiguration` is `@ConfigurationProperties("iridium.actuator")`:

| Key | Default | Meaning |
|---|---|---|
| `iridium.actuator.health-details` | `false` | Include per-indicator details in the health response. |

## InfoService

`InfoService` is a `@Component`. `info()` returns three sections:

| Section | Keys |
|---|---|
| `app` | `name` (`iridium-actuator`), `version` (package implementation version or `unknown`). |
| `runtime` | `name` (`java.vm.name`), `version` (`java.version`), `vendor` (`java.vendor`). |
| `os` | `name` (`os.name`), `version` (`os.version`), `arch` (`os.arch`). |

Missing system properties are reported as `unknown`.

## JvmMetricsService

`JvmMetricsService` is a `@Component`. `metrics()` reads the JVM management beans and returns:

| Section | Content |
|---|---|
| top level | `uptime`, `startTime`, `processors`. |
| `memory` | `heap` and `nonHeap`, each with `used`, `committed`, `max`. |
| `threads` | `count`, `peak`, `daemon`. |
| `classes` | `loaded`, `total`, `unloaded`. |
| `gc` | `count`, `time`, and a `collectors` list of `name`, `count`, `time`. |
| `system` | `name`, `version`, `arch`, `loadAverage`. |
| `runtime` | `java`, `vendor`, `vm`, `vmVersion`. |

GC collection counts and times are clamped at zero before they are summed.

## OpenAPI integration

`ActuatorController` carries an `@OpenApiTag` and an `@OpenApi` operation for each endpoint, including response examples and status codes. This documentation is emitted through the OpenAPI module, so a published application exposes it alongside its other routes.

## See also

- [OpenAPI](openapi.md)
- [Serialization](serialization.md)
- [Web routing](web/routing.md)
- [Web responses](web/responses.md)
- [Reference: modules](reference/modules.md)
