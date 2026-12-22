---
name: iridium-benchmarking
description: >-
  Runs and analyzes the multi-framework demo-tasks benchmark suite comparing
  Iridium, Micronaut, Quarkus, and Spring Boot, and enforces API parity across
  the four apps. Use when modifying benchmarks/, optimizing Iridium's request
  hot path, or changing demos/iridium-demo-tasks.
---

# Iridium Benchmarking

The suite in [benchmarks/](../../../benchmarks/README.md) builds four parity
implementations, verifies behavioral parity, measures cold startup time and RSS,
and runs `oha` load sweeps with generated reports and charts.

## The Four Parity Apps

- **Iridium** (reference): `demos/iridium-demo-tasks`
- **Micronaut**: `benchmarks/apps/micronaut-demo-tasks`
- **Quarkus**: `benchmarks/apps/quarkus-demo-tasks`
- **Spring Boot**: `benchmarks/apps/springboot-demo-tasks`

**Parity invariant:** Any change to routes, payload shapes, validation rules,
`400` violation payloads, HTML escaping, XML responses, `X-Request-Id`, health
endpoints, or async audit events in `demos/iridium-demo-tasks` **must** be
mirrored in the other three apps, or `bench.py` parity verification will exit
non-zero.

## Prerequisites & Running

Required: Java 25, `uv`, and `oha` (auto-resolved via `nix build nixpkgs#oha`
when `nix` is available). Optional: `taskset` (auto-enables disjoint 4+4 CPU
pinning on hosts with >=8 logical CPUs).

```bash
# Pinned Nix shell smoke run
nix shell nixpkgs#oha nixpkgs#uv --command uv run benchmarks/bench.py --quick

# Fast smoke benchmark (concurrency 1,16; 1s load; 1 round; 2 startup runs)
uv run benchmarks/bench.py --quick

# Full benchmark (concurrency 1,16,64; 2s load; 2s warmup; 3 rounds; 5 startup runs)
uv run benchmarks/bench.py

# Target specific apps / scenarios or reuse built artifacts
uv run benchmarks/bench.py --apps iridium,quarkus --scenarios list_tasks,update_task
uv run benchmarks/bench.py --skip-build --output benchmarks/results/latest
```

Default scenarios: `list_tasks`, `get_task`, `list_tasks_xml`, `update_task`.
Optional scenarios: `create_task`, `health`, `audit`.

Manual artifact builds:

```bash
(cd demos/iridium-demo-tasks && ./gradlew shadowJar -x test)
(cd benchmarks/apps/micronaut-demo-tasks && ./gradlew shadowJar -x test)
(cd benchmarks/apps/quarkus-demo-tasks && ./gradlew build -x test)
(cd benchmarks/apps/springboot-demo-tasks && ./gradlew bootJar -x test)
```

## Reading Results & Parity Failures

Outputs land in `benchmarks/results/latest/`:

- `report.md` — summary tables and embedded charts (medians across rounds)
- `results.json` — metadata, config, parity checks, raw + aggregate stats
- `results.csv` — normalized per-run measurements
- `plots/` — `startup_time.png`, `memory_rss.png`, `artifact_size.png`, `overview.png`, `scenario_<name>.png`
- `raw/oha/` and `logs/` — raw `oha` JSON and build/startup/parity/server logs

If parity fails, inspect the failing assertions in `results.json` and the app
server logs under `logs/`.

## Fairness Rules & Known Hot-Path Lessons

- All apps run identical JVM binary/flags (`-Xms256m -Xmx512m -XX:+UseG1GC` by
  default) and `ERROR`-level logging during benchmarks.
- Each app/scenario starts a fresh JVM with discarded warmup; `oha` runs with
  `-r 0` (no redirect following) and `-w` (wait for in-flight requests).
- **Undertow direct-buffer lesson:** `DefaultByteBufferPool`'s default
  thread-local cache (4/thread) leaks direct memory when requests run on fresh
  virtual threads. `UndertowWebServer` must keep `threadLocalCacheSize = 0` with
  a bounded shared pool.
- **Bodyless dispatch lesson:** Handlers without a request body run inline on
  the Undertow IO thread (body-reading handlers offload to virtual threads).
  Mark blocking bodyless handlers with `@Blocking` or set
  `iridium.server.offload-all=true`.
- **EventBus back-pressure:** During sustained `update_task` overload,
  Iridium's bounded `EventBus` can shed events (warning suppressed at `ERROR`
  log level). Account for this when interpreting write throughput.

## Verification

1. Run `uv run benchmarks/bench.py --quick` **without** `--skip-parity` and
   confirm exit code `0`.
2. Compare median RPS, p50/p99 latency, startup time, and RSS in
   `benchmarks/results/latest/report.md` and `results.json`.
