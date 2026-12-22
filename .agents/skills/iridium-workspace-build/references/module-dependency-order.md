# Module Dependency & Publishing Order

Order matches `PROJECTS` in [Makefile](../../../../Makefile), plus downstream
demos. Publish upstream repos before building standalone downstream repos.

## Workspace Repositories (Publish Order)

| Order | Path | Subprojects / Notes |
| --- | --- | --- |
| 1 | `core/iridium-gradle` | `iridium-catalog`, `iridium-platform`, `iridium-conventions`, `iridium-gradle-plugin` |
| 2 | `core/forgery` | `forgery-api`, `forgery-jodist` |
| 3 | `core/iridium-framework` | See framework DAG below |
| 4 | `components/iridium-web-undertow` | `web-server` slot (excluded from root `testAll`) |
| 5 | `components/iridium-json-avaje` | `json` slot (mirrors processor + `io.avaje:avaje-jsonb-generator`) |
| 6 | `core/iridium-devtools` | `iridium-hot-reloading`, `iridium-bean-graph`, `iridium-openapi-generator` |
| 7 | `components/iridium-xml-jackson` | `xml` slot (mirrors processor) |
| 8 | `extensions/iridium-openapi` | OpenAPI metadata & routes |
| 9 | `extensions/iridium-actuator` | Depends on `iridium-openapi` (runtime + annotationProcessor) |
| 10 | `demos/*` | `iridium-demo-hello`, `iridium-demo-tasks` (apps; not published) |

## `core/iridium-framework` Subprojects

Listed in `core/iridium-framework/settings.gradle.kts`:

- **Build-time / BOM / Umbrella**: `iridium-codegen`, `iridium-bom`, `iridium`
- **Core & cross-cutting**: `iridium-core`, `iridium-serialization`,
  `iridium-validation`, `iridium-config`, `iridium-log`, `iridium-event`,
  `iridium-cache`
- **Web & messaging**: `iridium-web`, `iridium-messaging`, `iridium-ws`
- **Data** (`iridium-data` aggregator):
  - `iridium-data:iridium-data-entity`
  - `iridium-data:iridium-data-migration`
  - `iridium-data:iridium-data-specification`
  - `iridium-data:iridium-data-repository`

### Internal Dependency Direction

```text
forgery-jodist
  <- iridium-codegen   (compile-only / annotationProcessor; NEVER runtime)

slf4j-api
  <- iridium-core      (bottom runtime module)
       <- iridium-serialization
            <- iridium-validation
                 <- iridium-config
                 <- iridium-web   (also depends on iridium-event)
       <- iridium-event
       <- iridium-log
       <- iridium-messaging
            <- iridium-ws         (also depends on core, validation, serialization)
       <- iridium-data
            (entity, migration, specification, repository)
       <- iridium-cache
```

Note: `iridium` (umbrella artifact) re-exports `iridium-core`, `iridium-event`,
`iridium-log`, `iridium-web`, `iridium-config`, `iridium-validation`, and
`iridium-serialization`. `iridium-codegen` is forbidden from depending on
runtime modules (`core`, `web`, `config`, `log`), enforced by ArchUnit.
