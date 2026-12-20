# Iridium demo-tasks benchmark report

Generated: 2026-12-20 03:26:24 UTC

## Environment

- **CPU:** 11th Gen Intel(R) Core(TM) i5-11400 @ 2.60GHz (12 logical CPUs)
- **Memory:** 31.2 GiB
- **Kernel:** Linux-7.3.8-x86_64-with-glibc2.42
- **Java:** openjdk version "25.0.5.1" 2026-11-17
- **Load generator:** oha 1.14.0
- **JVM args (all apps):** `-Xms256m -Xmx512m -XX:+UseG1GC`
- **Server CPU affinity:** `0,1,2,3`
- **Load generator CPU affinity:** `4,5,6,7`
- **Git commit:** `9e155ee` (dirty worktree)
- **Config:** concurrency=[1, 16, 64], duration=2.0s/point, warmup=2.0s, rounds=3, startup_repeats=5, max_tasks=1000000

## Methodology

- Each framework runs an equivalent `iridium-demo-tasks` port (same routes, payloads, validation, HTML escaping, XML response, event/audit behavior, and in-memory store).
- The benchmark suite first verifies API parity for every app on a fresh process (status codes, payloads, validation, XML, health, audit events).
- **Startup time** is measured from process launch to the first successful HTTP 200 response from `GET /api/tasks`. Repeated runs alternate app order; fresh processes are used.
- **Load tests** use `oha` in closed-loop mode (`-z` duration, `-c` connections, `-w`, `-r 0` so the `Location` header on `201 Created` is not followed as a redirect). Each app/scenario gets a fresh process and a discarded warmup run before timed rounds. When `taskset` is available and enough CPUs exist, server and load generator are pinned to separate CPU sets.
- **Time per request** is the effective service cost `1000 / throughput_rps`; **average latency** and **p99** are measured per request by `oha`.
- Reported load metrics are medians over rounds; startup metrics are medians over repeated cold starts.

## API parity verification

| Framework | Result | Checks | Duration |
|---|---|---|---|
| Iridium | PASS | 16/16 | 1.02s |
| Micronaut | PASS | 16/16 | 1.50s |
| Quarkus | PASS | 16/16 | 1.58s |
| Spring Boot | PASS | 16/16 | 4.39s |

## Startup, memory, and artifact size

| Framework | Startup median (ms) | Mean (ms) | Min (ms) | Max (ms) | RSS ready (MiB) | Peak RSS after load (MiB) | Artifact (MiB) |
|---|---|---|---|---|---|---|---|
| Iridium | 646.9 | 694.4 | 638.2 | 812.6 | 127.2 | 320.7 | 15.6 |
| Micronaut | 1041.5 | 1193.3 | 1015.5 | 1715.5 | 193.2 | 351.1 | 13.8 |
| Quarkus | 1268.9 | 1255.4 | 1116.3 | 1403.8 | 187.6 | 372.3 | 22.2 |
| Spring Boot | 3311.7 | 3099.5 | 2685.6 | 3463.5 | 361.4 | 435.4 | 24.4 |

![startup_time](plots/startup_time.png)

![memory_rss](plots/memory_rss.png)

![artifact_size](plots/artifact_size.png)

## Load results

### GET /api/tasks — JSON list of seeded tasks (3 tasks)

| Framework | Concurrency | Throughput (req/s) | Avg latency (ms) | p50 (ms) | p90 (ms) | p99 (ms) | p99.9 (ms) | Max (ms) | Time/request (ms) | Valid responses |
|---|---|---|---|---|---|---|---|---|---|---|
| Iridium | 1 | 33,891 | 0.028 | 0.022 | 0.034 | 0.082 | 0.614 | 3.192 | 0.0295 | 100.0% |
| Iridium | 16 | 200,656 | 0.078 | 0.060 | 0.125 | 0.390 | 1.667 | 5.932 | 0.0050 | 100.0% |
| Iridium | 64 | 234,613 | 0.270 | 0.226 | 0.449 | 1.182 | 3.583 | 10.766 | 0.0043 | 100.0% |
| Micronaut | 1 | 30,006 | 0.032 | 0.025 | 0.039 | 0.096 | 0.750 | 6.525 | 0.0333 | 100.0% |
| Micronaut | 16 | 177,481 | 0.088 | 0.068 | 0.132 | 0.561 | 2.039 | 8.902 | 0.0056 | 100.0% |
| Micronaut | 64 | 184,914 | 0.343 | 0.288 | 0.549 | 1.610 | 4.084 | 18.126 | 0.0054 | 100.0% |
| Quarkus | 1 | 20,970 | 0.046 | 0.037 | 0.054 | 0.180 | 1.014 | 4.512 | 0.0477 | 100.0% |
| Quarkus | 16 | 120,475 | 0.131 | 0.097 | 0.234 | 0.668 | 1.457 | 6.067 | 0.0083 | 100.0% |
| Quarkus | 64 | 119,173 | 0.533 | 0.252 | 1.221 | 3.949 | 8.662 | 20.528 | 0.0084 | 100.0% |
| Spring Boot | 1 | 13,439 | 0.072 | 0.062 | 0.090 | 0.247 | 0.778 | 2.798 | 0.0744 | 100.0% |
| Spring Boot | 16 | 51,186 | 0.310 | 0.205 | 0.498 | 2.051 | 6.014 | 13.064 | 0.0195 | 100.0% |
| Spring Boot | 64 | 65,896 | 0.966 | 0.869 | 1.424 | 2.968 | 7.164 | 20.172 | 0.0152 | 100.0% |

![list_tasks](plots/scenario_list_tasks.png)

### GET /api/tasks/1 — Single task lookup and JSON serialization

| Framework | Concurrency | Throughput (req/s) | Avg latency (ms) | p50 (ms) | p90 (ms) | p99 (ms) | p99.9 (ms) | Max (ms) | Time/request (ms) | Valid responses |
|---|---|---|---|---|---|---|---|---|---|---|
| Iridium | 1 | 35,384 | 0.027 | 0.021 | 0.034 | 0.073 | 0.370 | 1.433 | 0.0283 | 100.0% |
| Iridium | 16 | 159,238 | 0.099 | 0.069 | 0.151 | 0.449 | 2.453 | 6.353 | 0.0063 | 100.0% |
| Iridium | 64 | 247,754 | 0.256 | 0.200 | 0.416 | 1.546 | 4.008 | 12.761 | 0.0040 | 100.0% |
| Micronaut | 1 | 27,383 | 0.035 | 0.029 | 0.044 | 0.106 | 0.590 | 5.978 | 0.0365 | 100.0% |
| Micronaut | 16 | 146,051 | 0.107 | 0.077 | 0.150 | 0.526 | 3.334 | 6.826 | 0.0068 | 100.0% |
| Micronaut | 64 | 187,169 | 0.339 | 0.306 | 0.532 | 1.124 | 3.768 | 13.048 | 0.0053 | 100.0% |
| Quarkus | 1 | 19,838 | 0.049 | 0.037 | 0.054 | 0.274 | 1.610 | 7.302 | 0.0504 | 100.0% |
| Quarkus | 16 | 119,644 | 0.132 | 0.098 | 0.231 | 0.684 | 1.482 | 8.021 | 0.0084 | 100.0% |
| Quarkus | 64 | 131,734 | 0.482 | 0.256 | 1.064 | 3.457 | 6.978 | 14.296 | 0.0076 | 100.0% |
| Spring Boot | 1 | 12,124 | 0.080 | 0.073 | 0.102 | 0.251 | 0.955 | 4.568 | 0.0825 | 100.0% |
| Spring Boot | 16 | 42,374 | 0.375 | 0.252 | 0.553 | 2.976 | 7.101 | 16.072 | 0.0236 | 100.0% |
| Spring Boot | 64 | 45,646 | 1.395 | 1.196 | 2.086 | 4.603 | 7.595 | 14.494 | 0.0219 | 100.0% |

![get_task](plots/scenario_get_task.png)

### GET /api/tasks/xml — XML serialization of the task list

| Framework | Concurrency | Throughput (req/s) | Avg latency (ms) | p50 (ms) | p90 (ms) | p99 (ms) | p99.9 (ms) | Max (ms) | Time/request (ms) | Valid responses |
|---|---|---|---|---|---|---|---|---|---|---|
| Iridium | 1 | 13,411 | 0.072 | 0.040 | 0.084 | 0.889 | 3.202 | 7.634 | 0.0746 | 100.0% |
| Iridium | 16 | 128,992 | 0.122 | 0.084 | 0.187 | 1.097 | 3.171 | 10.213 | 0.0078 | 100.0% |
| Iridium | 64 | 136,372 | 0.465 | 0.299 | 0.835 | 3.611 | 7.446 | 15.726 | 0.0073 | 100.0% |
| Micronaut | 1 | 17,586 | 0.055 | 0.038 | 0.067 | 0.413 | 1.953 | 5.961 | 0.0569 | 100.0% |
| Micronaut | 16 | 131,461 | 0.119 | 0.081 | 0.160 | 1.143 | 3.775 | 10.915 | 0.0076 | 100.0% |
| Micronaut | 64 | 157,546 | 0.402 | 0.327 | 0.639 | 2.476 | 4.703 | 14.634 | 0.0063 | 100.0% |
| Quarkus | 1 | 20,373 | 0.047 | 0.037 | 0.058 | 0.189 | 1.312 | 6.284 | 0.0491 | 100.0% |
| Quarkus | 16 | 113,053 | 0.139 | 0.101 | 0.240 | 0.799 | 2.788 | 8.302 | 0.0088 | 100.0% |
| Quarkus | 64 | 109,508 | 0.578 | 0.276 | 1.405 | 4.328 | 7.576 | 19.999 | 0.0091 | 100.0% |
| Spring Boot | 1 | 6,302 | 0.155 | 0.086 | 0.207 | 1.629 | 3.625 | 12.870 | 0.1587 | 100.0% |
| Spring Boot | 16 | 13,428 | 1.184 | 0.822 | 2.591 | 5.900 | 8.498 | 15.030 | 0.0745 | 100.0% |
| Spring Boot | 64 | 30,371 | 2.098 | 1.608 | 4.034 | 7.553 | 19.226 | 44.752 | 0.0329 | 100.0% |

![list_tasks_xml](plots/scenario_list_tasks_xml.png)

### PUT /api/tasks — Update task: JSON validation, HTML escaping, storage, async event

| Framework | Concurrency | Throughput (req/s) | Avg latency (ms) | p50 (ms) | p90 (ms) | p99 (ms) | p99.9 (ms) | Max (ms) | Time/request (ms) | Valid responses |
|---|---|---|---|---|---|---|---|---|---|---|
| Iridium | 1 | 20,291 | 0.047 | 0.036 | 0.061 | 0.187 | 1.565 | 5.057 | 0.0493 | 100.0% |
| Iridium | 16 | 83,126 | 0.190 | 0.078 | 0.273 | 3.084 | 4.572 | 10.997 | 0.0120 | 100.0% |
| Iridium | 64 | 79,402 | 0.801 | 0.324 | 2.109 | 5.892 | 9.930 | 18.686 | 0.0126 | 100.0% |
| Micronaut | 1 | 11,323 | 0.086 | 0.061 | 0.115 | 0.665 | 2.021 | 5.292 | 0.0883 | 100.0% |
| Micronaut | 16 | 64,046 | 0.247 | 0.146 | 0.364 | 2.411 | 4.369 | 8.385 | 0.0156 | 100.0% |
| Micronaut | 64 | 69,659 | 0.913 | 0.673 | 1.591 | 4.386 | 6.978 | 14.484 | 0.0144 | 100.0% |
| Quarkus | 1 | 11,148 | 0.087 | 0.068 | 0.125 | 0.346 | 1.783 | 4.432 | 0.0897 | 100.0% |
| Quarkus | 16 | 47,213 | 0.336 | 0.286 | 0.515 | 1.335 | 3.266 | 6.905 | 0.0212 | 100.0% |
| Quarkus | 64 | 37,992 | 1.675 | 1.113 | 3.857 | 8.307 | 14.983 | 23.756 | 0.0263 | 100.0% |
| Spring Boot | 1 | 6,577 | 0.149 | 0.102 | 0.196 | 1.087 | 4.046 | 5.493 | 0.1521 | 100.0% |
| Spring Boot | 16 | 27,443 | 0.580 | 0.391 | 1.029 | 3.506 | 6.323 | 13.084 | 0.0364 | 100.0% |
| Spring Boot | 64 | 22,845 | 2.788 | 2.379 | 4.382 | 9.785 | 26.656 | 58.864 | 0.0438 | 100.0% |

![update_task](plots/scenario_update_task.png)

## Overview

![overview](plots/overview.png)

## Raw data

- `results.json` — complete structured results, config, metadata, and aggregates
- `results.csv` — normalized per-run load measurements
- `raw/oha/...` — raw `oha` JSON output per measurement
- `logs/` — build, startup, parity, and load server logs

> Note: benchmarks run over loopback on a shared machine and are sensitive to CPU frequency scaling, background processes, JIT warmup, and kernel scheduling. Use the provided scripts to reproduce locally and compare relative numbers rather than treating a single run as absolute.
