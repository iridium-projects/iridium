# Codegen & Forgery API Reference

Quick reference for `cc.asylum.iridium.codegen` and `cc.asylum.forgery`.

## `cc.asylum.iridium.codegen` Helpers

### Writing (`codegen.write`)

- **`SourceWriter`** (uses `JodistBackend`, sets `public final` + `@Generated(author = "Iridium")`):
  - `generatedClass(ClassBuilder, Consumer<ClassBuilder>)`
  - `nested(ClassBuilder)` -> `NestedTypes` (`private static final` + `@Generated`)
  - `writeJava(Filer, pkg, name, Consumer<ClassBuilder>, Element... origins)`
  - `writeService(Filer, Class<?> | String service, String implFqcn, Element... origins)`
- **`Registrar`**:
  - `Registrar.of(name, implemented, parameterClass, parameterName)`
  - `pool()` -> `Expr` referencing the pool parameter
  - `register(bean, TypeRef | Class<?>, Expr factory)` -> `pool.register(name, Type.class, () -> factory)`
  - `put(bean, Expr value)` -> `pool.put(name, value)`
  - `onReady(Expr action)` -> `pool.onReady(() -> action)`
  - `line(Expr statement)` -> raw expression statement
  - `nest(Consumer<NestedTypes>)`
  - `empty()` / `write(Filer, pkg, Element... origins)` (writes Java + `META-INF/services/<implemented>`)
- **`Body`**: accumulates method `Stmt`s and nested types:
  - `add(Stmt | Stmt... | List<Stmt>)`, `nest([name,] Consumer<ClassBuilder>)`, `statements()`, `nested()`, `Body.name(String)`

### Code AST Builders (`codegen.code`)

- **`Blocks`**: `expr(e)`, `ret([e])`, `declare(type, name[, init])`, `declareVar(name, init)`, `assign(name|target, value)`, `ifThen(cond, stmts...)`, `tryCatch(body, caught, name, handler)`, `block(stmts...)`, `addAll(block, stmts)`
- **`Exprs`**: `name(s)`, `param(s)`, `lit(boxed)`, `classLit(TypeRef|Class|TypeElement)`, `invokeStatic(owner, name, args)`, `invoke(receiver, name, argsList)`, `new_(type, args)`, `concat(parts)`, `lambda(param|params, body)`, `methodRef(owner, name)`, `select(cond, whenTrue, whenFalse)`, `staticField(owner, name)`
- **`Types`**: `of(Class|TypeElement|TypeMirror|String)`, `of(pkg, simple)`, `raw(TypeMirror)`, `parameterized(raw, args...)`, `list(elem)`, `optional(elem)`, `wildcardExtends(bound)`
- **`Names`**: unique counter-suffixed identifiers (`next("value")` -> `value0`, `value1`, ...)

### Model & Diagnostics (`codegen.model`)

- **`Elements`**: `rootPackage()` (`"cc.asylum.iridium"`), `packageOf(elements, el)`, `generatedPackage(elements, origins[, subpackage])` (common prefix + `.gen`, fallback `cc.asylum.iridium.gen`), `commonPrefix(...)`, `decapitalize(s)`, `rootTypes(round, kinds...)`, `annotatedTypes(round, ann, kind)`, `annotatedMethods(round, ann)`, `constructor(TypeElement)` (returns `null` if 0 or >1 constructors)
- **`Mirrors`**: `meta(el, metaClass)`, `inheritedMeta(types, typeEl, metaClass, predicate)`, `withMeta(el, metaClass)`, `hasMeta(el, metaClass)`, `of(el, annClass)`, `all(el, annClass)`, `qualified(mirror)`, `member(elements, mirror, name)`, `memberValue(mirror, name)`, `string(mirror|el, ..., fallback)`, `bool(mirror, member, fallback)`
- **`Diagnostics`**: `error(messager, el, msg)`, `error(messager, el, mirror, value, msg)`, `warning(messager, el, msg)`

## `cc.asylum.forgery` (Standalone Generators)

Modules: `cc.asylum:forgery-api` (model/builders/SPI) and `cc.asylum:forgery-jodist` (`JodistBackend`, `id() = "jodist"`).

- **Entry point**: `Forgery.file(pkg, src -> { ... })`, `Forgery.using(new JodistBackend()).render(file)` / `.writeTo(file, appendable|path|filer)`.
- **Type builders**: `src.class_`, `src.interface_`, `src.record_`, `src.enum_`, `src.annotation_`.
  - Modifiers/meta: `public_()`, `private_()`, `final_()`, `static_()`, `sealed_()`, `annotation(...)`, `javadoc(...)`.
  - Members: `extends_`, `implements_`, `permits`, `field`, `method`, `constructor`, `component`, `constant`, `member`, `nestedClass`.
- **`TypeRef`**: `VOID`, `BOOLEAN`, `BYTE`, `SHORT`, `INT`, `LONG`, `CHAR`, `FLOAT`, `DOUBLE`, `OBJECT`, `STRING`, `of(Class|String)`, `parameterized`, `typeVar`, `wildcard`, `wildcardExtends`, `wildcardSuper`, `array()`.
- **`Expr`**: static factories (`lit`, `textBlock`, `nil`, `this_`, `super_`, `classLit`, `staticField`, `new_`, `newArray`, `invokeStatic`, `lambda`, `methodRef`) + fluent combinators (`field`, `arrayGet`, `invoke`, `cast`, `instanceOf`, `eq`/`ne`/`lt`/`le`/`gt`/`ge`, `and`/`or`/`not`, arithmetic, `concat`, `ternary`).
- **`Block` (in method body)**: `local`, `assign`, `expr`, `invoke`, `return_`, `throw_`, `if_`, `while_`, `doWhile`, `for_`, `forEach`, `switch_`, `try_`, `synchronized_`, `break_`, `continue_`, `super_`, `this_`, `param`, `add`.
