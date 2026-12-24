# Iridium Gradle DSL & Devtools Reference

Sourced from `core/iridium-gradle/iridium-gradle-plugin/src/main/kotlin/cc/asylum/iridium/gradle/`.

## `iridium { ... }` Extension (`IridiumExtension`)

| Property | Default | Purpose |
| --- | --- | --- |
| `version` | `IridiumVersions.of(project)` | Iridium framework version (`cc.asylum:iridium` & core processors). |
| `platformVersion` | `IridiumVersions.platformOf(project)` | Version of `cc.asylum:iridium-platform`. |
| `mainClass` | `"cc.asylum.iridium.Main"` | Synced with `application.mainClass` if unset. |

### `components { ... }` (`ComponentsSpec`)

- `useDefaults`: `true` (dynamically wires default providers for slots required by modules/extensions on the classpath: core `iridium` requires `web-server`, `json`, `xml`; adding `iridium-ws` requires `websocket`)
- `disabledSlots`: empty set; helper `disable("web-server", ...)`
- `declared`: empty list; helper `use("group:artifact[:version]")` (added to `implementation`)

### `extensions { ... }` (`ExtensionsSpec`)

- `useDefaults`: `true`
- `defaults`: empty list (overrides default extensions if non-empty)
- `disabled`: empty set; helper `disable("module", ...)`
- `enabled`: empty list; helper `enable("group:artifact[:version]")` (added to `implementation`)

### `dev { ... }` (`DevSpec` -> `iridiumDev`)

- `hotReload`: `true` (attaches `cc.asylum:iridium-hot-reloading` as `-javaagent`)
- `restartOnSchemaChange`: `true` (auto-restarts on exit code `42`, aborting after 5 restarts within 3s)
- `watchDirs`: `build/classes/java/main`, `build/resources/main`
- `host` / `port`: optional overrides passed as `-Diridium.server.{host,port}=...`
- `debug`: `false` (enables JDWP `suspend=n`)
- `debugPort`: `5005`
- `jvmArgs` / `args`: empty lists
- On JetBrains JDKs, `iridiumDev` automatically adds `-XX:+AllowEnhancedClassRedefinition`.

### `packaging { ... }` (`PackagingSpec`)

- `fatJar`: `true` (disables `jar`, enables Classifier-less `shadowJar` with `mergeServiceFiles()`, excludes `META-INF/iridium/**`, points `startScripts` at `shadowJar`).

### `openApi { ... }` (`OpenApiSpec` -> `iridiumGenerateOpenApi`)

When `inputSpec` is present, `compileJava` depends on `iridiumGenerateOpenApi` and adds `outputDir` to `main.java`.

| Property | Default |
| --- | --- |
| `inputSpec` | unset (required to enable generation) |
| `outputDir` | `build/generated/sources/openapi/java/main` |
| `basePackage` / `apiPackage` / `modelPackage` | optional |
| `mode` | `"server"` |
| `grouping` | `"tag"` |
| `interfaceSuffix` | `"Api"` |
| `generateModels` | `true` |
| `validation` | `true` |
| `openApiAnnotations` | `false` |
| `blocking` | `false` |

## Tasks Registered by `IridiumPlugin`

| Task | Tool / Entry Point | Output / Behavior |
| --- | --- | --- |
| `iridiumInfo` | In-process | Prints version, main class, hot reload flag, components, disabled slots, extensions, and sorted `annotationProcessor` deps. |
| `iridiumDev` | `iridium-hot-reloading` agent | Runs app with `-javaagent:<jar>=<watchDirs>`; restarts on exit code `42` when `restartOnSchemaChange = true`. |
| `iridiumBeanGraph` | `cc.asylum.iridium.graph.cli.BeanGraphCommand` | Runs headless JVM against `main` output + `iridium-bean-graph` tool classpath; writes `<rootBuildDir>/bean-graph.json` plus `svg`, `png` diagrams (configurable via `diagramFormats`). |
| `iridiumGenerateOpenApi` | `cc.asylum.iridium.openapi.generator.cli.OpenApiGeneratorCommand` | Cleans `outputDir` and generates API interfaces/models from `inputSpec`. |

## Always-Added Framework Dependencies

`IridiumPlugin.addFrameworkCore` adds:
- `implementation`, `annotationProcessor`, `testImplementation`: `platform(cc.asylum:iridium-platform)`
- `implementation`: `cc.asylum:iridium`
- `compileOnly`: `cc.asylum:iridium-codegen`
- `annotationProcessor`: `iridium-codegen`, `iridium-core`, `iridium-event`,
  `iridium-web`, `iridium-config`, `iridium-validation`, `iridium-serialization`,
  `iridium-bean-graph`

Optional module processors (such as `iridium-ws`) are mirrored dynamically when
their `META-INF/iridium/module.properties` (`mirrorProcessor=true`) is discovered
on the classpath rather than always added.
