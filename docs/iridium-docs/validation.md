# Validation

Validation in Iridium is compile-time: constraint annotations on fields cause a processor to generate a `<Type>Validator` class, and a registry maps each type to its generated validator. Runtime validation looks up the validator and runs generated checks instead of walking the object with reflection.

## Entry point

`cc.asylum.iridium.validation.Validation` is the runtime entry point:

```java
static <T> Result<T, List<ConstraintViolation>> validate(T value);
static <T> T escape(T value);
static void initialize();
static void reset();
```

- `validate(value)` returns `Result.ok(value)` on success or `Result.err(violations)` on failure.
- `validate(null)` always produces one violation with field `""` and message `must not be null`.
- A non-null value whose type has no registered validator is returned unchanged.
- `escape(value)` applies a registered `Escaper` when the generated validator implements one; otherwise the value is returned as-is. `escape(null)` is `null`.
- `initialize()` loads `ValidationRegistrar` services once; `reset()` clears the registry and forces re-initialization. `initialize` and `reset` are safe to call repeatedly and are used by `WebServer.reload()` during hot reload.

```java
final Result<User, List<ConstraintViolation>> result = Validation.validate(user);
if (result.isErr()) {
  final List<ConstraintViolation> violations = result.unwrapErr();
}
```

## ConstraintViolation

`ConstraintViolation` is a `@Serializable` record (JSON and XML):

```java
public record ConstraintViolation(String field, String message, Object invalidValue) {}
```

`field` is the failing field name, `message` is the human-readable text, and `invalidValue` is the rejected value.

## Constraint annotations

Constraint annotations are retained at `RUNTIME` and carry the `@Constraint` meta-annotation. Most target `FIELD`; `@NotNull` and `@Nullable` also allow parameters, methods, and type parameters. A generated validator scans **fields** of a class or record for `@Constraint`-annotated members.

| Annotation | Members | Fails when | Message |
|---|---|---|---|
| `@NotNull` | — | value is `null` (not emitted for primitives) | `must not be null` |
| `@NotBlank` | — | `null` or `isBlank()` | `must not be blank` |
| `@NotEmpty` | — | `null`, empty array, or `isEmpty()` | `must not be empty` |
| `@Size` | `min()` default `0`, `max()` default `Integer.MAX_VALUE` | size outside the bounds | `size must be between <min> and <max>` |
| `@Min` | `value()` `long` | `< value` (non-null) | `must be >= <value>` |
| `@Max` | `value()` `long` | `> value` (non-null) | `must be <= <value>` |
| `@Positive` | — | `<= 0` (non-null) | `must be positive` |
| `@PositiveOrZero` | — | `< 0` (non-null) | `must be positive or zero` |
| `@Negative` | — | `>= 0` (non-null) | `must be negative` |
| `@NegativeOrZero` | — | `> 0` (non-null) | `must be negative or zero` |
| `@Digits` | `integer()`, `fraction()` | too many integer digits or too much scale | `numeric value out of bounds (<integer digits>.<fraction digits>)` |
| `@Pattern` | `regexp()` | non-null and regex does not match | `must match <regexp>` |
| `@Email` | — | non-null and email regex does not match | `must be a valid email address` |
| `@Past` | — | non-null and not before now | `must be in the past` |
| `@Future` | — | non-null and not after now | `must be in the future` |
| `@AssertTrue` | — | not `true` (boxed `null` also fails) | `must be true` |
| `@AssertFalse` | — | is `true` (boxed `null` also fails) | `must be false` |
| `@EscapeHtml` | — | no check; requests HTML escaping | none |

Notes:

- `@Nullable` is **not** a constraint; it documents that a value may be null and does not disable `@NotNull`.
- `@Size` uses `length` for arrays, `length()` for `CharSequence`, and `size()` otherwise.
- `@Min`/`@Max` compare `BigDecimal` and `BigInteger` with `compareTo`; sign checks on those types use `signum()`.
- `@Email` uses `^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$`.
- `@Past`/`@Future` accept `java.util.Date` or a `java.time` type; any other type is a compile error (`@Past/@Future requires a java.util.Date or a java.time type, but found <type>`).

The processed set is exactly: `AssertFalse`, `AssertTrue`, `Digits`, `Email`, `EscapeHtml`, `Future`, `Max`, `Min`, `Negative`, `NegativeOrZero`, `NotBlank`, `NotEmpty`, `NotNull`, `Past`, `Pattern`, `Positive`, `PositiveOrZero`, `Size`.

```java
public record User(
    @NotBlank String name,
    @Email String email,
    @Min(1) @Max(120) int age,
    @Size(min = 2, max = 8) String code) {
}
```

## Generated validators

For each class or record with at least one constrained field, the processor writes `<SimpleName>Validator` implementing the internal `Validator<T>` SPI:

```java
Result<T, List<ConstraintViolation>> validate(T value);
```

A `ValidationRegistrarGenerated` registers each validator with the `ValidatorRegistry`. Records read values through their component accessors; classes prefer `getName()`, then `isName()`, then the field directly. The generated check order is: null object, presence, numeric, text, temporal, flags.

## `@Valid` and web integration

`@Valid` (retention `RUNTIME`, target `PARAMETER`) is not a field constraint. It marks a controller parameter for validation. The route writer calls `Validation.escape(value)`, then `Validation.validate(value)`, and on failure returns `Response.badRequest().body(violations)`.

```java
@POST("/users")
public Response<?> create(@Valid @RequestBody final User user) {
  return Response.ok(user);
}
```

`@Valid` does not cascade into nested objects by itself.

## `@EscapeHtml`

`@EscapeHtml` requests HTML escaping rather than a check. For a **record** whose fields carry it, the generated validator also implements the internal `Escaper<T>` SPI; its `escape` method returns a new record with those components passed through `Html.escape`, which replaces `&`, `<`, `>`, `"`, and `'`. `Validation.escape` invokes this via the registry. Escaping is generated for records only, not for classes.

See also: [web/binding.md](web/binding.md), [web/routing.md](web/routing.md), [core/result.md](core/result.md), [serialization.md](serialization.md), [reference/modules.md](reference/modules.md).
