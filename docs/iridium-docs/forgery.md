# Forgery

Forgery is a Java source-generation library. It models a source file as immutable data, builds it with fluent builders, and renders it to Java through a pluggable backend. Iridium's annotation processors use it through `iridium-codegen`; it has no knowledge of beans, routes, or Iridium annotations.

## Modules and coordinates

| Module | Package root | Role |
|---|---|---|
| `forgery-api` | `io.iridium4j.forgery` | Model, builders, expressions, statements, SPI |
| `forgery-jodist` | `io.iridium4j.forgery.jodist` | Jodist renderer |

- Group `io.iridium4j`, version `27.0.0` unless `releaseVersion` overrides it.
- `forgery-jodist` depends on `forgery-api` with `api`, so one dependency gives both.
- The renderer uses Jodist `2.0.1` (`com.io7m.jodist`).
- Both modules use a Java 25 toolchain.

```kotlin
dependencies {
    implementation("io.iridium4j:forgery-jodist:27.0.0")
}
```

Use `io.iridium4j:forgery-api` alone only when the model is enough and rendering happens elsewhere.

## Entry point

`Forgery` is the static entry:

- `file(packageName, configure)` builds a `SourceFile` from a `SourceFileBuilder`.
- `class_`, `interface_`, `record_`, `enum_`, `annotation_` start a type builder.
- `type(Class<?>)` and `type(String)` return a `TypeRef`.
- `using(JavaSourceBackend)` returns a `Forgery.Bound` handle with `file`, `render`, `writeTo(Appendable|Path|Filer)`, and `backend()`.

`SourceFile` is an immutable record of `packageName`, top-level `types`, `staticImports`, optional `fileComment`, and `skipJavaLangImports`. It renders and writes with `render()`, `writeTo(Appendable)`, `writeTo(Path)`, and `writeTo(Filer)`; each has an overload that takes an explicit backend.

`SourceFile.render()` uses `Backends.load()`, which finds the sole `JavaSourceBackend` on the classpath. `Backends.load(id)` selects one by id and fails if none or several match.

## Model

The model is split the way a Java file is split. All result types are immutable records or sealed interfaces.

### Types

`io.iridium4j.forgery.type` contains the builders: `ClassBuilder`, `InterfaceBuilder`, `RecordBuilder`, `EnumBuilder`, `AnnotationBuilder`, and the shared `TypeBuilder`. `ElementSupport` implements the fluent modifier, annotation, and Javadoc contracts:

- `Modifiable`: `modifiers`, `addModifier`, and shorthands such as `public_()`, `private_()`, `final_()`, `static_()`, `sealed_()`.
- `Annotatable`: `annotation(Class)`, `annotation(TypeRef)`, and `annotation(Class, configure)`.
- `Documented`: `javadoc(String)`.

`TypeBuilder` adds `typeVariable`, `implements_`, `permits`, `method(name, configure)`, `field(type, name, configure)`, the `nested*` builders, `staticInitializer`, `initializer`, `inPackage`, and `build`. `ClassBuilder` adds `extends_` and `constructor`; `InterfaceBuilder` adds `extends_`; `RecordBuilder` adds `component` and `compactConstructor`; `EnumBuilder` adds `constant` and `constructor`; `AnnotationBuilder` adds `member`.

The corresponding immutable declarations are in `io.iridium4j.forgery.model`: `TypeDecl`, `TypeKind`, `FieldSpec`, `MethodSpec`, `ParameterSpec`, `RecordComponentSpec`, `EnumConstantSpec`, `AnnotationMemberSpec`, `AnnotationUse`, `StaticImport`, `TypeVar`, `Javadoc`, `Mods`, and `Names`.

### Type references

`TypeRef` is a sealed interface covering primitives, classes, arrays, parameterized types, type variables, wildcards, and annotated types:

- Constants: `VOID`, `BOOLEAN`, `BYTE`, `SHORT`, `INT`, `LONG`, `CHAR`, `FLOAT`, `DOUBLE`, `OBJECT`, `STRING`.
- Factories: `of(Class|String)`, `parameterized(raw, args...)`, `typeVar(name)`, `wildcard()`, `wildcardExtends(bound)`, `wildcardSuper(bound)`.
- Combinators: `array()`, `array(dimensions)`, `annotated(...)`, `isPrimitive()`, `isVoid()`.

`ClassRef` holds a package and a chain of simple names; it exposes `simpleName()`, `canonicalName()`, and `nested(name)`. Primitives, arrays, parameters, type variables, and wildcards have their own `TypeRef` implementations.

The Jodist renderer converts a `TypeRef` to a Jodist `com.io7m.jodist.TypeName` through `io.iridium4j.forgery.jodist.render.TypeNames.of(TypeRef)`. That is the only place the model meets Jodist's own type model.

### Expressions

`io.iridium4j.forgery.expr.Expr` is a sealed hierarchy of immutable expressions. Static factories create leaves: `lit`, `textBlock`, `nil`, `this_`, `super_`, `classLit`, `staticField`, `new_`, `newArray`, `invokeStatic`, `lambda`, `methodRef`. Default combinators build larger expressions: `field`, `arrayGet`, `invoke`, `cast`, `instanceOf`, `eq`, `ne`, `lt`, `le`, `gt`, `ge`, `and`, `or`, `not`, `plus`, `minus`, `times`, `div`, `rem`, `negate`, `concat`, `ternary`.

Backends own parenthesization based on each node's precedence.

### Statements

`io.iridium4j.forgery.stmt.Stmt` is a sealed hierarchy: expression, return, throw, assign, local declaration, `if`, `while`, `do-while`, `for`, enhanced `for`, `switch`, `try`, `synchronized`, `break`, `continue`, `super(...)`, `this(...)`, and nested blocks.

`Block` is the mutable builder used inside method bodies. It provides `local`, `assign`, `expr`, `invoke`, `return_`, `throw_`, `if_` (returning an `IfChain`), `while_`, `doWhile`, `for_` (with `ForBuilder`), `forEach`, `switch_` (with `SwitchBuilder`), `try_` (with `TryBuilder`), `synchronized_`, `break_`, `continue_`, `super_`, `this_`, `param`, and `add`. `Stmts.freeze` returns a deeply immutable statement tree.

## Rendering

`JavaSourceBackend` is the SPI:

```java
public interface JavaSourceBackend {
  String id();
  String render(SourceFile file);
  void write(SourceFile file, Appendable out) throws IOException;
  void write(SourceFile file, Path directory) throws IOException;
  void write(SourceFile file, Filer filer) throws IOException;
}
```

`JodistBackend` implements it with id `"jodist"`. It renders each top-level type as its own Jodist `JavaFile`; `JavaFileRenderer.render(SourceFile)` performs the conversion. Writing to a `Path` refuses to escape the target directory. The backend is stateless and safe to reuse. It is registered at:

```text
META-INF/services/io.iridium4j.forgery.spi.JavaSourceBackend
```

## Example

```java
import io.iridium4j.forgery.Forgery;
import io.iridium4j.forgery.SourceFile;
import io.iridium4j.forgery.expr.Expr;

final SourceFile file = Forgery.file("com.example", src -> {
  src.class_("HelloWorld", c -> {
    c.public_().final_();
    c.method("main", m -> {
      m.public_().static_();
      m.returns(void.class);
      m.parameter(String[].class, "args");
      m.body(b -> {
        b.invoke(Expr.staticField(System.class, "out"), "println", Expr.lit("Hello, Forgery!"));
        b.return_();
      });
    });
  });
});

final String source = file.render();
```

Bind a specific backend when you do not want `ServiceLoader` discovery:

```java
import io.iridium4j.forgery.jodist.JodistBackend;

final String source = Forgery.using(new JodistBackend()).render(file);
```

Inside an annotation processor, write through the `Filer`:

```java
Forgery.using(new JodistBackend()).writeTo(file, processingEnv.getFiler());
```

## Relationship to Iridium

`iridium-codegen` depends on `forgery-jodist` and uses `Forgery.file(...)` plus `JodistBackend` in its `SourceWriter`. Processor authors normally call `SourceWriter`, `Registrar`, and the `Exprs`/`Blocks`/`Types` helpers rather than using Forgery directly. See [Code generation](codegen.md).

The renderer tests are the contract for emitted syntax: `HelloWorldTest`, `BodyControlFlowTest`, `LiteralRenderTest`, `RecordSealedTest`, and `ModelTest`.

## See also

- [Code generation](codegen.md)
- [Gradle plugin](gradle-plugin.md)
- [Architecture](architecture.md)
- [Modules](reference/modules.md)
