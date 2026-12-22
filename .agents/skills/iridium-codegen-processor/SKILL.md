---
name: iridium-codegen-processor
description: >-
  Authors and modifies Iridium compile-time annotation processors,
  BeanContributor implementations, ArgumentBinder implementations,
  BeanGenerationListener hooks, generated Registrars, and Forgery source
  generators. Use when working in iridium-codegen, module processors,
  core/iridium-devtools generators, or components/extensions that emit Java or
  META-INF/services files.
---

# Iridium Codegen & Annotation Processors

Iridium performs DI, routing, validation, serialization, config, event, and
WebSocket wiring at compile time with zero runtime reflection or classpath
scanning.

## Core Rules

1. **Extend `cc.asylum.iridium.codegen.Processor`**:
   - Override `getSupportedAnnotationTypes()`, `process(Processing)` (normal
     rounds), and optionally `finish(Processing)` (final round).
   - `Processor.process(Set, RoundEnvironment)` is `final` and always returns
     `false` so downstream processors still see annotations.
   - `getSupportedSourceVersion()` returns `SourceVersion.latestSupported()`.
2. **Mark all generated types `public final` + `@Generated`**:
   - `SourceWriter.generatedClass(...)` applies `public_().final_()` and
     `@Generated(author = "Iridium")`.
   - This is required so `InternalUsageProcessor` skips generated code during
     its `@Internal` usage check.

## Service Registration (`@ServiceProvider`)

Use `cc.asylum.iridium.codegen.ServiceProvider` — **NOT** `@Service` (older
docs still mention `@Service`, which no longer exists):

```java
@ServiceProvider(isolating = false, before = BeanContributor.class)
public final class MyContributor implements BeanContributor { ... }
```

| Member | Default | Purpose |
| --- | --- | --- |
| `value()` | `{}` | Explicit service contract(s). When empty, `ServiceProcessor` infers interfaces/superclasses (stopping at `Object` and `Processor`) and adds `javax.annotation.processing.Processor` for processors. |
| `before()` | `{}` | Dependency hint read by `BeanProcessor` when ordering `BeanContributor`s. |
| `after()` | `{}` | Dependency hint read by `BeanProcessor` when ordering `BeanContributor`s. |
| `isolating()` | `false` | Writes `ISOLATING` (`true`) or `AGGREGATING` (`false`) to `META-INF/gradle/incremental.annotation.processors`. |

**Pitfall:** `ServiceProcessor` explicitly skips any class whose qualified
name starts with `cc.asylum.iridium.codegen.`. Place processors and
contributors in another package (e.g., `cc.asylum.iridium.<module>.processor`).

## Bean Stereotypes & Contributor SPIs

- **`@Register(suffix = "", inherited = false)`**: Meta-annotation on stereotype
  annotations (`@Component`, `@RestController`, `@WSController`, `@HttpClient`).
  - Non-empty `suffix` registers `new <Type><suffix>()`.
  - `inherited = true` automatically registers concrete classes implementing an
    annotated interface or extending an annotated superclass (used by generated
    OpenAPI `*Api` interfaces).
- **`BeanContributor`**: Discovered via `ServiceLoader` by `BeanProcessor`.
  - Ordering uses `@ServiceProvider.before` / `after` as one dependency set.
  - Use `before = BeanContributor.class` to claim names before ordinary
    `@Register` beans (e.g., factory/event-bus contributors). Post-component
    contributors (e.g., wiring listeners/registrations that depend on component
    beans) run after.
- **`BeanRegistration`**: Context passed to `contribute(BeanRegistration)`:
  - Prefer `register(...)` / `registerClaimed(...)` (emits lazy
    `pool.register(name, Type.class, () -> factory)` and records `BeanMetadata`
    for `iridium-bean-graph`) over raw `put(...)`.
  - `args(executable)` runs `ArgumentBinder`s first, then maps `List<T>` to
    `pool.all(T.class)`, `Optional<T>` to `pool.find(T.class)`, and everything
    else to `pool.get(T.class)`.
  - `construct(type)` enforces the single-constructor rule and reports
    `type must have exactly one constructor` otherwise.
  - `requireOwner(method, annotationName)` validates that a method-level
    annotation resides on a registered bean whose name is already claimed.
  - `onReady(expr)` emits `pool.onReady(() -> expr)` and records a ready hook.
- **`ArgumentBinder`**: `Optional<Expr> bind(VariableElement, Processing)`,
  loaded via `ServiceLoader`; first present result wins.
- **`BeanGenerationListener`**: `void onGenerated(BeanGenerationContext)`,
  notified via `ServiceLoader` after `BeanProcessor` writes a registrar (used
  by `iridium-bean-graph` without adding runtime dependencies).

## Writing Sources & Service Files

See [codegen-and-forgery-api.md](./references/codegen-and-forgery-api.md) for
the full helper and Forgery API cheatsheet.

- Inside annotation processors: use `SourceWriter`, `Registrar`, `Body`,
  `Blocks`, `Exprs`, `Types`, `Names`, `Elements.generatedPackage`, `Mirrors`,
  and `Diagnostics`.
- Inside standalone code generators (such as `iridium-openapi-generator`): use
  `Forgery.file(...)` and `JodistBackend` directly.

## Gradle Wiring & Testing

- In `build.gradle.kts` of a module implementing a processor (inside
  `iridium-framework`):
  ```kotlin
  compileOnly(project(":iridium-codegen"))
  annotationProcessor(project(":iridium-codegen"))
  testImplementation(project(":iridium-codegen"))
  ```
  Outside `iridium-framework`, replace `project(":iridium-codegen")` with
  `iridiumLibs.iridium.codegen` (author plugins already add `compileOnly` and
  `annotationProcessor` for you).
- **ArchUnit boundary:** `iridium-codegen` MUST NOT depend on runtime modules
  (`cc.asylum.iridium.{core,web,config,log}..`), enforced by
  `core/iridium-framework/iridium-codegen/src/test/java/cc/asylum/iridium/codegen/ArchitectureTest.java`.
- **Unit testing pattern:** Mock `ProcessingEnvironment`, `Filer` (capturing
  Java output into a `StringWriter`), `Elements`, `Types`, and
  `RoundEnvironment`, using `cc.asylum.iridium.core.processor.Mirrors` helpers
  (see `core/iridium-framework/iridium-core/src/test/java/cc/asylum/iridium/core/processor/bean/BeanProcessorTest.java`).

## Verification

1. Run processor & codegen tests:
   `(cd core/iridium-framework && ./gradlew :iridium-codegen:test :iridium-core:test)`
   (plus the specific module you edited).
2. Inspect emitted files after compiling a consumer:
   - `build/generated/sources/annotationProcessor/java/main/`
   - `build/classes/java/main/META-INF/services/`
   - `build/classes/java/main/META-INF/gradle/incremental.annotation.processors`
3. Verify the class uses `@ServiceProvider` (not `@Service`) and is not inside
   package `cc.asylum.iridium.codegen.*`.
