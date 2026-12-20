# Iridium demo-tasks benchmark suite

A reproducible benchmark comparing the same task-manager service implemented with:

- **Iridium** — `demos/iridium-demo-tasks` (the reference demo)
- **Micronaut** — `benchmarks/apps/micronaut-demo-tasks`
- **Quarkus** — `benchmarks/apps/quarkus-demo-tasks`
- **Spring Boot** — `benchmarks/apps/springboot-demo-tasks`

All four apps expose the same API, validation rules, HTML escaping, XML endpoint,
asynchronous audit events via their framework event mechanism, health endpoint,
and in-memory task store.

The suite builds the apps, verifies API parity, measures cold startup time and
memory footprint, runs an `oha` load sweep across scenarios and concurrency
levels, and automatically generates raw JSON/CSV results, PNG charts, and a
Markdown report.

## Prerequisites

- **Java 25** on `PATH` (or `JAVA_HOME` pointing to it)
- **`uv`** (https://docs.astral.sh/uv/) to run the benchmark script; `uv` installs
  the Python plotting dependencies automatically
- **`oha`** load generator (https://github.com/hatoo/oha)
  - If `oha` is on `PATH`, it is used directly.
  - If `oha` is not installed but `nix` is available, the script automatically
    resolves `nixpkgs#oha` via `nix build`.
- Optional: `taskset` (util-linux) for CPU pinning. Pinning is enabled
  automatically when `taskset` is available and at least 8 logical CPUs are
  available; server and load generator get disjoint 4-CPU sets.

A fully pinned example environment:

```bash
nix shell nixpkgs#oha nixpkgs#uv --command uv run benchmarks/bench.py --quick
```

## Quick start

From the repository root:

```bash
# Fast smoke benchmark (concurrency 1,16; 1s load; 1 round; 2 startup runs)
uv run benchmarks/bench.py --quick

# Default benchmark (concurrency 1,16,64; 2s load; 2s warmup; 3 rounds; 5 startup runs)
uv run benchmarks/bench.py

# Re-run only measurements against existing build artifacts
uv run benchmarks/bench.py --skip-build --output benchmarks/results/latest
```

The default output directory is `benchmarks/results/latest/`.

## What is measured

| Metric | How |
| --- | --- |
| Startup time | Process launch to first successful `HTTP 200` on `GET /api/tasks`, repeated cold starts, alternating app order |
| RSS after startup | `/proc/<pid>/status` `VmRSS` once ready |
| Peak RSS after load | Maximum `VmRSS` observed during the load scenarios |
| Artifact size | Fat/shadow jar size (Iridium, Micronaut, Spring Boot) or the whole Quarkus fast-jar directory |
| Throughput | `oha` `requestsPerSec` |
| Latency | `oha` average, p50, p90, p99, p99.9, max (ms) |
| Time per request | Effective service cost `1000 / requestsPerSec` |
| Valid responses | Fraction of responses matching the scenario's expected status code |

### Scenarios

Default scenarios:

- `list_tasks` — `GET /api/tasks` (JSON list of 3 seeded tasks)
- `get_task` — `GET /api/tasks/1` (single task lookup)
- `list_tasks_xml` — `GET /api/tasks/xml` (XML serialization)
- `update_task` — `PUT /api/tasks` (JSON validation, HTML escaping, storage, async event; repeatedly updates task 1 so the store does not grow)

Optional scenarios:

- `create_task` — `POST /api/tasks` (creates tasks; uses a fresh JVM and warmup per measurement because the in-memory store grows)
- `health` — `GET /actuator/health` (not in default set because framework health payloads differ)
- `audit` — `GET /api/audit?limit=20` (only seeded audit entries exist on a fresh process)

### Parity verification

Before timing, each app is started on a fresh process and checked for:

- `GET /api/tasks` shape, seeded data, `X-Request-Id` header
- filtering by `completed` and `priority`
- single task lookup and `404`
- XML response
- health endpoint
- create with HTML escaping + `201`/`Location`
- validation failure `400` with structured `violations`
- update, complete, delete lifecycle and `404` after delete
- asynchronous audit events (`CREATED`, `UPDATED`, `COMPLETED`, `DELETED`)

If any parity check fails, the script exits non-zero and writes the failing
details to `results.json`.

## Outputs

Each run writes into the output directory:

```text
results/latest/
  report.md          # human-readable report with embedded charts and tables
  results.json       # complete structured metadata, config, parity checks, raw + aggregate results
  results.csv        # normalized per-run load measurements
  plots/
    startup_time.png
    memory_rss.png
    artifact_size.png
    overview.png
    scenario_<scenario>.png
  raw/oha/...        # raw oha JSON output per measurement
  logs/              # build, startup, parity, and server logs
```

## CLI options

```text
--apps iridium,micronaut,quarkus,springboot
--scenarios list_tasks,get_task,list_tasks_xml,update_task
--concurrency 1,16,64
--duration 2              # seconds per timed oha measurement
--warmup 2                # discarded warmup per app/scenario process (at max concurrency)
--rounds 3                # timed rounds; report uses medians
--startup-repeats 5       # cold starts per app for startup time
--max-tasks 1000000       # in-memory store capacity for write/create tests
--jvm-args "-Xms256m -Xmx512m -XX:+UseG1GC"
--server-cpus 0-3         # auto-picked from available CPUs by default
--client-cpus 4-7
--no-pin                  # disable taskset pinning
--output benchmarks/results/latest
--skip-build
--skip-parity
--quick
--no-plots
```

## Reproducibility notes and fairness

- Every app runs with the same JVM binary and JVM flags.
- All apps run with framework/app logging at `ERROR` during benchmarks to avoid
  stdout logging dominating the load numbers (for example, per-request middleware
  logs and audit-event logs are suppressed; real errors would still be captured in
  the server logs).
- Each app/scenario runs in a fresh JVM with a discarded warmup phase before
  timed rounds; even rounds reverse concurrency order.
- `oha` runs with `-r 0` (no redirect following) so the `Location` header on
  `201 Created` does not affect POST measurements, and `-w` to wait for
  in-flight requests after the deadline.
- Framework defaults are intentionally left at their normal idiomatic settings
  (Undertow for Iridium, Netty for Micronaut, Vert.x/RESTEasy Reactive for
  Quarkus, Tomcat for Spring Boot). No JVM tuning, native images, AOT-specific
  flags, or framework-specific tricks are applied.
- During benchmark development, sustained load exposed an Undertow direct-buffer
  accumulation in `components/iridium-web-undertow`: Undertow's default
  `DefaultByteBufferPool` caches buffers in thread locals (4 per thread), while
  Iridium dispatches each request to a fresh virtual thread, so buffers piled up
  until direct memory was exhausted under high concurrency. `UndertowWebServer`
  now configures a shared `DefaultByteBufferPool` with no thread-local cache
  (`threadLocalCacheSize = 0`, bounded pool size), which fixes the leak and is
  included in the benchmark build.
- Iridium's web hot path was also optimized after profiling showed allocation and
  dispatch overhead: lazy request-header lookup, no path splitting for exact
  routes, nested exact-route lookup without per-request key concatenation, lighter
  response building/serialization, cached response header names, and Undertow
  handlers without a request body now run inline on the IO thread (body-reading
  handlers still dispatch to virtual threads). Bodyless handlers that may block
  can be marked with `@Blocking` (directly, on a controller class, or through a
  meta-annotation), or every route can be forced off the IO thread with the
  `iridium.server.offload-all` config property (`true` in `application.yml`,
  `IRIDIUM_SERVER_OFFLOAD_ALL=true`, `--iridium.server.offload-all=true`, or the
  equivalent JVM system property).
- The `update_task` write scenario exercises the full request path including
  validation, HTML escaping, storage, and async event publication. Framework
  async-event/queue policies differ under sustained overload (for example,
  Iridium's bounded `EventBus` can shed events while logging a warning, which is
  suppressed at `ERROR` benchmark logging), so write results include each
  framework's own back-pressure behavior.
- Benchmarks run over loopback on one machine. CPU frequency scaling, other
  running processes, JIT warmup, and kernel scheduling all affect absolute
  numbers; use repeated runs and relative comparisons.

## Building apps manually

```bash
# Iridium reference app
(cd demos/iridium-demo-tasks && ./gradlew shadowJar -x test)

# Micronaut port
(cd benchmarks/apps/micronaut-demo-tasks && ./gradlew shadowJar -x test)

# Quarkus port
(cd benchmarks/apps/quarkus-demo-tasks && ./gradlew build -x test)

# Spring Boot port
(cd benchmarks/apps/springboot-demo-tasks && ./gradlew bootJar -x test)
```
