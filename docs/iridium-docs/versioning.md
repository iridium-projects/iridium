# Versioning

All Iridium projects use **Feature-driven Calendar Versioning** (`YY.RELEASE.PATCH`) and maintain a `CHANGELOG.md` based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/).

## Format

```text
YY.RELEASE.PATCH
```

| Segment | Meaning |
|---|---|
| `YY` | Two-digit calendar year of the release (e.g., `27` for 2027, `28` for 2028). |
| `RELEASE` | Feature release counter within that calendar year, starting at `0` for the initial baseline (`27.0.0`) and incrementing with each feature release (`27.1.0`, `27.2.0`, …). Resets when the calendar year rolls over. |
| `PATCH` | Independent bugfix release counter, starting at `0` for each feature release and incrementing for bugfixes (`27.1.1`, `27.1.2`, …). |

Development builds may append a pre-release or snapshot qualifier such as `-SNAPSHOT` (e.g., `27.0.0-SNAPSHOT`).

## Philosophy

- **Releases are driven by completed features.** A new `RELEASE` is cut when a feature or set of features is ready.
- **No fixed release dates.** Releases happen on merit, not on a recurring calendar schedule.
- **No artificial deadlines.** Quality and completeness take precedence over hitting a date.
- **Independent bugfix releases.** Fixes can ship immediately by incrementing `PATCH` without waiting for the next feature release.
- **Transparent breaking changes.** Breaking changes are explicitly documented in `CHANGELOG.md` under `### Changed` or `### Removed` with a `**BREAKING:**` prefix and migration notes where needed.
- **Year rollover resets the release counter.** The first release of a new calendar year resets `RELEASE` and `PATCH` (e.g., `27.x.y` → `28.0.0`).

## Changelog convention

Every project root contains a `CHANGELOG.md` following Keep a Changelog 1.1.0 with an `## [Unreleased]` section and the standard categories:

- `Added` — new features
- `Changed` — changes in existing functionality (prefix breaking changes with `**BREAKING:**`)
- `Deprecated` — soon-to-be removed features
- `Removed` — removed features (prefix breaking removals with `**BREAKING:**`)
- `Fixed` — bug fixes
- `Security` — vulnerability fixes
