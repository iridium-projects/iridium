---
name: iridium-code-style
description: >-
  Enforces Iridium's overall Java code style, DI-first design, no static method
  abuse, utility placement, framework-first reuse, error handling, logging,
  modifiers, and formatting standards across framework modules, components,
  extensions, devtools, and applications. Use when writing, refactoring, or
  reviewing Java code in Iridium.
---

# Iridium Code Style

Follow these standards across framework modules, components, extensions,
devtools, and applications.

## 1. DI-First Design & No Static Method Abuse

Iridium provides zero-reflection, compile-time dependency injection via
`@Component` and `BeanPool`. Treat even devtools and CLIs as DI-wired object
graphs rather than bags of `static` functions.

- **No static utility classes for application or tool logic:** Do **not** write
  `final class FooHelper { private FooHelper() {} public static ... }`. Annotate
  the collaborator with `@Component` and inject it via constructor DI:
  ```java
  @Component
  public final class ConfigConditions {
    public boolean isIgnored(final String key, final Set<String> patterns) { ... }
  }

  @Component
  public final class ConfigPropertyHandler implements TypedValidationHandler<ConfigValidationCase> {
    private final ConfigConditions conditions;

    public ConfigPropertyHandler(final ConfigConditions conditions) {
      this.conditions = conditions;
    }
  }
  ```
- **No `private static` helpers inside instance or `@Component` classes:** Not
  touching a field today does **not** make a helper `static`. Keep helpers as
  `private` instance methods and reference them with `this::helper`.
- **No `public static` helper or factory methods on `@Component` classes:**
  Expose instance methods on the injected bean instead of mixing DI state with
  `static` entry points.
- **Keep CLI/devtool DI boundaries clean:** Only `public static void main(final String[] args)`
  should be `static`. Call `BeanPool.initialize()`, resolve the root
  `@Component` via `BeanPool.instance().get(...)`, and run everything through
  instance methods.

### When `static` IS Appropriate

- `static final` constants (including immutable lookup maps, patterns, and
  sentinel `Result` values).
- `public static void main(final String[] args)` entry points.
- Value-type factory methods on records/sealed types (e.g. `Result.ok(...)`,
  `Result.err(...)`, `ConfigError.of(...)`).
- Framework bootstrap facades needed before DI exists (e.g.
  `BeanPool.instance()`, `BeanPool.create()`, `BeanPool.inspect(ClassLoader)`,
  `Serializers.json()`).
- Compile-time codegen helpers invoked directly during `javac` annotation
  processing where no runtime `BeanPool` exists.
- Genuine, stateless, low-level utility classes in `cc.asylum.iridium.core.util`
  or a module-local `util` package (see Section 2).

## 2. Utility Code Placement

Do **not** bury generic utility methods unrelated to a class's primary
responsibility (URL/stream reading, `Properties` loading, `ClassLoader` resource
enumeration, class-resource checks, string/path normalization) as private
methods inside domain or orchestration classes.

- **When `iridium-core` is on the classpath:** Outsource reusable, stateless
  JDK-level helpers to `cc.asylum.iridium.core.util` (annotated `@Internal`),
  reusing or extending classes such as `ClassLoaderUtils`, `ResourceUtils`,
  `StringUtils`, and `PathUtils`.
- **Otherwise (no `iridium-core` on classpath, or strictly module-local helper):**
  Place the helper in the module's own dedicated `util` package rather than
  inside business/scanner/orchestration classes.

## 3. Framework-First Reuse & Modular Architecture

- **Logging:** Use `iridium-log` (`@Slf4j` with `log.info(...)`,
  `log.warn(...)`, `log.error(...)`, or SLF4J 2.0 `log.atLevel(level).log(...)`)
  instead of `System.out`, `System.err`, or `PrintStream`.
- **Serialization:** Use `iridium-serialization` (`Serializers.json()`,
  `@Serializable`) instead of hand-rolled `StringBuilder` JSON/XML writers.
- **Public framework APIs over workarounds:** Prefer `BeanPool.inspect(...)`,
  `BeanDefinition`, `ConfigSchema`, `Keys`, `Sources`, and
  `META-INF/iridium/*.properties` descriptors over bytecode parsing, hardcoded
  default component mappings, or duplicated config/env loaders.
- **Case + Handler decomposition over monoliths:** When a validator, processor,
  or service accumulates multiple independent checks, split it into a typed
  case (`ValidationCase`), case provider (`ValidationCaseProvider`), and
  single-responsibility `@Component` handlers injected as `List<Handler>`.
- **Declarative helpers:** Prefer immutable lookup maps, streams, and
  pattern-matching `switch` expressions over sprawling imperative parsing.

## 4. Error Handling, Types & Null Safety

- **Use `Result<T, E>` (and `Unit`) from `iridium-core`:** Model expected or
  recoverable failures (parsing, validation, resource/file I/O, serialization)
  with `Result` and compose via `Result.of(...)`, `map`, `flatMap`, `ifOk`,
  `ifErr`, `unwrapOr`, and `unwrapOrElse` instead of nullable error strings or
  exception-driven control flow.
- **Typed enums for fixed codes:** Use enums (e.g. `ValidationIssue.Code`)
  instead of raw string constants.
- **Lombok `@NonNull` on non-null record collections:** Prefer `@NonNull` with
  direct `List.copyOf(...)` / `Map.copyOf(...)` / `Set.copyOf(...)` over silent
  null-to-empty ternaries:
  ```java
  public record ValidationReport(
    String project,
    @NonNull List<ValidationIssue> issues,
    ValidationSummary summary
  ) {
    public ValidationReport {
      issues = List.copyOf(issues);
    }
  }
  ```
- **Readable diagnostic construction:** Format messages and hints into
  `final var` locals before constructing diagnostic objects:
  ```java
  final List<String> names = providers.stream().map(ModuleDescriptorInfo::coordinates).toList();
  final var message = String.format("Multiple components provide slot '%s': %s", slot, String.join(", ", names));
  final var hint = String.format("Keep only one component implementation for slot '%s'.", slot);

  collector.add(new ValidationIssue(
    Severity.ERROR,
    ValidationCategory.COMPONENT,
    ValidationIssue.Code.COMPONENT_DUPLICATE_SLOT,
    message,
    slot,
    hint
  ));
  ```

## 5. Modifiers, Qualifiers & Local Variables

- **`final` parameters and locals everywhere — including interfaces:** Always
  mark method parameters `final`, including on interface method declarations:
  ```java
  public interface TypedValidationHandler<C extends ValidationCase> extends ValidationHandler {
    Class<C> caseType();

    void validate(final C validationCase, final ValidationCollector collector);
  }
  ```
- **Explicit `this.` / `this::` and `super.` qualifiers:** Always qualify
  same-class instance method calls with `this.` and method references with
  `this::`. Use `super.` when calling superclass methods from overrides.
- **Extract intermediate `final var` locals:** Avoid deeply nested inline
  casts or chained calls inside method arguments:
  ```java
  final var caseType = this.caseType().cast(validationCase);
  this.validate(caseType, collector);
  ```

## 6. Control Flow & Formatting

- **Flat indentation (2–3 levels max):** Only exceed 3 levels when no cleaner
  decomposition exists. Flatten logic with early returns, inverted `continue`
  guards, `switch` expressions, stream predicates (`allMatch`, `anyMatch`), and
  small single-responsibility private methods.
- **File & line conventions (`.editorconfig`):** UTF-8, LF line endings, final
  newline, no trailing whitespace, max line length 160.
- **2-space indentation everywhere:** Use 2 spaces for both block indentation
  and wrapped continuation lines (parameter lists, record headers, annotations,
  stream chains, and multi-line calls).
- **Multi-argument call wrapping:** Put long calls one argument per line with
  the closing `);` on its own line aligned with the opening statement.
- **Column-aligned `@param` Javadocs:** Align descriptions in `@param` blocks
  for readability.
- **Blank lines between logical blocks:** Separate guard clauses, setup,
  primary work, and `return` statements with blank lines.

## 7. Verification / Self-Audit

Before finishing changes in a module, check for stray `static` methods and raw
console output:

```bash
grep -rn " static " <module>/src/main/java/ | grep -v "static final"
grep -rn "System\.out\|System\.err" <module>/src/main/java/
```

Confirm every remaining `static` hit fits the allowed list in Section 1 and no
diagnostic output bypasses `iridium-log`.
