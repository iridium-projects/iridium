---
name: iridium-docs-and-release
description: >-
  Maintains Iridium documentation (docs/iridium-docs and Docusaurus docs-site),
  Keep a Changelog entries, CalVer versioning, dev/* and release/* branch
  conventions, and Woodpecker CI pipelines. Use when editing docs, cutting a
  release or dev snapshot, or debugging CI, SonarQube, Trivy, or coverage badges.
---

# Iridium Docs, Versioning & Release

## Documentation Site

- Markdown source files live in `docs/iridium-docs/`.
- Docusaurus (`3.10.2`) lives in `docs/docs-site/` (`docs.path: '../iridium-docs'`,
  `routeBasePath: '/'`). Static landing page is `docs/iridium-page/`.
- `docs/docs-site/docusaurus.config.ts` sets `onBrokenLinks: 'throw'` and
  `onBrokenMarkdownLinks: 'throw'`, so broken links fail the build.
- **New pages:** Register the doc ID in `docs/docs-site/sidebars.ts`.

Verify docs changes:

```bash
(cd docs/docs-site && npm run typecheck && npm run build)
```

### Known Code-vs-Docs Drift Checklist

Always check the actual source before copying API details from older docs:

- `@Service` in older docs has been renamed to `@ServiceProvider`
  (`cc.asylum.iridium.codegen.ServiceProvider`).
- `@Register` now supports `inherited = true`.
- `core/iridium-framework/iridium-data` is split into `iridium-data-entity`,
  `iridium-data-migration`, `iridium-data-specification`, and
  `iridium-data-repository`; `iridium-cache` and `core/iridium-devtools`
  (`iridium-hot-reloading`, `iridium-bean-graph`, `iridium-openapi-generator`)
  are present.
- `Slots.kt` includes `websocket` alongside `web-server`, `json`, and `xml`.
- Convention publishing URL is
  `https://artifacts.int.yyuh.de/repository/maven-{releases,snapshots}` (older
  docs still mention `nexus.int.yyuh.de`).

## Versioning & Changelog Convention

Per [docs/iridium-docs/versioning.md](../../../docs/iridium-docs/versioning.md):

- **Feature-driven CalVer:** `YY.RELEASE.PATCH` (currently `27.0.0`; optional
  `-SNAPSHOT` for dev builds). `RELEASE` resets on year rollover.
- **Changelog:** Keep a Changelog 1.1.0 in each project root `CHANGELOG.md`
  with an `## [Unreleased]` section and categories `Added`, `Changed`,
  `Deprecated`, `Removed`, `Fixed`, `Security`.
- Prefix breaking changes in `Changed` or `Removed` with `**BREAKING:**` and
  include migration notes.

## Woodpecker CI & Release Pipelines

Defined under `<repo>/.woodpecker/`:

| Pipeline | Trigger | Version Handling | Steps |
| --- | --- | --- | --- |
| `ci.yaml` | Manual on non-`release/*`, non-`dev/*` | Default | `assemble` -> `test jacocoTestReport` -> `sonar-scanner` -> `trivy` -> `./gradlew covered` -> bot commit/push `img/coverage.json` |
| `dev-release.yaml` | Manual on `dev/<version>` | Appends `-SNAPSHOT` if absent | `version` -> `assemble` -> `test` -> `sonar` -> `trivy` -> `publish -PreleaseVersion=<version>` |
| `release.yaml` | Manual on `release/<version>` | **Rejects** `-SNAPSHOT` | `version` -> `assemble` -> `test` -> `sonar` -> `trivy` -> `publish -PreleaseVersion=<version>` |

- **Trivy gate:** `trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL --exit-code 1` (skips `.git`, `.gradle`, `node_modules`).
- **Skip flags in `ci.yaml`:** Env vars `SKIP_TESTS`, `SKIP_SONAR`, `SKIP_VULN`,
  `SKIP_COVERAGE` (`"true"`), or commit message markers `[skip tests]`,
  `[skip sonar]`, `[skip vuln]`, `[skip coverage]`.
- **Publishing credentials:** `artifactsUsername`/`artifactsPassword` (fallback
  `nexusUsername`/`nexusPassword` or `ARTIFACTS_USERNAME`/`ARTIFACTS_PASSWORD`
  env vars; CI injects `ORG_GRADLE_PROJECT_nexusUsername`/`nexusPassword`).

## Verification

- Docs edits: `(cd docs/docs-site && npm run typecheck && npm run build)` exits 0.
- Local release dry-run: `./gradlew assemble test -PreleaseVersion=<version>` in
  the target repo.
- Coverage badge check: `./gradlew covered` writes `img/coverage.json`.
