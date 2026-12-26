---
name: iridium-workspace-build
description: >-
  Builds, tests, cleans, and publishes Iridium modules across iridium-workspace
  submodules using either the root composite build or the per-repo Maven Local
  pipeline. Use when compiling, running tests, troubleshooting Gradle/Maven Local
  resolution, or propagating changes across core/*, components/*, extensions/*,
  and demos/*.
---

# Iridium Workspace Build

`iridium-workspace` is a multi-repository Gradle super-workspace combining a root
composite build ([settings.gradle.kts](../../../settings.gradle.kts)) with
independent Git submodules ([.gitmodules](../../../.gitmodules)) and a
Maven Local orchestration [Makefile](../../../Makefile).

## Workspace Layout & Git Submodules

- Independent submodule repos live under `core/*`, `components/*`,
  `extensions/*`, `demos/*`, `templates/*`, `docs/iridium-page`, and `.github`.
- Root `settings.gradle.kts` includes `core/*`, `components/*`, `extensions/*`,
  and `demos/*` via `includeBuild(...)`.
- When committing cross-repo changes, commit inside each modified submodule
  first, then update the submodule pointers in `iridium-workspace`.

## Choosing Build Mode

### 1. Root Composite Build (fast cross-build feedback)

Defined in [build.gradle.kts](../../../build.gradle.kts):

```bash
# Run tests across included builds (EXCLUDES iridium-web-undertow!)
./gradlew testAll

# Publish all library/plugin builds (excludes demos) to Maven Local
./gradlew publishAllToMavenLocal
```

**Pitfall:** `testAll` explicitly filters out `iridium-web-undertow`. Whenever
you change `iridium-web`, `iridium-serialization`, `iridium-core`, or
`components/iridium-web-undertow`, run its tests explicitly:

```bash
(cd components/iridium-web-undertow && ./gradlew test)
```

### 2. Independent Per-Repo Pipeline (Maven Local verification)

Defined in [Makefile](../../../Makefile); validates that standalone repos build
against Maven Local without composite substitution:

```bash
# Publish all library/plugin repos to Maven Local in dependency order
make publish-local

# Publish a subset or a single repo
make publish-local PROJECTS='core/iridium-framework components/iridium-web-undertow'
make publish-core/iridium-framework

# Run tests or clean across all PROJECTS
make test
make clean

# Forward extra flags to Gradle
make publish-core/iridium-framework GRADLE_ARGS="--no-daemon --info"
```

## Propagating Changes in Dependency Order

See [module-dependency-order.md](./references/module-dependency-order.md) for
the full publishing order and internal framework DAG.

**Key rule:** Changes in `core/iridium-gradle` (`iridium-catalog`,
`iridium-platform`, `iridium-conventions`, `iridium-gradle-plugin`) **must** be
published to Maven Local first before standalone submodule builds pick up new
convention plugins, catalog entries, or platform version constraints:

```bash
make publish-core/iridium-gradle
```

## Convention Plugins & Build Flags

All framework/component/extension/devtool repos consume the convention plugins
from `core/iridium-gradle/iridium-conventions`:

| Plugin | Effect |
| --- | --- |
| `iridium.settings` | Applies Foojay toolchain resolver, defines `iridiumLibs` version catalog (`io.iridium4j:iridium-catalog`), enables `mavenLocal()` unless `-Piridium.local=false` or `CI=true`, and automatically adds Lombok (`compileOnly`, `annotationProcessor`, `testCompileOnly`, `testAnnotationProcessor`) to every Java project (including apps). |
| `iridium.java` | Applies `java-library`, Java 25 toolchain, UTF-8, `-parameters`, Lombok on main & test compile/annotationProcessor paths. |
| `iridium.test` | Configures JUnit Jupiter (`6.1.3`), Mockito (`5.24.0`), JaCoCo (`0.8.15`) XML reports, and root `covered` task writing `img/coverage.json`. |
| `iridium.publish` | Sets group `io.iridium4j`, `-PreleaseVersion` override (default `27.0.0`), `sourcesJar`, `artifacts.int.yyuh.de` Maven repo, and `pushLocal` alias for `publishToMavenLocal`. |

Useful Gradle properties:

- `-Piridium.local=false` — disable `mavenLocal()` (matches CI behavior).
- `-Piridium.catalog.version=<ver>` — override the `iridium-catalog` version in
  `iridium.settings`.
- `-PreleaseVersion=<ver>` — override artifact version during local or release
  builds.

## Verification

1. Run targeted unit tests for the changed module (e.g.,
   `(cd core/iridium-framework && ./gradlew :iridium-core:test)`).
2. Publish upstream changes with `make publish-<path>` when testing standalone
   consumers.
3. Run downstream consumer tests, including `components/iridium-web-undertow`
   (skipped by `testAll`) and `demos/iridium-demo-tasks`.
4. Check `git status` at root and in each modified submodule to confirm no
   unintended files or dirty submodule pointers remain.
