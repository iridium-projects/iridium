# Getting started

This page creates a minimal Iridium application with the Gradle plugin, serves
one JSON endpoint, reads a configuration value, and runs it.

## Requirements

- Java 25
- Gradle 9

## Create the project

Apply the app plugin. It applies `java`, `application`, and the Shadow plugin,
sets the Java toolchain to 25, adds `-parameters`, and wires the framework and
its annotation processors.

```kotlin
plugins {
    id("cc.asylum.iridium") version "27.0.0"
}

group = "com.example"
version = "27.0.0"

repositories {
    mavenCentral()
}
```

The plugin puts the aggregate `cc.asylum:iridium` on the implementation
classpath and the processors (`iridium-codegen`, `iridium-core`, `iridium-web`,
`iridium-config`, `iridium-serialization`, `iridium-ws`) on the annotation
processor path. It adds the default components Undertow, Avaje JSON, and Jackson
XML unless you declare a replacement.

## Entry point

The default `application.mainClass` is `cc.asylum.iridium.Main`. You do not
write a bootstrap class. `Main` calls `new cc.asylum.iridium.Iridium(args).run()`,
which prepares configuration, prints the banner, builds the bean pool, starts
discovered `ApplicationLifecycle` participants (such as `WebServerLifecycle` and
`EventBusLifecycle`), and blocks until the JVM shuts down while any participant
requests keep-alive.

Override `mainClass` only if you want a different entry point:

```kotlin
application {
    mainClass.set("com.example.App")
}
```

## Configure the server

Create `src/main/resources/application.yml`:

```yaml
iridium:
  server:
    host: 0.0.0.0
    port: 8080
```

Both keys are optional. The defaults are `0.0.0.0` and `8080`. Configuration is
also read from command-line arguments, environment variables, and system
properties; those layers win over files.

## Write a controller

A controller is a `@Component`-like bean. `@RestController` carries `@Register`,
and its `value()` is the route prefix for every method.

```java
package com.example;

import cc.asylum.iridium.web.controller.RestController;
import cc.asylum.iridium.web.controller.mapping.GET;
import cc.asylum.iridium.web.controller.parameter.RequestParam;
import cc.asylum.iridium.web.response.Response;

@RestController("/api")
public final class HelloController {

    @GET("/hello")
    public Response<String> hello(
        @RequestParam(defaultValue = "world") final String name) {
        return Response.ok("Hello, " + name + "!");
    }
}
```

A controller needs exactly one constructor. Parameters are resolved from the
bean pool or from request bindings.

## Read configuration

Use `@Value` on a constructor parameter with a `${key}` or `${key:default}`
placeholder:

```java
package com.example;

import cc.asylum.iridium.config.Value;
import cc.asylum.iridium.core.component.Component;

@Component
public final class GreetingService {

    private final String prefix;

    public GreetingService(
        final @Value("${greeting.prefix:Hello}") String prefix) {
        this.prefix = prefix;
    }

    public String greet(final String name) {
        return prefix + ", " + name + "!";
    }
}
```

For a group of keys, bind a record with `@ConfigurationProperties`. The prefix
is prepended to each component name, and `@Default` supplies a fallback.

```java
package com.example;

import cc.asylum.iridium.config.ConfigurationProperties;
import cc.asylum.iridium.config.Default;

@ConfigurationProperties("greeting")
public record GreetingConfig(String prefix, @Default("!") String suffix) {
}
```

```yaml
greeting:
  prefix: Hello
  suffix: "!"
```

Inject the properties type as a constructor parameter of any bean. The processor
writes the reads; no runtime binding step is needed.

Wire the service into the controller:

```java
@RestController("/api")
public final class HelloController {

    private final GreetingService greetings;

    public HelloController(final GreetingService greetings) {
        this.greetings = greetings;
    }

    @GET("/hello")
    public Response<String> hello(
        @RequestParam(defaultValue = "world") final String name) {
        return Response.ok(greetings.greet(name));
    }
}
```

## Run

```bash
./gradlew run
```

Then request the endpoint:

```bash
curl "http://localhost:8080/api/hello?name=Iridium"
```

The plugin also produces a fat JAR through the Shadow plugin. For a deployable
artifact:

```bash
./gradlew shadowJar
java -jar build/libs/<name>.jar
```

## Next steps

- [Dependency injection](core/dependency-injection.md)
- [Configuration](core/configuration.md)
- [Routing](web/routing.md)
- [Architecture](architecture.md)

## See also

- [Architecture](architecture.md)
- [Gradle plugin](gradle-plugin.md)
- [Configuration](core/configuration.md)
- [Routing](web/routing.md)
- [Module reference](reference/modules.md)
