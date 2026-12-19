# Code generation

`iridium-codegen` is the compile-time toolkit shared by Iridium annotation processors. It supplies a processor base class, source and service-file writers, the `@Service`/`@Register`/`@Generated` annotations, and the bean-registration helpers that modules use to extend generated wiring. It is not a runtime library.

## Dependency and module

- Coordinates: `cc.asylum:iridium-codegen`, version `27.0.0` unless overridden.
- Package root: `cc.asylum.iridium.codegen`.
- It depends on `cc.asylum:forgery-jodist` (which re-exports `forgery-api`), so the Forgery source model is available to processor authors.
- Author plugins add it as `compileOnly` and `annotationProcessor`; the application plugin adds it on `annotationProcessor` only. Application code should not depend on it.

## Processor base

`Processor` extends `javax.annotation.processing.AbstractProcessor` and captures `elements`, `types`, `filer`, and `messager` as protected fields.

- `process(Set<TypeElement>, RoundEnvironment)` is `final`. It builds a `Processing` and dispatches.
- On normal rounds it calls the abstract `process(Processing)`.
- On the final round it calls `finish(Processing)`, which is empty unless overridden.
- It always returns `false`, so later processors still see the annotations.
- `getSupportedSourceVersion()` returns `SourceVersion.latestSupported()`.

`Processing` is an immutable record of `types`, `elements`, `messager`, `filer`, and `round`.

```java
@Service
public final class ExampleProcessor extends Processor {
  @Override
  public Set<String> getSupportedAnnotationTypes() {
    return Set.of(Example.class.getCanonicalName());
  }

  @Override
  protected void process(final Processing processing) {
    // inspect processing.round(), write sources and service files
  }

  @Override
  protected void finish(final Processing processing) {
    // deferred output; ServiceProcessor writes here
  }
}
```

## Annotations

### `@Service`

Marks a type that should be written to `META-INF/services`. Retention is `RUNTIME`, target `TYPE`.

| Member | Default | Meaning |
|---|---|---|
| `value()` | `{}` | Explicit contracts. When non-empty, only these are written. |
| `before()` | `{}` | Contract classes that should be ordered before this service. |
| `after()` | `{}` | Contract classes that should be ordered after this service. |
| `isolating()` | `false` | Incremental-compilation kind for processors: `true` → `ISOLATING`, `false` → `AGGREGATING`. |

`ServiceProcessor` handles `@Service`. `before` and `after` are not used by it; `BeanProcessor` reads both as one dependency set when ordering `BeanContributor` implementations.

### `@Register`

A meta-annotation on an annotation type. Retention is `CLASS`, target `ANNOTATION_TYPE`, with `suffix()` defaulting to `""`.

`@Register` on a class does nothing by itself. `BeanProcessor` reads it from the stereotype annotation: an empty suffix constructs the annotated type, a non-empty suffix emits `new <type><suffix>()`.

### `@Generated`

Marks generated fields, methods, and types. Retention is `RUNTIME`. Members `author()` and `date()` default to `""`. Writers set `author = "Iridium"` and `date = Instant.now().toString()`. Processors such as the internal-usage check skip elements already carrying `@Generated`.

## Writing sources

`SourceWriter` is the low-level bridge to Forgery and the `Filer`.

- `generatedClass(ClassBuilder, Consumer)` marks a type `public final` and `@Generated`.
- `nested(ClassBuilder)` returns a `NestedTypes` factory that emits `private static final` generated nested classes.
- `writeJava(Filer, pkg, name, configure, origins...)` builds a `SourceFile`, renders it with `JodistBackend`, and writes it. Failure throws `RuntimeException("Failed to generate <fqcn>")`.
- `writeService(Filer, service, implFqcn, origins...)` and its `String` overload append one implementation line to `META-INF/services/<service>`. Failure throws `RuntimeException("Failed to write service file for <service>")`.

The `Forgery` entry point and the Jodist backend are internal details of these calls; processor authors use `SourceWriter` rather than touching Forgery directly.

### `Body`

`Body` accumulates the statements and nested types of one generated method body. `add(Stmt)` appends, `statements()` snapshots, and `nest(name, configure)` registers a nested type and returns its `TypeRef`. `Body.name(String)` is a shortcut for a local-variable expression.

### `Blocks`

`Blocks` builds statements: `expr`, `ret`, `declare` (typed, by `Class`, or without an initializer), `declareVar`, `assign`, `ifThen`, `tryCatch`, `block`, and `addAll`.

### `Exprs`

`Exprs` builds expressions: `name`, `param`, `lit` (boxed constants), `classLit`, `invokeStatic`, `invoke`, `new_`, `concat`, `lambda`, `methodRef`, `select`, and `staticField`.

### `Types` and `Names`

`Types` adapts annotation-processing types to Forgery `TypeRef`s: `of(Class|TypeElement|TypeMirror|String)`, `parameterized`, `list`, `optional`, `wildcardExtends`. `Names` produces unique names by appending a per-prefix counter (`next("value")` → `value0`, `value1`, …).

## Bean registration helpers

These types let a processor contribute code to the generated bean registrar without knowing the processor that writes it.

### `BeanRegistration`

The mutable context passed to contributors. Key methods:

| Call | Effect |
|---|---|
| `types(annotation, kind)` | root types carrying the annotation |
| `methods(annotation)` | methods carrying the annotation |
| `beanName(type)` | decapitalized simple name |
| `claim(element, name)` | reserves a name; reports `duplicate bean name '<name>'` when taken |
| `claimed(name)` | whether the name is already reserved |
| `put(name, expr)` | emits `pool.put(name, expr)` |
| `nest(configure)` | emits a nested support type next to the registrar |
| `error(element, message)` | reports a compiler error |
| `pool()` | the registrar's pool parameter expression |
| `args(executable)` | one expression per parameter: first matching binder, else `pool.get(ParameterType.class)` |
| `construct(type)` | `new Type(args)`; requires exactly one constructor, else `type must have exactly one constructor` |

`BeanRegistration` loads `ArgumentBinder` implementations from the processor classpath and exposes the current `Processing` and `Registrar` as public fields.

### `Registrar`

`Registrar.of(name, implemented, parameterType, parameterName)` builds a generated implementation of `implemented`. `put`, `line`, and `nest` accumulate content; `empty()` reports whether anything was added; `write(filer, pkg, origins...)` writes the Java source and the `META-INF/services` entry for the implemented type. This is the class that `BeanProcessor` uses to emit `BeanRegistrarGenerated`.

### `BeanContributor`

```java
public interface BeanContributor {
  void contribute(BeanRegistration registration);
}
```

Contributors are loaded through `ServiceLoader`. `BeanProcessor` sorts them using `@Service.before` and `@Service.after`, runs those whose dependency set contains `BeanContributor.class` before `@Register` construction, then runs the rest after. A cycle is not an error; contributors that never become ready are appended in load order.

### `ArgumentBinder`

```java
public interface ArgumentBinder {
  Optional<Expr> bind(VariableElement parameter, Processing processing);
}
```

Binders are also loaded through `ServiceLoader`. The first binder that returns a value wins; otherwise `BeanRegistration.args` falls back to a pool lookup by parameter type.

## Service files and incremental metadata

`ServiceProcessor` supports only `cc.asylum.iridium.codegen.Service` and writes during `finish`.

- It skips classes whose qualified name starts with `cc.asylum.iridium.codegen.`; a contributor must live elsewhere or it is not written.
- If `value()` is non-empty, those declared contracts are the only ones written.
- Otherwise it collects the type's interfaces, then walks superclasses, stopping at `java.lang.Object` and not collecting interfaces from `Processor`.
- A type that is itself an annotation processor is also listed under `javax.annotation.processing.Processor`.
- Output goes to `CLASS_OUTPUT`:
  - `META-INF/services/<contract>`, one implementation name per line.
  - `META-INF/gradle/incremental.annotation.processors`, `<name>,ISOLATING` or `<name>,AGGREGATING` for each processor.

The module's own `META-INF/services/javax.annotation.processing.Processor` lists `cc.asylum.iridium.codegen.ServiceProcessor`, and its incremental metadata marks it `AGGREGATING`.

## Generated package and registrar layout

`Elements.generatedPackage` picks a package from the originating roots: their common package plus `.gen`, or `cc.asylum.iridium.gen` when they share none. `BeanProcessor` writes `BeanRegistrarGenerated` there, implementing `cc.asylum.iridium.core.bean.BeanRegistrar` with a `BeanPool pool` parameter, and registers it under `META-INF/services/cc.asylum.iridium.core.bean.BeanRegistrar`. When the registrar has no statements, nothing is written.

## Relationship to Forgery

`iridium-codegen` owns Iridium-specific concerns: bean names, generated annotations, registrar layout, and service-file paths. Forgery owns the Java source model and rendering. `SourceWriter` builds a Forgery `SourceFile`, renders it through `JodistBackend`, and writes the result to the `Filer`. See [Forgery](forgery.md) for the model itself.

## See also

- [Forgery](forgery.md)
- [Gradle plugin](gradle-plugin.md)
- [Dependency injection](core/dependency-injection.md)
- [Architecture](architecture.md)
- [Modules](reference/modules.md)
