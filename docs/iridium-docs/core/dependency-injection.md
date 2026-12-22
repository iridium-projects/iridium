# Dependency Injection

Iridium wires objects at compile time. You annotate a type or a factory method; an annotation processor writes a registrar; at startup `BeanPool` loads every registrar and asks it to populate one process-wide pool. There is no runtime classpath scanning, no request scope, and no qualifier.

## Marking a type

`@Component` (`cc.asylum.iridium.core.component.Component`) is a type annotation with no members. It is itself meta-annotated with `@Register`, so the bean processor treats every `@Component` type as a bean.

```java
@Component
public final class Greeter {
  private final Clock clock;

  public Greeter(final Clock clock) {
    this.clock = clock;
  }
}
```

The bean name is the decapitalized simple name: `Greeter` becomes `greeter`. A component must have exactly one constructor; the processor reports `type must have exactly one constructor` otherwise. Each constructor parameter is resolved from the pool by type, unless an `ArgumentBinder` handles it (for example `@Value`). A duplicate bean name is a compile error: `duplicate bean name 'greeter'`.

## `@Register` and generated registrars

`@Register` (`cc.asylum.iridium.codegen.Register`) is a meta-annotation for annotations whose usages become beans. `@Component` uses the default empty suffix, so the annotated type is constructed directly. A custom annotation can set a suffix:

```java
@Register(suffix = "Client")
public @interface MyClient {
}
```

For a type `app.Foo`, a non-empty suffix constructs `app.FooClient` and does not inspect the annotated type's constructor. Suffixed beans are registered after ordinary constructed types.

`BeanProcessor` supports every annotation (`"*"`). It writes `BeanRegistrarGenerated` implementing `BeanRegistrar`, with a `register(BeanPool pool)` method, into `<common package>.gen` (or `cc.asylum.iridium.gen` when the roots share no package). It also writes the service entry:

```text
META-INF/services/cc.asylum.iridium.core.bean.BeanRegistrar
```

If there is nothing to register, no file is written. A generated registrar looks like this:

```java
public final class BeanRegistrarGenerated implements BeanRegistrar {
  @Override
  public void register(final BeanPool pool) {
    pool.put("clock", new SystemClock());
    pool.put("greeter", new Greeter(pool.get(Clock.class)));
  }
}
```

Framework modules extend generation through `BeanContributor` services. `BeanProcessor` sorts contributors using the `@Service(before = ...)` and `@Service(after = ...)` edges. Contributors whose `@Service` metadata names `BeanContributor` are applied before ordinary component construction; `FactoryContributor` does this with `before = BeanContributor.class`. Contributors without that edge run after.

## Factory methods

`@Bean` (`cc.asylum.iridium.core.bean.Bean`) marks a factory method. Retention is `SOURCE`; the method name becomes the bean name.

```java
@Component
public final class Clients {
  @Bean
  public Clock clock() {
    return new SystemClock();
  }
}
```

`FactoryContributor` emits `pool.get(Clients.class).clock(...)`. The method must be declared on a `@Register` type or compilation fails with `@Bean methods must be declared on a @Register type`. Factory methods claim the method name; they do not claim the enclosing bean name, so the owner must be registered separately. Method parameters use the same argument binding as constructors.

## BeanPool lifecycle

`BeanPool` (`cc.asylum.iridium.core.bean.BeanPool`) is a process-wide singleton. It is marked `@Internal`; application code normally receives dependencies through constructor injection instead of calling the pool.

`BeanPool.initialize()`:

1. Clears names and the type cache.
2. Loads every `BeanRegistrar` with `ServiceLoader`.
3. Calls `register(pool)` on each registrar.

It returns `void`. A registrar failure propagates as a runtime exception; it is not wrapped in a `Result`.

| Call | Result |
| --- | --- |
| `put(name, bean)` | Replaces any entry with that name and clears the type cache. |
| `get(String name)` | The bean, or `null` if the name is absent. |
| `get(Class<T> type)` | The single bean assignable to `type` (`isInstance`), cached by type. |
| `get(Class<T>)` with no match | `IllegalStateException`: `No Bean found for type <binary name>` |
| `get(Class<T>)` with several matches | `IllegalStateException`: `Expected a single bean of type '<name>' but found N beans`; the ambiguity is cached. |
| `all(Class<T> type)` | An immutable list of every assignable bean, in registration order; empty if none. |

`iridium.reload()` re-runs `BeanPool.initialize()`, re-registers the `Iridium` instance, and invokes `reload()` on active (or discovered) `ApplicationLifecycle` participants (`ValidationLifecycle` resets and reinitializes validation, then `WebServerLifecycle` reloads routes). There is no request scope and no prototype scope.

## Bean ordering

Two different orders exist:

- `BeanOrder` orders constructed `@Register` types so a constructor parameter type that is also a bean in the same round is registered first. Matching is exact type equality. Cycles are not an error; the remaining types are appended in encounter order. Suffixed types are not part of this sort and follow the constructed types.
- Contributor order is controlled by `@Service`. `FactoryContributor` is declared `@Service(before = BeanContributor.class)`, so its registrations are contributed before ordinary components. `ShutdownContributor` has no `before` or `after` edge, so it runs after component names are claimed and can attach a hook to an existing bean.

At runtime, `get(Class)` uses `isInstance`, so a subclass matches a supertype lookup; the compile-time dependency order uses exact types only.

## Injection model

- Constructor injection only. Annotate the type with `@Component`; parameters are resolved by type.
- No scopes, no prototypes, no qualifiers, and no lazy proxies.
- No injection by parameter name. Use an `ArgumentBinder` such as `@Value` for configuration values.
- If two beans share a type, `get(Class)` fails on purpose. Use `all(Class)` or a name through the pool.
- `@ConfigurationProperties` types and the event bus are also beans, contributed by their modules.

## `@Internal`

`@Internal` (`cc.asylum.iridium.core.annotation.Internal`) marks framework types that are not public API. The processor `InternalUsageProcessor` scans compilation roots outside the framework and emits a warning for each referenced internal type: `Usage of internal type '<name>' may change or be removed without notice.` It is a warning, not an error, and has no runtime effect. `BeanPool`, `BeanRegistrar`, and `ConfigInitializer` are internal.

## Startup order

`new cc.asylum.iridium.Iridium(args).run()` is the application entry point (implementing `AutoCloseable` with `start()`, `reload()`, `stop()`, and `awaitShutdown()`). It performs the following in order:

1. Loads discovered `ConfigInitializer` services and calls `prepare(args)`; `IridiumConfigInitializer` forwards this to `Config.prepare`.
2. Prints the banner.
3. Calls `BeanPool.initialize()`, which runs the generated registrars.
4. Discovers `ApplicationLifecycle` participants from `BeanPool` and `ServiceLoader` (deduplicated by concrete class, bean pool winning) and sorts them by ascending `priority()`.
5. Calls `start()` on each participant (rolling back already-started participants in reverse order if startup fails). By default, `WebServerLifecycle` (priority `0`) reads `iridium.server.host`/`iridium.server.port` via `ConfigLookup`, starts the discovered `WebServer`, and registers routes; `EventBusLifecycle` (priority `100`) then publishes `StartupEvent`.
6. Registers a JVM shutdown hook named `iridium-shutdown` that stops started participants in reverse priority order.
7. Blocks on a shutdown latch if any started participant returns `keepAlive() == true`.

Startup failures are not converted to `Result`; they propagate out of `start()` / `run()`. The Gradle launcher `cc.asylum.iridium.Main` simply delegates to `new Iridium(args).run()`.

## See also

- [Result](result.md)
- [Configuration](configuration.md)
- [Shutdown](shutdown.md)
- [Events](events.md)
- [Architecture](../architecture.md)
- [Code generation](../codegen.md)
