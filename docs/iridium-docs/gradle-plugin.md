# Gradle plugin

The `iridium-gradle` repository publishes the Gradle plugin that wires an Iridium application at build time, plus two author plugins for components and extensions. Wiring is compile-time: components fill framework slots first, then extensions are applied. Nothing is selected from the classpath at runtime.

## Applying the plugin

```kotlin
plugins {
    id("io.iridium4j") version "27.0.0"
}
```

- Plugin id: `io.iridium4j`, implementation class `io.iridium4j.gradle.IridiumPlugin`.
- Group `io.iridium4j`, version `27.0.0` unless `releaseVersion` is set.
- Package: `io.iridium4j.gradle`.

The plugin applies `java`, `application`, and `com.gradleup.shadow`. It sets a Java 25 toolchain, adds `-parameters` to every `JavaCompile`, and configures the repositories Maven Central and `https://maven.iridium4j.io/releases`.

## Entry point and server settings

If the application plugin has no `mainClass`, the plugin sets it to `io.iridium4j.Main`, so no bootstrap class is required. Override `mainClass` to use a different entry point.

The bundled `Main` reads:

| Key | Default |
|---|---|
| `iridium.server.host` | `0.0.0.0` |
| `iridium.server.port` | `8080` |

Both are ordinary configuration keys, for example in `application.yml`.

## Dependency wiring

Use `implementation` for code that must be on the runtime classpath and `annotationProcessor` for processors that run only during compilation. Generated sources are compiled into the application; the processors themselves are not packaged.

The app plugin always adds the framework at `iridium.version` (a project property, default `27.0.0`):

| Configuration | Dependency |
|---|---|
| `implementation` and `annotationProcessor` | platform `io.iridium4j:iridium-bom:<version>` |
| `implementation` | `io.iridium4j:iridium` |
| `compileOnly`, `annotationProcessor`, `testCompileOnly`, `testAnnotationProcessor` | `org.projectlombok:lombok` (compile-time only; never packaged into the runtime JAR) |
| `annotationProcessor` | `iridium-codegen`, `iridium-core`, `iridium-web`, `iridium-config`, `iridium-serialization`, `iridium-ws` |

The `io.iridium4j:iridium` aggregator exposes `iridium-web`, `iridium-serialization`, `iridium-log`, `iridium-codegen`, and `iridium-config`. It does not include `iridium-event`; add `io.iridium4j:iridium-event` to `implementation` if the application publishes or subscribes to events.

After evaluation, the plugin resolves the component/extension set and adds the chosen coordinates:

- A component with `runtime = true` that the build did not already declare is added to `implementation`.
- A component or extension with `mirrorProcessor = true` is mirrored onto `annotationProcessor`.
- Each descriptor's `processors` entries are added to `annotationProcessor`.

`Discovery` reads `META-INF/iridium/component.properties` and `META-INF/iridium/extension.properties` from the declared modules and from their JARs. `Resolver` merges declared descriptors with the defaults, and `Wiring` applies the result.

### Default slots

When nothing else is declared, these components fill the framework slots:

| Slot | Default component | Processor mirroring |
|---|---|---|
| `web-server` | `io.iridium4j:iridium-web-undertow` | no |
| `json` | `io.iridium4j:iridium-json-avaje` | yes; adds `io.avaje:avaje-jsonb-generator` |
| `xml` | `io.iridium4j:iridium-xml-jackson` | yes |

A declared component that provides the same slot replaces the default. Two declared providers of one slot fail the build:

```text
iridium components <a> and <b> both provide '<slot>'
```

Extensions do not occupy slots. They are always added alongside components.

## Components

A component fills one framework slot. Apply `io.iridium4j.component` in a normal Java project:

```kotlin
plugins {
    id("io.iridium4j.component")
}

iridiumComponent {
    provides.set("web-server")
}
```

Known slots are `web-server`, `json`, and `xml`. The plugin writes `META-INF/iridium/component.properties` into the JAR. An application that depends on the module replaces the default for that slot.

## Extensions

An extension is an optional module that adds behavior without replacing a slot. Apply `io.iridium4j.extension`:

```kotlin
plugins {
    id("io.iridium4j.extension")
}

iridiumExtension {
    processors.add("org.babyfish.jimmer:jimmer-apt")
}
```

The descriptor is `META-INF/iridium/extension.properties`. The app plugin mirrors the extension onto `annotationProcessor` because `mirrorProcessor` defaults to `true` for extensions. Applications opt in with a normal dependency:

```kotlin
dependencies {
    implementation("io.iridium4j:iridium-openapi")
}
```

`iridium-data-jimmer` is the reference example: it adds `org.babyfish.jimmer:jimmer-apt` through `iridiumExtension.processors`.

### Author specification

Both author plugins expose an extension object with the same fields:

| Field | Meaning |
|---|---|
| `provides` | Slot id; components only. |
| `processors` | Extra annotation-processor coordinates. |
| `mirrorProcessor` | Mirror the module itself onto `annotationProcessor`; defaults to `true` for extensions, `false` for components. |
| `runtime` | Add the module at runtime; defaults to `true`. |

The author plugin applies `java-library` and `maven-publish`, sets group `io.iridium4j`, version from `releaseVersion` or `27.0.0`, uses Java 25, UTF-8, `-parameters`, and a sources JAR. It adds Lombok `1.18.48` to compile and test processor paths.

For framework dependencies, an author module gets:

- `api`: the BOM, `iridium-core`, `iridium-config`, `iridium-log`, and a framework module chosen by `provides` — `iridium-web` for `web-server`, `iridium-serialization` for `json`/`xml`, otherwise `iridium-core`.
- `compileOnly` and `annotationProcessor`: `iridium-codegen`.
- `annotationProcessor`: `iridium-core`, the chosen framework module, and `iridium-config`.

`generateIridiumDescriptor` writes the descriptor into `build/generated/iridium-descriptor`, which is added as a resources source directory. The application plugin reads it back from the JAR at configuration time.

## Fat JAR and run tasks

The `jar` task is disabled. The artifact is the Shadow fat JAR:

- `shadowJar` has an empty classifier, duplicate strategy `INCLUDE`, and calls `mergeServiceFiles()`.
- `mergeServiceFiles()` is required: generated `META-INF/services` entries from multiple JARs must survive into the fat JAR, or startup loads only one registrar.
- `startScripts` depends on `shadowJar` and uses it as the classpath.

Build and run:

```bash
./gradlew shadowJar
./gradlew run
```

## Publishing

The author plugin creates a `maven` publication from the Java component and configures a Nexus repository:

- Releases: `https://nexus.int.yyuh.de/repository/maven-releases`
- Snapshots (version ending in `-SNAPSHOT`): `https://nexus.int.yyuh.de/repository/maven-snapshots`
- Credentials: Gradle `PasswordCredentials`.

The component and extension templates replace that repository with a `nexusDeploy` target and read `nexusUsername` and `nexusPassword` from Gradle properties. Artifact coordinates are `io.iridium4j:<project-name>:<version>`.

The Gradle plugin itself is published separately from the framework. An application using `id("io.iridium4j") version "27.0.0"` consumes the published plugin, not this checkout, unless plugin management includes the build.

## See also

- [Code generation](codegen.md)
- [Templates](templates.md)
- [Data (Jimmer)](data.md)
- [Getting started](getting-started.md)
- [Architecture](architecture.md)
- [Modules](reference/modules.md)
