# Templates

`iridium-component-template` and `iridium-extension-template` are copy-this projects for the two authoring models. Each demonstrates one Gradle author plugin, one descriptor, and one class you replace. Both use plugin catalog version `27.0.0` and the `iridium.settings` plugin `27.0.0`.

## Which template to use

| Use | Template | Plugin | Meaning |
|---|---|---|---|
| Fill a framework slot | component | `iridium.component` | Replaces the default web server, JSON codec, or XML codec |
| Add optional behavior | extension | `iridium.extension` | Adds routes, beans, or processors without occupying a slot |

A component changes what the framework uses for a slot. An extension adds to an application that opts in. An extension never replaces Undertow or the JSON generator; if you need both a slot and optional behavior, use two artifacts.

## Component template

### What it demonstrates

`iridium-component-template` applies `iridium.component` and declares the `web-server` slot:

```kotlin
plugins {
    id("iridium.component")
}

iridiumComponent {
    provides.set("web-server")
}
```

`TemplateWebServer` is an `@Internal` implementation of `cc.asylum.iridium.web.webserver.WebServer`:

- `start(port, host)` loads `Router` on first use.
- `registerRoutes()` reloads the router.
- `exchange(...)` throws `UnsupportedOperationException`; it is a placeholder so the module compiles.

The service file `src/main/resources/META-INF/services/cc.asylum.iridium.web.webserver.WebServer` names the class. The plugin generates `META-INF/iridium/component.properties` in the JAR. An application that depends on the module replaces the default provider for `web-server`.

### Layout

```text
iridium-component-template/
├── build.gradle.kts
├── settings.gradle.kts
├── gradle/libs.versions.toml
├── gradle.properties
└── src/main/
    ├── java/cc/asylum/iridium/component/TemplateWebServer.java
    └── resources/META-INF/services/cc.asylum.iridium.web.webserver.WebServer
```

### Starting a component

1. Copy the repository and rename `rootProject.name` and the Java package. The artifact name is the project name; the group is set to `cc.asylum` by the author plugin.
2. Replace `TemplateWebServer` with the real implementation. Keep the service interface name unchanged; it is the contract `ServiceLoader` looks up.
3. Keep `provides` as `web-server`, or change it to `json` or `xml` if you are filling a different slot.
4. Build and publish:

   ```bash
   ./gradlew build
   ./gradlew publish
   ```

5. An application opts in with a normal dependency. The app plugin reads the descriptor and replaces the slot default:

   ```kotlin
   dependencies {
       implementation("cc.asylum:iridium-component-template:27.0.0")
   }
   ```

Two declared providers of the same slot fail the application build with `iridium components <a> and <b> both provide '<slot>'`.

## Extension template

### What it demonstrates

`iridium-extension-template` applies `iridium.extension` and adds no slot:

```kotlin
plugins {
    id("iridium.extension")
}
```

`TemplateWebRegistrar` is an `@Internal` implementation of `cc.asylum.iridium.web.webserver.WebRegistrar`:

```java
@Override
public void register(final Router router) {
  router.register("GET", "/extension", request -> Response.ok("iridium-extension-template"));
}
```

The service file is `src/main/resources/META-INF/services/cc.asylum.iridium.web.webserver.WebRegistrar`. `Router.load()` discovers it, so the route proves the generated service entry is on the classpath. Delete the route when you copy the project.

Because `mirrorProcessor` defaults to `true` for extensions, an application that depends on this module also gets the module on `annotationProcessor`. Extra processors are opt-in:

```kotlin
iridiumExtension {
    processors.add("org.babyfish.jimmer:jimmer-apt")
}
```

The data module is the real example of that line; this template adds none.

### Layout

```text
iridium-extension-template/
├── build.gradle.kts
├── settings.gradle.kts
├── gradle/libs.versions.toml
├── gradle.properties
└── src/main/
    ├── java/cc/asylum/iridium/extension/TemplateWebRegistrar.java
    └── resources/META-INF/services/cc.asylum.iridium.web.webserver.WebRegistrar
```

### Starting an extension

1. Copy the repository and rename `rootProject.name` and the Java package.
2. Delete the demo `GET /extension` route and add your routes, beans, or processor integration.
3. Add extra annotation processors under `iridiumExtension.processors`; the descriptor carries them to the application build.
4. Build and publish:

   ```bash
   ./gradlew build
   ./gradlew publish
   ```

5. An application opts in with a normal dependency:

   ```kotlin
   dependencies {
       implementation("cc.asylum:iridium-extension-template:27.0.0")
   }
   ```

The app plugin reads `META-INF/iridium/extension.properties`, adds the module at runtime, and mirrors it onto `annotationProcessor`.

## Conventions

- Both templates apply an author plugin, not the application plugin. They are libraries; the application applies `cc.asylum.iridium`.
- Leave the service interface name alone. `WebServer` and `WebRegistrar` are the contracts `ServiceLoader` looks up; rename the implementation, not the interface.
- If a class references an `@Internal` type such as `Router` or `WebRegistrar`, keep it under `cc.asylum.iridium`. Moving it to `com.example` fails compilation.
- Components set `provides`; extensions do not. Do not overload `provides` to mean "optional".
- The descriptor is generated into `build/generated/iridium-descriptor`; do not hand-edit it.
- Extra processors belong in `iridiumExtension.processors` so the descriptor mirrors them. A one-off `annotationProcessor` dependency is invisible to the application plugin.
- Publishing targets Nexus releases or snapshots with `PasswordCredentials`. The templates override the repository with a `nexusDeploy` target and read `nexusUsername` / `nexusPassword` from Gradle properties.

## Running the result

An application that applies the Iridium plugin uses the default `mainClass` and reads host and port from `iridium.server.host` and `iridium.server.port`:

```bash
./gradlew run
```

At startup, `ServiceLoader` loads the component or extension service files and `Router.load()` calls every registered `WebRegistrar`. No component or extension is selected by class name at runtime; the build decided which JARs are present.

## See also

- [Gradle plugin](gradle-plugin.md)
- [Code generation](codegen.md)
- [Data (Jimmer)](data.md)
- [Web server](web/webserver.md)
- [Web routing](web/routing.md)
- [Modules](reference/modules.md)
