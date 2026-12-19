# Data (Jimmer)

`iridium-data-jimmer` is the Iridium data extension. It binds a Jimmer `JSqlClient` to a HikariCP `DataSource` from configuration and turns `@Spec`-annotated controller parameters into Jimmer specifications at compile time. It starts no database and does no runtime classpath scanning.

## Dependency and module

```kotlin
dependencies {
    implementation("cc.asylum:iridium-data-jimmer:27.0.0")
}
```

- Coordinates: `cc.asylum:iridium-data-jimmer`, version `27.0.0` unless `releaseVersion` overrides it.
- Package root: `cc.asylum.iridium.data`.
- Build plugin: `iridium.extension`.
- Descriptor `META-INF/iridium/extension.properties`: `runtime=true`, `mirrorProcessor=true`, `processors=org.babyfish.jimmer:jimmer-apt`.
- Libraries: Jimmer SQL `0.12.3`, HikariCP, Jackson.

Because `mirrorProcessor` is true, an application that depends on the module also gets it on `annotationProcessor`, and the application plugin adds `org.babyfish.jimmer:jimmer-apt` to the processor path.

## Configuration

`DataSettings` is a `@ConfigurationProperties("iridium.data")` record. `url` is the only required key; the generated config binding fails when it is absent.

| Key | Type | Default |
|---|---|---|
| `iridium.data.url` | `String` | required |
| `iridium.data.username` | `String` | `""` |
| `iridium.data.password` | `String` | `""` |
| `iridium.data.dialect` | `String` | `""` (infer from URL) |
| `iridium.data.showSql` | `boolean` | `false` |
| `iridium.data.prettySql` | `boolean` | `false` |
| `iridium.data.validation` | `ValidationMode` | `NONE` |
| `iridium.data.naming` | `NamingMode` | `UPPER` |
| `iridium.data.schema` | `String` | `""` |
| `iridium.data.catalog` | `String` | `""` |
| `iridium.data.pool` | `PoolSettings` | absent (defaults used) |

`NamingMode` is `UPPER` or `LOWER`. `ValidationMode` is `NONE`, `WARNING`, or `ERROR`.

`PoolSettings` keys, all optional under `iridium.data.pool`:

| Key | Default |
|---|---|
| `maximumPoolSize` | `10` |
| `minimumIdle` | `1` |
| `connectionTimeout` | `30000` ms |
| `idleTimeout` | `600000` ms |
| `maxLifetime` | `1800000` ms |
| `poolName` | `iridium` |

```yaml
iridium:
  data:
    url: jdbc:postgresql://localhost:5432/shop
    username: shop
    password: secret
    showSql: true
    naming: LOWER
    pool:
      maximumPoolSize: 20
```

`DataSettings.of(url)` builds settings with all defaults. `DataClients.dataSource(settings)` creates the Hikari pool; `DataClients.sqlClient(dataSource, settings)` configures the Jimmer client. With `showSql`, the client logs through `Executor.log()` with the `cc.asylum` context prefix; with `prettySql`, it uses `SqlFormatter.PRETTY`. Naming maps `LOWER` to `DefaultDatabaseNamingStrategy.LOWER_CASE` and `UPPER` to `UPPER_CASE`.

## Beans

The module registers its beans through normal `@Component` / `@Bean` processing:

| Bean | Type | Notes |
|---|---|---|
| `dataSettings` | `DataSettings` | bound from `iridium.data` |
| `pooledDataSource` | `PooledDataSource` | `@Component`, implements `DataSource`, `AutoCloseable` |
| `dataBeans` | `DataBeans` | `@Component` factory owner |
| `sqlClient` | `JSqlClient` | from `DataBeans.sqlClient(DataSource, DataSettings)` |
| `dataShutdown` | `ShutdownHook` | closes the data source, priority `1000` |

Inject `JSqlClient` or `DataSettings` as constructor parameters. `DataBeans` closes the `DataSource` on shutdown after default-priority hooks.

## Dialects

`Dialects` is `H2`, `MYSQL`, `MYSQL5`, `POSTGRES`, `ORACLE`, `SQL_SERVER`, `SQLITE`, `TIDB`, `DEFAULT`. An explicit `iridium.data.dialect` is parsed first; otherwise the dialect is inferred from the JDBC URL.

`Dialects.parse` accepts aliases case-insensitively and treats `-` and `_` as equivalent: `h2`; `mysql`/`mariadb`; `mysql5`; `postgres`/`postgresql`/`pg`; `oracle`; `sqlserver`/`sql_server`/`mssql`; `sqlite`; `tidb`; `default`. A blank name throws `IllegalArgumentException("Dialect must not be blank")`; an unknown name throws `Unknown dialect '<raw>'`.

`Dialects.fromUrl` recognizes `jdbc:h2:`, `jdbc:mysql:` / `jdbc:mariadb:`, `jdbc:postgresql:` / `jdbc:pgsql:`, `jdbc:oracle:`, `jdbc:sqlserver:` / `jdbc:microsoft:sqlserver:`, `jdbc:sqlite:`, and `jdbc:tidb:`. A `null` or unrecognized URL resolves to `DEFAULT`.

## Repositories

`Repository<E, ID>` is the base class. It holds the `JSqlClient`, the entity class, and the Jimmer `TableProxy<E>`:

- Accessors: `sql()`, `entityType()`, `table()`.
- `transaction(Supplier<T>)` and `transaction(Runnable)`.

`CrudRepository<E, ID>` adds:

- `findById`, `findOneById`, `findByIds`, `findAll`, `count`, `existsById`.
- `save` and `saveAll`, using `SaveMode.NON_IDEMPOTENT_UPSERT`.
- `deleteById` and `deleteByIds`, returning affected row counts.

`SpecRepository<E, ID>` adds specification queries:

- `findAll(JSpecification<E, ?>)`.
- `findAll(spec, limit, offset)`; a non-positive limit applies no limit, and a negative offset is clamped to zero.
- `findOne(spec)`.
- `count(spec)`.
- `page(spec, page, size)` returning `Page<E>`; throws `IllegalArgumentException("page must be >= 0 and size must be > 0")` for invalid arguments.

`Page<T>` is a record of `content`, `page`, `size`, and `total`. It defensively copies `content`, rejects a negative page or non-positive size, and exposes `pages()` for the total page count.

## Spec DSL

The annotations live in `cc.asylum.iridium.data.spec` and target method parameters. All have `SOURCE` retention, so they disappear after compilation; the generated code is what remains.

| Annotation | Purpose |
|---|---|
| `@Spec` | One predicate: a property `path`, an operator class `spec`, optional `params`/`headers`, `constVal`, `defaultVal`, and `not`. Repeatable through `@And`. |
| `@And` | A `Spec[] value()` combined with logical AND; also the container for repeated `@Spec`. |
| `@Or` | A `Spec[] value()` combined with logical OR. |
| `@Not` | Negates the predicates declared on the same parameter. |
| `@Join` | Declares a join `path`, `alias`, and `type` (default `JoinKind.INNER`). Repeatable through `@Joins`. |
| `@Joins` | Container for repeated `@Join`. |

`JoinKind` is `INNER`, `LEFT`, `RIGHT`, or `FULL`.

The annotated parameter must be a `JSpecification<Entity, EntityTable>`. A parameter that is not annotated with `@Spec`, `@And`, or `@Or` fails with `spec parameter requires @Spec, @And or @Or`.

### Operators

Operator classes are in `cc.asylum.iridium.data.spec.op` and implement the marker interface `cc.asylum.iridium.data.spec.Op`.

| Operator | Emitted predicate |
|---|---|
| `Equal` | `eqIf` |
| `NotEqual` | `neIf` |
| `EqualIgnoreCase` | `ilikeIf` with `LikeMode.EXACT` |
| `Like` | `likeIf` with `LikeMode.ANYWHERE` |
| `LikeIgnoreCase` | `ilikeIf` with `LikeMode.ANYWHERE` |
| `NotLike` | negated `likeIf` |
| `StartingWith` | `likeIf` with `LikeMode.START` |
| `EndingWith` | `likeIf` with `LikeMode.END` |
| `GreaterThan` | `gtIf` |
| `GreaterThanOrEqual` | `geIf` |
| `LessThan` | `ltIf` |
| `LessThanOrEqual` | `leIf` |
| `In` | `inIf` over a parsed collection |
| `NotIn` | `notInIf` over a parsed collection |
| `Null` | `isNull` |
| `NotNull` | `isNotNull` |
| `Between` | `betweenIf` with two bounds |
| `Empty` | `isNull` or equal to `""` |
| `NotEmpty` | `isNotNull` and not equal to `""` |
| `True` | equal to `true` |
| `False` | equal to `false` |

`Null`, `NotNull`, `Empty`, `NotEmpty`, `True`, and `False` are flag predicates: they read the named request value as a boolean and apply only when it is truthy; they do not bind a typed value. `In` and `NotIn` read all values for the parameter and split each on commas. `Between` requires exactly two names. Like-style operators require a string property; `True` and `False` require a boolean property.

The parser normalizes legacy operator names: `IsNull` → `Null`, `IsNotNull` → `NotNull`, `StartsWith` → `StartingWith`, and `EndsWith` → `EndingWith`.

### Value resolution

- `params` names query parameters; `headers` names request headers. A `@Spec` cannot set both: `@Spec cannot read both params and headers`.
- With neither list, the name is the last path segment. `Between` defaults to `<leaf>From` and `<leaf>To`.
- `constVal` bypasses request reading. For value operators it emits a fixed literal predicate; for flag operators it is a boolean switch that includes the predicate only when truthy. It is rejected for `Between`, `In`, and `NotIn`.
- `defaultVal` is the fallback used when the request value is absent.
- `not = true` on `@Spec` negates that leaf; `@Not` on the parameter negates the whole expression.
- Repeated `@Spec` annotations are combined with AND. Specifying both `@And` and `@Or` on one parameter combines the two groups with AND.
- `@Join` makes a joined target available under `alias` as the first path segment; the join path itself must walk associations.

Paths are dot-separated zero-argument entity properties. Associations are traversed, and the final segment must select a property. Joins are applied with the requested `JoinKind`.

Single-value parsers cover `String`, enums, primitives and boxed numbers, `Boolean`, `BigDecimal`, `BigInteger`, `UUID`, `LocalDate`, `LocalDateTime`, `LocalTime`, `Instant`, `OffsetDateTime`, and `ZonedDateTime`. `In`/`NotIn` collection parsing covers strings, enums, numeric types, `Boolean`, `BigDecimal`, `BigInteger`, and `UUID`. An unsupported property type fails with `unsupported spec property type <type>`.

### Processing pipeline

The processor is split into a parse phase and an emit phase under `cc.asylum.iridium.data.spec.processor`:

- `parse.SpecParser` turns `@Spec`, `@And`, `@Or`, and `@Not` into a sealed node tree of `node.SpecLeaf`, `node.SpecAnd`, `node.SpecOr`, and `node.SpecNot`.
- `parse.SpecPaths` resolves property paths and `@Join` aliases; `parse.SpecOps` normalizes and validates operators; `parse.SpecTypes` checks property types and selects parsers; `parse.SpecMirrors` reads annotation mirrors.
- `emit.SpecEmitter` walks the node tree and produces predicate expressions; `emit.SpecPredicates` maps each operator to the Jimmer call; `emit.SpecValues` holds the runtime parse helpers referenced by generated code; `emit.SpecLiterals` builds `constVal` literals.
- `SpecBinding` (a `ParameterBinder`) runs parse and emit, then nests the generated `JSpecification` implementation. `SpecBinderFactory` exposes it as a `ParameterBinderFactory` service.

## Example

A Jimmer entity (Jimmer generates `BookTable`):

```java
package com.example.shop;

import org.babyfish.jimmer.sql.Entity;
import org.babyfish.jimmer.sql.GeneratedValue;
import org.babyfish.jimmer.sql.GenerationType;
import org.babyfish.jimmer.sql.Id;

@Entity
public interface Book {
  @Id
  @GeneratedValue(strategy = GenerationType.IDENTITY)
  long id();

  String title();

  String author();

  int year();
}
```

A repository bound to the entity:

```java
package com.example.shop;

import cc.asylum.iridium.core.component.Component;
import cc.asylum.iridium.data.repository.SpecRepository;
import org.babyfish.jimmer.sql.JSqlClient;

@Component
public final class BookRepository extends SpecRepository<Book, Long> {
  public BookRepository(final JSqlClient sql) {
    super(sql, Book.class, BookTable.$);
  }
}
```

A controller that lets the web processor build the specification:

```java
package com.example.shop;

import cc.asylum.iridium.data.repository.Page;
import cc.asylum.iridium.data.spec.And;
import cc.asylum.iridium.data.spec.Spec;
import cc.asylum.iridium.data.spec.op.GreaterThanOrEqual;
import cc.asylum.iridium.data.spec.op.Like;
import cc.asylum.iridium.web.controller.RestController;
import cc.asylum.iridium.web.controller.mapping.GET;
import cc.asylum.iridium.web.response.Response;
import org.babyfish.jimmer.sql.ast.query.specification.JSpecification;

@RestController
public final class BookController {
  private final BookRepository books;

  public BookController(final BookRepository books) {
    this.books = books;
  }

  @GET("/books")
  public Response<Page<Book>> search(
      @And({
        @Spec(path = "title", spec = Like.class, params = "q"),
        @Spec(path = "year", spec = GreaterThanOrEqual.class, params = "from")
      }) final JSpecification<Book, BookTable> spec) {
    return Response.ok(books.page(spec, 0, 20));
  }
}
```

`SpecBinderFactory` is a `@Service` implementing `cc.asylum.iridium.web.processor.binding.ParameterBinderFactory`, registered at `META-INF/services/cc.asylum.iridium.web.processor.binding.ParameterBinderFactory`. For each matching controller parameter it emits a nested class implementing `JSpecification<Book, BookTable>` with `entityType()` and `applyTo(...)`, then constructs it in the generated handler. If the annotations produce no predicate, compilation fails with `spec produced no predicate`.

## Diagnostics

Representative compile errors:

- `spec parameter must be <JSpecification<Entity, ?>>` / `spec entity type must be a declared type`.
- `invalid spec path '<path>'`, `unknown property '<name>' on <type>`, `'<segment>' is not an association`.
- `@Spec requires spec()`, `unknown spec '<op>'`, `<op> is not valid for <type>`.
- `Between requires two params`, `<op> accepts a single param`, `<op> does not support constVal`.
- `invalid @Join`, `duplicate join alias '<alias>'`.
- `unsupported spec property type <type>`.

## See also

- [Code generation](codegen.md)
- [Gradle plugin](gradle-plugin.md)
- [Configuration](core/configuration.md)
- [Dependency injection](core/dependency-injection.md)
- [Web routing](web/routing.md)
- [Modules](reference/modules.md)
