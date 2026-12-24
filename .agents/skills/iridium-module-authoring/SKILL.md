---
name: iridium-module-authoring
description: >-
  Scaffolds and implements new Iridium components, extensions, devtools,
  templates, and framework modules, including slot/descriptor configuration and
  @Internal visibility rules. Use when adding a new repo or subproject to
  iridium-workspace or configuring iridium.component / iridium.extension plugins.
---

# Iridium Module Authoring

## Choose the Right Module Kind

| Kind | Gradle Plugin | Use When | Descriptor / Slot |
| --- | --- | --- | --- |
| **Component** | `iridium.component` | Replacing or implementing a mutually exclusive framework slot. | `META-INF/iridium/component.properties` (`provides.set("<slot>")`). |
| **Extension** | `iridium.extension` | Adding optional routes, beans, or processors alongside the stack. | `META-INF/iridium/extension.properties` (no slot). |
| **Devtool** | `java-library`, `iridium.java`, `iridium.publish`, `iridium.test` | Standalone build/dev tool, Java agent, or CLI under `core/iridium-devtools/`. | None. |
| **Framework module** | `iridium.java`, `iridium.publish`, `iridium.test` | Core capability under `core/iridium-framework/`. | Optional `META-INF/iridium/module.properties` (`requires=<slots>`, `mirrorProcessor=true`) when the module needs component slots or ships an annotation processor. |

### Component Slots (`Slots.kt`)

Known mutually exclusive slots in `core/iridium-gradle/iridium-gradle-plugin/src/main/kotlin/cc/asylum/iridium/gradle/model/Slots.kt`:

- `web-server` (default: `iridium-web-undertow`, `mirrorProcessor = false`)
- `json` (default: `iridium-json-avaje`, `mirrorProcessor = true`, adds `io.avaje:avaje-jsonb-generator`)
- `xml` (default: `iridium-xml-jackson`, `mirrorProcessor = true`)
- `websocket` (default: `iridium-netty-websocket`, `mirrorProcessor = false`; wired dynamically only when a module or extension on the classpath declares `requires=websocket`, such as `iridium-ws`)

Default component providers are wired dynamically based on `requires` declared in `META-INF/iridium/module.properties` (`iridium-web` -> `web-server`, `iridium-serialization` -> `json,xml`, `iridium-ws` -> `websocket`) and extension/component descriptors. Two declared providers for the same slot fail the application build.

### Component vs Extension Plugin Options

- **`iridiumComponent { ... }`**: `provides`, `requires` (`requires.add("<slot>")`), `processors`, `mirrorProcessor` (defaults to **`false`**), `runtime` (defaults to `true`). Set `mirrorProcessor.set(true)` if the component ships an annotation processor or serialization contributor (as in `iridium-json-avaje`).
- **`iridiumExtension { ... }`**: `requires` (`requires.add("<slot>")`), `processors`, `mirrorProcessor` (defaults to **`true`**), `runtime` (defaults to `true`).
  - **Pitfall:** Extra APT dependencies required by consuming apps (e.g., `org.babyfish.jimmer:jimmer-apt`) **must** be added via `processors.add("group:artifact")`. A plain `annotationProcessor(...)` dependency inside the extension is invisible to the app plugin.
- Both author plugins automatically add `api` (`iridium-platform`, `iridium-core`, `iridium-event`, `iridium-config`, `iridium-log`, plus slot-specific module: `iridium-web`, `iridium-serialization`, `iridium-ws`), `compileOnly` (`iridium-codegen`), and `annotationProcessor` (`iridium-platform`, `iridium-codegen`, `iridium-core`, `iridium-event`, `iridium-config`, plus the slot-specific module).
- **Framework modules:** Modules under `core/iridium-framework/*` that define `@Component` or `@ConfigurationProperties` must explicitly add `annotationProcessor(project(":iridium-core"))` and `annotationProcessor(project(":iridium-config"))` alongside `annotationProcessor(project(":iridium-codegen"))` so `BeanRegistrarGenerated` is emitted.
- **Never hand-edit** `META-INF/iridium/component.properties` or `extension.properties`; `generateIridiumDescriptor` generates them into `build/generated/iridium-descriptor`.

## Scaffolding Commands

Run from workspace root ([Makefile](../../../Makefile) wraps [scripts/new-project.sh](../../../scripts/new-project.sh)):

```bash
make new-component NAME=iridium-web-jetty SLOT=web-server
make new-extension NAME=iridium-metrics
make new-demo NAME=iridium-demo-shop
make new-template NAME=iridium-custom-template BASE=extension   # extension|component|project
make new-devtool NAME=iridium-my-tool
```

- Names must match `^[a-z0-9][a-z0-9-]*$`.
- The script copies the template, initializes a git repo on `main`, and registers `includeBuild(...)` in root `settings.gradle.kts` (or `include(...)` in `core/iridium-devtools/settings.gradle.kts`).

### Post-Scaffold Registration Checklist (manual)

`new-project.sh` does **not** perform these steps:

1. Add the new path in dependency order to `PROJECTS` in [Makefile](../../../Makefile).
2. Add the version and library alias in `core/iridium-gradle/gradle/libs.versions.toml` and constraint in `core/iridium-gradle/iridium-platform/build.gradle.kts` (and `core/iridium-framework/iridium-bom/build.gradle.kts` if it is a framework module).
3. Register the submodule in [.gitmodules](../../../.gitmodules) after creating and pushing the remote repo.
4. Update `core/iridium-gradle/iridium-gradle-plugin/src/main/kotlin/cc/asylum/iridium/gradle/resolve/Defaults.kt` **only** if replacing a default slot provider.

## DI, Configuration & Transport-Agnostic Design

- **Use `@ConfigurationProperties` + constructor DI:** Bind settings into `@ConfigurationProperties("iridium.<area>")` records with `@Default`, `@Nullable`, and compact-constructor invariants (e.g., clamping minimums like `maxFrameSize = Math.max(MIN_MAX_FRAME_SIZE, maxFrameSize)`). Inject those records through `@Component` constructors.
- **No manual config lookups:** Do **not** call `ConfigLookup` or `Config.*` manually in components, extensions, or framework modules that depend on `iridium-config`. `ConfigLookup` is strictly an internal bridge for low-level modules that intentionally cannot depend on `iridium-config`.
- **No static config-passing helpers or null fallbacks:** Do **not** write helpers like `Helper.resolve(arg, config)` or `Support.maxFrameLength(config)`, and do **not** spam `config == null ? defaults() : config`. Turn config-dependent logic into `@Component` collaborators with constructor DI and keep invariants inside the config record itself.
- **Transport-agnostic boundary:** Put shared config records (e.g., `WebSocketConfig`), value types (`WebSocketTargetEndpoint`), resolvers (`@Component WebSocketEndpointResolver`), and `ApplicationLifecycle` implementations (`@Component WebSocketServerLifecycle`) in the framework module so backend components stay thin and transport-specific.
- **Pure `@Component` DI vs `ServiceLoader`:** Prefer annotating component implementations and `ApplicationLifecycle` participants directly with `@Component` and a single DI constructor. `BeanPool` resolves cross-module dependencies lazily in any order, and `WebServer.find()`, `WebSocketServer.find()`, `WebSocket.find()`, and `Iridium.discoverLifecycles()` all resolve from `BeanPool` first.
  - **Pitfall:** Never list a `@Component` class without a public no-arg constructor in `META-INF/services/*` — `ServiceLoader` will throw `ServiceConfigurationError`. Only use a `@Component` `@Bean` factory + `META-INF/services/*` when standalone `ServiceLoader` usage outside `BeanPool` is explicitly required.

## Framework Invariants & Conventions

- **`@Internal` visibility fence:** `InternalUsageProcessor` warns on references to `@Internal` types (e.g., `Router`, `WebRegistrar`, `WebServer`) from packages outside `cc.asylum.iridium.*`. Keep internal integration classes under `cc.asylum.iridium.*`.
- **Service contracts:** Keep contract interface names unchanged. Prefer `@Component` + `BeanPool` resolution for runtime components and `ApplicationLifecycle` participants; reserve `@ServiceProvider` / `META-INF/services/<contract>` for true `ServiceLoader` SPIs (annotation processors, contributors, or explicit standalone fallbacks).
- **Formatting (`.editorconfig`):** UTF-8, LF line endings, 2-space indent for `*.java`, max line length 160.
- **Error handling:** Return `Result<T, E>` (`Ok`/`Err`/`Unit`) for expected caller-handled failures (e.g., config parsing, full event queue). Throw exceptions for programming errors and unrecoverable startup failures.
- **ArchUnit:** Add an `ArchitectureTest` in `src/test/java/...` following `core/iridium-framework/iridium-core/src/test/java/cc/asylum/iridium/core/ArchitectureTest.java` (forbidding `org.junit..` / `org.mockito..` in production code plus any module-specific boundaries).

## Verification

1. Build and test the new module: `(cd <path> && ./gradlew build)`.
2. Inspect the generated descriptor in `<path>/build/generated/iridium-descriptor/META-INF/iridium/`.
3. Publish locally: `make publish-<path>` (and `make publish-core/iridium-gradle` if catalog/platform changed).
4. Verify from a consuming app (`./gradlew iridiumInfo test`) that the component slot or extension and its processors resolve cleanly.
