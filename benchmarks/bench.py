#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8"]
# ///
"""Reproducible benchmark suite for iridium-demo-tasks and its framework ports.

The suite builds (optionally) four equivalent task-manager services written with
Iridium, Micronaut, Quarkus, and Spring Boot, verifies API parity, measures cold
startup time, resident memory, artifact size, and runs an `oha` load sweep across
multiple scenarios and concurrency levels. It writes raw JSON results, CSV data,
a Markdown report, and PNG charts.

Run it with `uv`:

    uv run benchmarks/bench.py --quick
    uv run benchmarks/bench.py --output benchmarks/results/latest
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import platform
import random
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BENCH_DIR = Path(__file__).resolve().parent
ROOT = BENCH_DIR.parent

APP_ORDER = ["iridium", "micronaut", "quarkus", "springboot"]
COLORS = {
    "iridium": "#7c3aed",
    "micronaut": "#2563eb",
    "quarkus": "#db2777",
    "springboot": "#16a34a",
}
DISPLAY_NAMES = {
    "iridium": "Iridium",
    "micronaut": "Micronaut",
    "quarkus": "Quarkus",
    "springboot": "Spring Boot",
}

SCENARIOS = {
    "list_tasks": {
        "method": "GET",
        "path": "/api/tasks",
        "expected_status": 200,
        "title": "GET /api/tasks",
        "description": "JSON list of seeded tasks (3 tasks)",
    },
    "get_task": {
        "method": "GET",
        "path": "/api/tasks/1",
        "expected_status": 200,
        "title": "GET /api/tasks/1",
        "description": "Single task lookup and JSON serialization",
    },
    "list_tasks_xml": {
        "method": "GET",
        "path": "/api/tasks/xml",
        "expected_status": 200,
        "title": "GET /api/tasks/xml",
        "description": "XML serialization of the task list",
    },
    "health": {
        "method": "GET",
        "path": "/actuator/health",
        "expected_status": 200,
        "title": "GET /actuator/health",
        "description": "Actuator/health endpoint",
    },
    "update_task": {
        "method": "PUT",
        "path": "/api/tasks",
        "expected_status": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {
                "id": 1,
                "title": "Benchmark task",
                "description": "Updated during the Iridium benchmark suite",
                "priority": "MEDIUM",
                "completed": False,
            }
        ),
        "title": "PUT /api/tasks",
        "description": "Update task: JSON validation, HTML escaping, storage, async event",
    },
    "create_task": {
        "method": "POST",
        "path": "/api/tasks",
        "expected_status": 201,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(
            {
                "title": "Benchmark task",
                "description": "Created during the Iridium benchmark suite",
                "priority": "MEDIUM",
            }
        ),
        "title": "POST /api/tasks",
        "description": "Create task (grows the in-memory store; fresh JVM per measurement)",
        "destructive": True,
    },
}

DEFAULT_SCENARIOS = ["list_tasks", "get_task", "list_tasks_xml", "update_task"]

APP_SPECS = {
    "iridium": {
        "dir": ROOT / "demos" / "iridium-demo-tasks",
        "build": ["./gradlew", "shadowJar", "-x", "test", "--console=plain", "-q"],
    },
    "micronaut": {
        "dir": BENCH_DIR / "apps" / "micronaut-demo-tasks",
        "build": ["./gradlew", "shadowJar", "-x", "test", "--console=plain", "-q"],
    },
    "quarkus": {
        "dir": BENCH_DIR / "apps" / "quarkus-demo-tasks",
        "build": ["./gradlew", "build", "-x", "test", "--console=plain", "-q"],
    },
    "springboot": {
        "dir": BENCH_DIR / "apps" / "springboot-demo-tasks",
        "build": ["./gradlew", "bootJar", "-x", "test", "--console=plain", "-q"],
    },
}


def log(message: str) -> None:
    print(f"[bench] {message}", flush=True)


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def expand_jvm_args(raw: str) -> list[str]:
    return [part for part in raw.split() if part]


def find_java() -> str:
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidate = Path(java_home) / "bin" / "java"
        if candidate.exists():
            return str(candidate)
    java = shutil.which("java")
    if not java:
        raise RuntimeError("java not found on PATH and JAVA_HOME is not set")
    return java


def detect_oha() -> list[str]:
    path = shutil.which("oha")
    if path:
        return [path]
    nix = shutil.which("nix")
    if nix:
        try:
            result = subprocess.run(
                [nix, "build", "nixpkgs#oha", "--no-link", "--print-out-paths"],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode == 0:
                lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                if lines:
                    candidate = Path(lines[-1]) / "bin" / "oha"
                    if candidate.exists():
                        return [str(candidate)]
        except Exception:
            pass
        return [nix, "shell", "nixpkgs#oha", "--command", "oha"]
    raise RuntimeError(
        "oha is not installed. Install it (e.g. `nix shell nixpkgs#oha` or cargo install oha) "
        "or make sure `nix` is available."
    )


def artifact_paths(app: str) -> tuple[Path, int]:
    """Return the runnable artifact path and its on-disk size in bytes."""
    if app == "iridium":
        libs = APP_SPECS["iridium"]["dir"] / "build" / "libs"
        candidates = [p for p in libs.glob("iridium-demo-tasks-*.jar") if not p.name.endswith("-plain.jar")]
        if not candidates:
            raise FileNotFoundError(f"No Iridium shadow jar found in {libs}")
        artifact = max(candidates, key=lambda p: p.stat().st_size)
        return artifact, artifact.stat().st_size
    if app == "micronaut":
        libs = APP_SPECS["micronaut"]["dir"] / "build" / "libs"
        candidates = list(libs.glob("micronaut-demo-tasks-*-all.jar"))
        if not candidates:
            raise FileNotFoundError(f"No Micronaut shadow jar found in {libs}")
        artifact = max(candidates, key=lambda p: p.stat().st_size)
        return artifact, artifact.stat().st_size
    if app == "springboot":
        libs = APP_SPECS["springboot"]["dir"] / "build" / "libs"
        candidates = [p for p in libs.glob("springboot-demo-tasks-*.jar") if not p.name.endswith("-plain.jar")]
        if not candidates:
            raise FileNotFoundError(f"No Spring Boot jar found in {libs}")
        artifact = max(candidates, key=lambda p: p.stat().st_size)
        return artifact, artifact.stat().st_size
    if app == "quarkus":
        app_dir = APP_SPECS["quarkus"]["dir"] / "build" / "quarkus-app"
        runner = app_dir / "quarkus-run.jar"
        if not runner.exists():
            raise FileNotFoundError(f"No Quarkus fast-jar directory found at {app_dir}")
        total = sum(p.stat().st_size for p in app_dir.rglob("*") if p.is_file())
        return app_dir, total
    raise ValueError(f"unknown app {app}")


def build_apps(apps: list[str], out_dir: Path) -> None:
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    for app in apps:
        spec = APP_SPECS[app]
        log_file = logs_dir / f"build-{app}.log"
        log(f"building {app} ({' '.join(spec['build'])})")
        with open(log_file, "w", encoding="utf-8") as handle:
            result = subprocess.run(
                spec["build"],
                cwd=spec["dir"],
                stdout=handle,
                stderr=subprocess.STDOUT,
            )
        if result.returncode != 0:
            tail = log_file.read_text(encoding="utf-8", errors="replace")[-4000:]
            raise RuntimeError(f"build failed for {app}; see {log_file}\n{tail}")


def server_command(
    app: str,
    port: int,
    java: str,
    jvm_args: list[str],
    max_tasks: int,
) -> list[str]:
    artifact, _ = artifact_paths(app)
    base = [java, *jvm_args]
    if app == "iridium":
        return [
            *base,
            "-jar",
            str(artifact),
            f"--iridium.server.port={port}",
            "--iridium.log.root=ERROR",
            f"--tasks.maxTasks={max_tasks}",
        ]
    if app == "micronaut":
        return [
            *base,
            "-jar",
            str(artifact),
            f"--micronaut.server.port={port}",
            "--logger.levels.root=ERROR",
            f"--tasks.max-tasks={max_tasks}",
        ]
    if app == "quarkus":
        return [
            *base,
            f"-Dquarkus.http.port={port}",
            "-Dquarkus.log.level=ERROR",
            "-Dquarkus.banner.enabled=false",
            f"-Dtasks.max-tasks={max_tasks}",
            "-jar",
            str(artifact / "quarkus-run.jar"),
        ]
    if app == "springboot":
        return [
            *base,
            "-jar",
            str(artifact),
            f"--server.port={port}",
            "--spring.main.banner-mode=off",
            "--logging.level.root=ERROR",
            f"--tasks.max-tasks={max_tasks}",
        ]
    raise ValueError(f"unknown app {app}")


def http_request(
    method: str,
    url: str,
    body: Any = None,
    headers: dict[str, str] | None = None,
    timeout: float = 5.0,
) -> tuple[int, dict[str, str], bytes]:
    request_headers = dict(headers or {})
    data: bytes | None = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        elif isinstance(body, bytes):
            data = body
        else:
            raise TypeError(f"unsupported body type {type(body)}")
    request = urllib.request.Request(url, data=data, method=method, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            return (
                int(response.status),
                {key.lower(): value for key, value in response.headers.items()},
                raw,
            )
    except urllib.error.HTTPError as error:
        raw = error.read()
        return (
            int(error.code),
            {key.lower(): value for key, value in error.headers.items()},
            raw,
        )


def json_or_none(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


class AppServer:
    def __init__(
        self,
        app: str,
        port: int,
        log_path: Path,
        java: str,
        jvm_args: list[str],
        max_tasks: int,
        server_prefix: list[str],
    ) -> None:
        self.app = app
        self.port = port
        self.log_path = log_path
        self.java = java
        self.jvm_args = jvm_args
        self.max_tasks = max_tasks
        self.server_prefix = server_prefix
        self.proc: subprocess.Popen[bytes] | None = None
        self.startup_ms: float | None = None
        self.log_handle: Any = None

    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self, timeout: float = 60.0) -> float:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            *self.server_prefix,
            *server_command(self.app, self.port, self.java, self.jvm_args, self.max_tasks),
        ]
        self.log_handle = open(self.log_path, "wb")
        t0 = time.perf_counter()
        self.proc = subprocess.Popen(
            cmd,
            stdout=self.log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        ready_url = f"{self.base_url()}/api/tasks"
        deadline = t0 + timeout
        while time.perf_counter() < deadline:
            if self.proc.poll() is not None:
                tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
                raise RuntimeError(
                    f"{self.app} exited during startup with code {self.proc.returncode}; log:\n{tail}"
                )
            try:
                with urllib.request.urlopen(ready_url, timeout=0.5) as response:
                    if response.status == 200:
                        response.read()
                        self.startup_ms = (time.perf_counter() - t0) * 1000.0
                        return self.startup_ms
            except Exception:
                pass
            time.sleep(0.002)
        tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
        self.stop()
        raise TimeoutError(f"{self.app} did not become ready within {timeout}s; log:\n{tail}")

    def rss_mb(self) -> float:
        if self.proc is None:
            return 0.0
        status = Path(f"/proc/{self.proc.pid}/status")
        try:
            for line in status.read_text(encoding="utf-8").splitlines():
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024.0
        except Exception:
            pass
        try:
            result = subprocess.run(
                ["ps", "-o", "rss=", "-p", str(self.proc.pid)],
                capture_output=True,
                text=True,
                timeout=2,
            )
            return int(result.stdout.strip()) / 1024.0
        except Exception:
            return 0.0

    def stop(self) -> None:
        proc = self.proc
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        self.proc = None
        if self.log_handle is not None:
            try:
                self.log_handle.close()
            except Exception:
                pass
            self.log_handle = None


def wait_for_audit_events(base_url: str, timeout: float = 2.0) -> dict[str, Any]:
    deadline = time.perf_counter() + timeout
    last: Any = None
    expected = {"CREATED", "UPDATED", "COMPLETED", "DELETED"}
    while time.perf_counter() < deadline:
        status, _, raw = http_request("GET", f"{base_url}/api/audit?limit=50")
        if status == 200:
            last = json_or_none(raw)
            if isinstance(last, dict):
                actions = {entry.get("action") for entry in last.get("entries", [])}
                if expected.issubset(actions):
                    return last
        time.sleep(0.02)
    return last if isinstance(last, dict) else {}


def verify_parity(
    app: str,
    java: str,
    jvm_args: list[str],
    max_tasks: int,
    server_prefix: list[str],
    log_dir: Path,
) -> dict[str, Any]:
    port = free_port()
    server = AppServer(
        app, port, log_dir / f"parity-{app}.log", java, jvm_args, max_tasks, server_prefix
    )
    checks: list[dict[str, Any]] = []

    def check(name: str, condition: bool, detail: Any = None) -> None:
        checks.append({"name": name, "ok": bool(condition), "detail": detail})

    t0 = time.perf_counter()
    server.start()
    base = server.base_url()
    try:
        status, headers, raw = http_request("GET", f"{base}/api/tasks")
        body = json_or_none(raw)
        check("list_tasks_200", status == 200, status)
        check("list_tasks_json", "json" in headers.get("content-type", ""), headers.get("content-type"))
        check("list_tasks_request_id_header", bool(headers.get("x-request-id")))
        check(
            "list_tasks_seeded",
            isinstance(body, dict) and isinstance(body.get("tasks"), list) and len(body["tasks"]) >= 3,
            body.get("total") if isinstance(body, dict) else None,
        )

        status, _, raw = http_request("GET", f"{base}/api/tasks?completed=false&priority=HIGH")
        body = json_or_none(raw)
        filtered_ok = (
            status == 200
            and isinstance(body, dict)
            and isinstance(body.get("tasks"), list)
            and all(
                task.get("priority") == "HIGH" and task.get("completed") is False
                for task in body["tasks"]
            )
        )
        check("list_tasks_filtered", filtered_ok, status)

        status, _, raw = http_request("GET", f"{base}/api/tasks/1")
        body = json_or_none(raw)
        check("get_task", status == 200 and isinstance(body, dict) and body.get("id") == 1, status)

        status, _, raw = http_request("GET", f"{base}/api/tasks/999999")
        body = json_or_none(raw)
        check(
            "get_task_404",
            status == 404 and isinstance(body, dict) and body.get("status") == 404,
            status,
        )

        status, headers, raw = http_request("GET", f"{base}/api/tasks/xml")
        text = raw.decode("utf-8", errors="replace")
        check(
            "list_tasks_xml",
            status == 200
            and "xml" in headers.get("content-type", "").lower()
            and "<tasks>" in text
            and "<total>" in text,
            status,
        )

        status, _, raw = http_request("GET", f"{base}/actuator/health")
        body = json_or_none(raw)
        task_store = None
        if isinstance(body, dict):
            components = body.get("components")
            if isinstance(components, dict):
                task_store = components.get("taskStore")
            if task_store is None and isinstance(body.get("details"), dict):
                nested = body["details"].get("components")
                if isinstance(nested, dict):
                    task_store = nested.get("taskStore")
        check(
            "health",
            status == 200
            and isinstance(body, dict)
            and body.get("status") == "UP"
            and isinstance(task_store, dict)
            and task_store.get("status") == "UP",
            status,
        )

        status, headers, raw = http_request(
            "POST",
            f"{base}/api/tasks",
            body={"title": "Review <PR>", "description": "Check & events", "priority": "HIGH"},
        )
        created = json_or_none(raw)
        created_id = created.get("id") if isinstance(created, dict) else None
        check(
            "create_task",
            status == 201
            and isinstance(created, dict)
            and created.get("title") == "Review &lt;PR&gt;"
            and created.get("description") == "Check &amp; events"
            and headers.get("location") == f"/api/tasks/{created_id}",
            status,
        )

        status, _, raw = http_request(
            "POST",
            f"{base}/api/tasks",
            body={"title": "x", "description": "", "priority": "INVALID"},
        )
        invalid = json_or_none(raw)
        violations = invalid.get("violations", []) if isinstance(invalid, dict) else []
        check(
            "create_task_validation_400",
            status == 400
            and isinstance(invalid, dict)
            and invalid.get("status") == 400
            and isinstance(violations, list)
            and len(violations) >= 2
            and {v.get("field") for v in violations if isinstance(v, dict)} >= {"title", "priority"},
            status,
        )

        update_body = {
            "id": created_id,
            "title": "Reviewed PR",
            "description": "All checks passed",
            "priority": "MEDIUM",
            "completed": False,
        }
        status, _, raw = http_request("PUT", f"{base}/api/tasks", body=update_body)
        updated = json_or_none(raw)
        check(
            "update_task",
            status == 200
            and isinstance(updated, dict)
            and updated.get("id") == created_id
            and updated.get("title") == "Reviewed PR",
            status,
        )

        status, _, raw = http_request("PATCH", f"{base}/api/tasks/{created_id}/complete")
        completed = json_or_none(raw)
        check(
            "complete_task",
            status == 200 and isinstance(completed, dict) and completed.get("completed") is True,
            status,
        )

        status, _, _ = http_request("DELETE", f"{base}/api/tasks/{created_id}")
        check("delete_task_204", status == 204, status)

        status, _, _ = http_request("DELETE", f"{base}/api/tasks/{created_id}")
        check("delete_missing_404", status == 404, status)

        audit = wait_for_audit_events(base)
        actions = {entry.get("action") for entry in audit.get("entries", []) if isinstance(entry, dict)}
        check(
            "audit_events",
            {"CREATED", "UPDATED", "COMPLETED", "DELETED"}.issubset(actions),
            sorted(a for a in actions if a),
        )
    finally:
        server.stop()
    return {
        "app": app,
        "passed": all(item["ok"] for item in checks),
        "duration_s": round(time.perf_counter() - t0, 3),
        "checks": checks,
    }


def oha_command(
    oha_base: list[str],
    client_prefix: list[str],
    port: int,
    scenario: str,
    concurrency: int,
    duration: float,
) -> list[str]:
    spec = SCENARIOS[scenario]
    cmd = [
        *client_prefix,
        *oha_base,
        "--no-tui",
        "--no-color",
        "--output-format",
        "json",
        "-z",
        f"{duration}s",
        "-c",
        str(concurrency),
        "-w",
        "-r",
        "0",
        "-t",
        "15s",
    ]
    if spec["method"] != "GET":
        cmd.extend(["-m", spec["method"]])
    for header_name, header_value in spec.get("headers", {}).items():
        cmd.extend(["-H", f"{header_name}: {header_value}"])
    if spec.get("body"):
        cmd.extend(["-d", spec["body"]])
    cmd.append(f"http://127.0.0.1:{port}{spec['path']}")
    return cmd


def run_oha(
    oha_base: list[str],
    client_prefix: list[str],
    port: int,
    scenario: str,
    concurrency: int,
    duration: float,
    raw_path: Path | None,
    label: str,
) -> dict[str, Any]:
    cmd = oha_command(oha_base, client_prefix, port, scenario, concurrency, duration)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=duration + 45,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"oha timed out for {label}") from error
    if result.returncode != 0:
        raise RuntimeError(
            f"oha failed for {label} (exit {result.returncode}):\n{result.stderr[-2000:]}"
        )
    try:
        raw = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"oha returned invalid JSON for {label}: {result.stdout[:500]}\n{result.stderr[-1000:]}"
        ) from error
    if raw_path is not None:
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    return normalize_oha(raw)


def normalize_oha(raw: dict[str, Any]) -> dict[str, Any]:
    summary = raw.get("summary", {})
    percentiles = raw.get("latencyPercentiles", {})
    status_distribution = raw.get("statusCodeDistribution", {}) or {}
    error_distribution = raw.get("errorDistribution", {}) or {}
    requests = sum(int(v) for v in status_distribution.values())
    errors = sum(int(v) for v in error_distribution.values())
    rps = float(summary.get("requestsPerSec", 0.0) or 0.0)
    avg_s = float(summary.get("average", 0.0) or 0.0)
    return {
        "rps": rps,
        "avg_ms": avg_s * 1000.0,
        "p50_ms": float(percentiles.get("p50", 0.0) or 0.0) * 1000.0,
        "p90_ms": float(percentiles.get("p90", 0.0) or 0.0) * 1000.0,
        "p99_ms": float(percentiles.get("p99", 0.0) or 0.0) * 1000.0,
        "p999_ms": float(percentiles.get("p99.9", 0.0) or 0.0) * 1000.0,
        "max_ms": float(summary.get("slowest", 0.0) or 0.0) * 1000.0,
        "time_per_request_ms": (1000.0 / rps) if rps > 0 else math.inf,
        "success_rate": float(summary.get("successRate", 1.0) or 0.0),
        "requests": requests,
        "errors": errors,
        "status_codes": status_distribution,
        "oha_errors": error_distribution,
    }


def expected_status_success(row: dict[str, Any], scenario: str) -> float:
    expected = SCENARIOS[scenario]["expected_status"]
    status_codes = row.get("status_codes", {}) or {}
    expected_count = sum(
        int(count) for code, count in status_codes.items() if str(code) == str(expected)
    )
    requests = int(row.get("requests", 0) or 0)
    errors = int(row.get("errors", 0) or 0)
    denominator = requests + errors
    return (expected_count / denominator) if denominator > 0 else 0.0


def median_aggregates(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[tuple[str, str, int], list[dict[str, Any]]] = {}
    for row in rows:
        key = (row["app"], row["scenario"], int(row["concurrency"]))
        grouped.setdefault(key, []).append(row)

    metric_keys = [
        "rps",
        "avg_ms",
        "p50_ms",
        "p90_ms",
        "p99_ms",
        "p999_ms",
        "max_ms",
        "time_per_request_ms",
        "requests",
    ]
    aggregates: dict[str, dict[str, Any]] = {}
    for (app, scenario, concurrency), group in grouped.items():
        entry: dict[str, Any] = {
            "app": app,
            "scenario": scenario,
            "concurrency": concurrency,
            "rounds": len(group),
            "success_rate": min(
                expected_status_success(row, scenario) for row in group
            ),
        }
        for key in metric_keys:
            values = [float(row[key]) for row in group if row.get(key) is not None]
            entry[key] = statistics.median(values) if values else float("nan")
        aggregates[f"{app}|{scenario}|{concurrency}"] = entry
    return aggregates


def aggregate_lookup(
    aggregates: dict[str, dict[str, Any]], app: str, scenario: str, concurrency: int
) -> dict[str, Any]:
    return aggregates.get(f"{app}|{scenario}|{concurrency}", {})


def style_axes(ax: Any) -> None:
    ax.grid(True, axis="y", linestyle="--", linewidth=0.5, alpha=0.45)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def save_figure(fig: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def make_plots(
    apps: list[str],
    scenarios: list[str],
    concurrency_levels: list[int],
    results: dict[str, Any],
    plots_dir: Path,
) -> list[str]:
    plots_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []
    aggregates = results["aggregates"]
    startup = results["startup"]
    load_memory = results.get("load_memory", {})

    # 1. Startup time.
    apps_sorted = sorted(apps, key=lambda a: startup[a]["median_ms"])
    medians = [startup[a]["median_ms"] for a in apps_sorted]
    lows = [startup[a]["median_ms"] - startup[a]["min_ms"] for a in apps_sorted]
    highs = [startup[a]["max_ms"] - startup[a]["median_ms"] for a in apps_sorted]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars = ax.barh(
        [DISPLAY_NAMES[a] for a in apps_sorted],
        medians,
        color=[COLORS[a] for a in apps_sorted],
        xerr=[lows, highs],
        capsize=4,
        alpha=0.9,
    )
    max_whisker = max(startup[a]["max_ms"] for a in apps_sorted)
    for bar, value, app in zip(bars, medians, apps_sorted):
        ax.text(
            startup[app]["max_ms"] + max_whisker * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.0f} ms",
            va="center",
            fontsize=9,
        )
    ax.set_xlabel("Startup time (ms) — launch to first HTTP 200 on /api/tasks")
    ax.set_title("Cold startup time (median, min/max whiskers)")
    ax.grid(True, axis="x", linestyle="--", linewidth=0.5, alpha=0.45)
    ax.set_axisbelow(True)
    ax.set_xlim(0, max_whisker * 1.24)
    fig.tight_layout()
    name = "startup_time.png"
    save_figure(fig, plots_dir / name)
    generated.append(f"plots/{name}")

    # 2. Memory footprint.
    ready = [startup[a].get("rss_ready_median_mb", 0.0) for a in apps]
    peak = [
        max(load_memory.get(a, [0.0])) if load_memory.get(a) else 0.0 for a in apps
    ]
    x = list(range(len(apps)))
    width = 0.36
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars_ready = ax.bar(
        [i - width / 2 for i in x],
        ready,
        width,
        label="RSS after startup",
        color=[COLORS[a] for a in apps],
        alpha=0.55,
    )
    bars_peak = ax.bar(
        [i + width / 2 for i in x],
        peak,
        width,
        label="Peak RSS after load",
        color=[COLORS[a] for a in apps],
        alpha=0.95,
    )
    for bars in (bars_ready, bars_peak):
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + max(peak + ready + [1]) * 0.012,
                f"{height:.0f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels([DISPLAY_NAMES[a] for a in apps])
    ax.set_ylabel("Resident set size (MiB)")
    ax.set_title("Memory footprint (JVM process RSS)")
    ax.legend(frameon=False, fontsize=8)
    style_axes(ax)
    fig.tight_layout()
    name = "memory_rss.png"
    save_figure(fig, plots_dir / name)
    generated.append(f"plots/{name}")

    # 3. Artifact size.
    artifact_mb = {a: results["artifacts"][a]["bytes"] / (1024 * 1024) for a in apps}
    apps_artifact_sorted = sorted(apps, key=lambda a: artifact_mb[a])
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars = ax.barh(
        [DISPLAY_NAMES[a] for a in apps_artifact_sorted],
        [artifact_mb[a] for a in apps_artifact_sorted],
        color=[COLORS[a] for a in apps_artifact_sorted],
        alpha=0.9,
    )
    for bar, app in zip(bars, apps_artifact_sorted):
        ax.text(
            bar.get_width() + max(artifact_mb.values()) * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{artifact_mb[app]:.1f} MiB",
            va="center",
            fontsize=9,
        )
    ax.set_xlabel("Runnable artifact size (MiB)")
    ax.set_title("Packaged artifact size (fat jar / Quarkus fast-jar directory)")
    ax.grid(True, axis="x", linestyle="--", linewidth=0.5, alpha=0.45)
    ax.set_axisbelow(True)
    ax.set_xlim(0, max(list(artifact_mb.values()) + [1]) * 1.22)
    fig.tight_layout()
    name = "artifact_size.png"
    save_figure(fig, plots_dir / name)
    generated.append(f"plots/{name}")

    # 4. Per-scenario throughput and latency charts.
    for scenario in scenarios:
        fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.4))
        for app in apps:
            xs: list[str] = []
            rps: list[float] = []
            p99: list[float] = []
            avg: list[float] = []
            for level in concurrency_levels:
                entry = aggregate_lookup(aggregates, app, scenario, level)
                if not entry:
                    continue
                xs.append(str(level))
                rps.append(entry["rps"])
                p99.append(entry["p99_ms"])
                avg.append(entry["avg_ms"])
            if not xs:
                continue
            indices = list(range(len(xs)))
            axes[0].plot(
                indices,
                rps,
                marker="o",
                linewidth=2,
                color=COLORS[app],
                label=DISPLAY_NAMES[app],
            )
            axes[1].plot(
                indices,
                p99,
                marker="o",
                linewidth=2,
                color=COLORS[app],
                label=DISPLAY_NAMES[app],
            )
            axes[2].plot(
                indices,
                avg,
                marker="o",
                linewidth=2,
                color=COLORS[app],
                label=DISPLAY_NAMES[app],
            )
        labels = [str(level) for level in concurrency_levels]
        for ax, ylabel, title in (
            (axes[0], "Throughput (requests/s)", "Throughput vs concurrency"),
            (axes[1], "p99 latency (ms)", "p99 latency vs concurrency"),
            (axes[2], "Average latency (ms)", "Average latency vs concurrency"),
        ):
            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(labels)
            ax.set_xlabel("Concurrent connections")
            ax.set_ylabel(ylabel)
            ax.set_title(title)
            style_axes(ax)
        handles, labels_legend = axes[0].get_legend_handles_labels()
        if handles:
            fig.legend(
                handles,
                labels_legend,
                loc="upper center",
                ncol=min(len(handles), 4),
                frameon=False,
                bbox_to_anchor=(0.5, 1.02),
            )
        fig.suptitle(
            f"{SCENARIOS[scenario]['title']} — {SCENARIOS[scenario]['description']}",
            y=1.07,
            fontsize=11,
        )
        fig.tight_layout()
        name = f"scenario_{scenario}.png"
        save_figure(fig, plots_dir / name)
        generated.append(f"plots/{name}")

    # 5. Overview at the highest concurrency.
    peak_concurrency = max(concurrency_levels)
    metric_panels = [
        ("rps", "Peak throughput (requests/s)", "Throughput at concurrency {c}"),
        ("p99_ms", "p99 latency (ms)", "p99 latency at concurrency {c}"),
        ("avg_ms", "Average latency (ms)", "Average latency at concurrency {c}"),
        (
            "time_per_request_ms",
            "Effective time per request (ms = 1000 / RPS)",
            "Effective time per request at concurrency {c}",
        ),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.5))
    plot_index = 0
    for metric_key, ylabel, title_template in metric_panels:
        ax = axes[plot_index // 2][plot_index % 2]
        plot_index += 1
        x = list(range(len(scenarios)))
        bar_width = 0.8 / max(1, len(apps))
        for app_index, app in enumerate(apps):
            values = []
            for scenario in scenarios:
                entry = aggregate_lookup(aggregates, app, scenario, peak_concurrency)
                values.append(entry.get(metric_key, 0.0) if entry else 0.0)
            offsets = [
                i + (app_index - (len(apps) - 1) / 2) * bar_width for i in range(len(scenarios))
            ]
            ax.bar(
                offsets,
                values,
                bar_width * 0.92,
                label=DISPLAY_NAMES[app],
                color=COLORS[app],
                alpha=0.9,
            )
        ax.set_xticks(x)
        ax.set_xticklabels([SCENARIOS[s]["title"] for s in scenarios], rotation=15, ha="right")
        ax.set_ylabel(ylabel)
        ax.set_title(title_template.format(c=peak_concurrency))
        style_axes(ax)
    handles, legend_labels = axes[0][0].get_legend_handles_labels()
    if handles:
        fig.legend(
            handles,
            legend_labels,
            loc="upper center",
            ncol=min(len(handles), 4),
            frameon=False,
            bbox_to_anchor=(0.5, 1.01),
        )
    fig.suptitle(
        f"Framework comparison overview (concurrency = {peak_concurrency})",
        y=1.05,
        fontsize=12,
    )
    fig.tight_layout()
    name = "overview.png"
    save_figure(fig, plots_dir / name)
    generated.append(f"plots/{name}")

    return generated


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def write_report(
    out_dir: Path,
    results: dict[str, Any],
    plots: list[str],
    apps: list[str],
    scenarios: list[str],
    concurrency_levels: list[int],
) -> None:
    meta = results["meta"]
    startup = results["startup"]
    artifacts = results["artifacts"]
    load_memory = results.get("load_memory", {})
    aggregates = results["aggregates"]

    lines: list[str] = []
    lines.append("# Iridium demo-tasks benchmark report")
    lines.append("")
    lines.append(f"Generated: {meta['timestamp_utc']}")
    lines.append("")
    lines.append("## Environment")
    lines.append("")
    lines.append(f"- **CPU:** {meta['cpu_model']} ({meta['cpu_count']} logical CPUs)")
    lines.append(f"- **Memory:** {meta['memory_total']}")
    lines.append(f"- **Kernel:** {meta['kernel']}")
    lines.append(f"- **Java:** {meta['java_version']}")
    lines.append(f"- **Load generator:** {meta['oha_version']}")
    lines.append(f"- **JVM args (all apps):** `{meta['jvm_args']}`")
    lines.append(f"- **Server CPU affinity:** `{meta['server_cpu_affinity'] or 'unpinned'}`")
    lines.append(f"- **Load generator CPU affinity:** `{meta['client_cpu_affinity'] or 'unpinned'}`")
    lines.append(f"- **Git commit:** `{meta['git_commit']}` ({meta['git_dirty']})")
    lines.append(
        "- **Config:** "
        f"concurrency={concurrency_levels}, duration={results['config']['duration_s']}s/point, "
        f"warmup={results['config']['warmup_s']}s, rounds={results['config']['rounds']}, "
        f"startup_repeats={results['config']['startup_repeats']}, "
        f"max_tasks={results['config']['max_tasks']}"
    )
    lines.append("")

    lines.append("## Methodology")
    lines.append("")
    lines.append(
        "- Each framework runs an equivalent `iridium-demo-tasks` port (same routes, payloads, "
        "validation, HTML escaping, XML response, event/audit behavior, and in-memory store)."
    )
    lines.append(
        "- The benchmark suite first verifies API parity for every app on a fresh process "
        "(status codes, payloads, validation, XML, health, audit events)."
    )
    lines.append(
        "- **Startup time** is measured from process launch to the first successful HTTP 200 "
        "response from `GET /api/tasks`. Repeated runs alternate app order; fresh processes are used."
    )
    lines.append(
        "- **Load tests** use `oha` in closed-loop mode (`-z` duration, `-c` connections, `-w`, "
        "`-r 0` so the `Location` header on `201 Created` is not followed as a redirect). "
        "Each app/scenario gets a fresh process and a discarded warmup run before timed rounds. "
        "When `taskset` is available and enough CPUs exist, server and load generator are pinned "
        "to separate CPU sets."
    )
    lines.append(
        "- **Time per request** is the effective service cost `1000 / throughput_rps`; **average "
        "latency** and **p99** are measured per request by `oha`."
    )
    lines.append(
        "- Reported load metrics are medians over rounds; startup metrics are medians over repeated "
        "cold starts."
    )
    lines.append("")
    lines.append("## API parity verification")
    lines.append("")
    parity_rows = []
    for app in apps:
        parity = results["parity"].get(app, {})
        passed = sum(1 for c in parity.get("checks", []) if c["ok"])
        total = len(parity.get("checks", []))
        parity_rows.append(
            [
                DISPLAY_NAMES[app],
                "PASS" if parity.get("passed") else "FAIL",
                f"{passed}/{total}",
                f"{parity.get('duration_s', 0):.2f}s",
            ]
        )
    lines.append(markdown_table(["Framework", "Result", "Checks", "Duration"], parity_rows))
    lines.append("")

    lines.append("## Startup, memory, and artifact size")
    lines.append("")
    rows = []
    for app in apps:
        s = startup[app]
        peak = max(load_memory.get(app, [0.0])) if load_memory.get(app) else 0.0
        rows.append(
            [
                DISPLAY_NAMES[app],
                f"{s['median_ms']:.1f}",
                f"{s['mean_ms']:.1f}",
                f"{s['min_ms']:.1f}",
                f"{s['max_ms']:.1f}",
                f"{s.get('rss_ready_median_mb', 0):.1f}",
                f"{peak:.1f}",
                f"{artifacts[app]['bytes'] / (1024 * 1024):.1f}",
            ]
        )
    lines.append(
        markdown_table(
            [
                "Framework",
                "Startup median (ms)",
                "Mean (ms)",
                "Min (ms)",
                "Max (ms)",
                "RSS ready (MiB)",
                "Peak RSS after load (MiB)",
                "Artifact (MiB)",
            ],
            rows,
        )
    )
    lines.append("")
    for plot in plots:
        if plot.startswith("plots/") and any(
            token in plot for token in ("startup_time", "memory_rss", "artifact_size")
        ):
            lines.append(f"![{Path(plot).stem}]({plot})")
            lines.append("")

    lines.append("## Load results")
    lines.append("")
    for scenario in scenarios:
        lines.append(f"### {SCENARIOS[scenario]['title']} — {SCENARIOS[scenario]['description']}")
        lines.append("")
        rows = []
        for app in apps:
            for level in concurrency_levels:
                entry = aggregate_lookup(aggregates, app, scenario, level)
                if not entry:
                    continue
                rows.append(
                    [
                        DISPLAY_NAMES[app],
                        level,
                        f"{entry['rps']:,.0f}",
                        f"{entry['avg_ms']:.3f}",
                        f"{entry['p50_ms']:.3f}",
                        f"{entry['p90_ms']:.3f}",
                        f"{entry['p99_ms']:.3f}",
                        f"{entry['p999_ms']:.3f}",
                        f"{entry['max_ms']:.3f}",
                        f"{entry['time_per_request_ms']:.4f}",
                        f"{entry['success_rate'] * 100:.1f}%",
                    ]
                )
        lines.append(
            markdown_table(
                [
                    "Framework",
                    "Concurrency",
                    "Throughput (req/s)",
                    "Avg latency (ms)",
                    "p50 (ms)",
                    "p90 (ms)",
                    "p99 (ms)",
                    "p99.9 (ms)",
                    "Max (ms)",
                    "Time/request (ms)",
                    "Valid responses",
                ],
                rows,
            )
        )
        lines.append("")
        scenario_plot = f"plots/scenario_{scenario}.png"
        if scenario_plot in plots:
            lines.append(f"![{scenario}]({scenario_plot})")
            lines.append("")

    if "plots/overview.png" in plots:
        lines.append("## Overview")
        lines.append("")
        lines.append("![overview](plots/overview.png)")
        lines.append("")

    lines.append("## Raw data")
    lines.append("")
    lines.append("- `results.json` — complete structured results, config, metadata, and aggregates")
    lines.append("- `results.csv` — normalized per-run load measurements")
    lines.append("- `raw/oha/...` — raw `oha` JSON output per measurement")
    lines.append("- `logs/` — build, startup, parity, and load server logs")
    lines.append("")
    lines.append(
        "> Note: benchmarks run over loopback on a shared machine and are sensitive to CPU "
        "frequency scaling, background processes, JIT warmup, and kernel scheduling. Use the "
        "provided scripts to reproduce locally and compare relative numbers rather than treating "
        "a single run as absolute."
    )
    lines.append("")
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def get_version(command: list[str]) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        output = (result.stdout or result.stderr).strip()
        return output.splitlines()[0] if output else "unknown"
    except Exception:
        return "unknown"


def collect_metadata(
    java: str,
    oha_base: list[str],
    jvm_args: list[str],
    server_affinity: str | None,
    client_affinity: str | None,
) -> dict[str, Any]:
    cpu_model = platform.processor() or "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except Exception:
        pass
    memory_total = "unknown"
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                memory_total = f"{kb / (1024 * 1024):.1f} GiB"
                break
    except Exception:
        pass
    git_commit = "unknown"
    git_dirty = "unknown"
    try:
        git_commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip() or "unknown"
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
        git_dirty = "dirty worktree" if dirty else "clean"
    except Exception:
        pass
    return {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "cpu_model": cpu_model,
        "cpu_count": os.cpu_count(),
        "memory_total": memory_total,
        "kernel": platform.platform(),
        "java_version": get_version([java, "-version"]),
        "oha_version": get_version([*oha_base, "--version"]),
        "jvm_args": " ".join(jvm_args),
        "server_cpu_affinity": server_affinity,
        "client_cpu_affinity": client_affinity,
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "python_version": platform.python_version(),
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apps",
        default=",".join(APP_ORDER),
        help="comma-separated apps (default: iridium,micronaut,quarkus,springboot)",
    )
    parser.add_argument(
        "--scenarios",
        default=",".join(DEFAULT_SCENARIOS),
        help=f"comma-separated scenarios: {', '.join(SCENARIOS)} (default: {', '.join(DEFAULT_SCENARIOS)})",
    )
    parser.add_argument("--concurrency", default="1,16,64", help="comma-separated concurrency levels")
    parser.add_argument("--duration", type=float, default=2.0, help="seconds per measurement")
    parser.add_argument("--warmup", type=float, default=2.0, help="warmup duration per server (s)")
    parser.add_argument("--rounds", type=int, default=3, help="timed rounds per concurrency")
    parser.add_argument("--startup-repeats", type=int, default=5, help="cold startup runs per app")
    parser.add_argument("--max-tasks", type=int, default=1_000_000, help="task store capacity for tests")
    parser.add_argument(
        "--jvm-args",
        default="-Xms256m -Xmx512m -XX:+UseG1GC",
        help="JVM arguments passed to every server",
    )
    parser.add_argument(
        "--output",
        default=str(BENCH_DIR / "results" / "latest"),
        help="output directory for results, plots, and logs",
    )
    parser.add_argument("--skip-build", action="store_true", help="skip Gradle builds")
    parser.add_argument("--skip-parity", action="store_true", help="skip API parity verification")
    parser.add_argument("--no-pin", action="store_true", help="disable taskset CPU pinning")
    parser.add_argument("--server-cpus", default=None, help="taskset CPU list for server processes")
    parser.add_argument("--client-cpus", default=None, help="taskset CPU list for oha")
    parser.add_argument("--seed", type=int, default=42, help="random seed for run ordering")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="short run: concurrency 1,16; duration 1s; warmup .5s; 1 round; 2 startup repeats",
    )
    parser.add_argument("--no-plots", action="store_true", help="skip chart generation")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.quick:
        args.concurrency = "1,16"
        args.duration = 1.0
        args.warmup = 0.5
        args.rounds = 1
        args.startup_repeats = 2

    apps = [part.strip() for part in args.apps.split(",") if part.strip()]
    scenarios = [part.strip() for part in args.scenarios.split(",") if part.strip()]
    for app in apps:
        if app not in APP_SPECS:
            raise SystemExit(f"unknown app: {app}")
    for scenario in scenarios:
        if scenario not in SCENARIOS:
            raise SystemExit(f"unknown scenario: {scenario}")
    concurrency_levels = sorted({int(part.strip()) for part in args.concurrency.split(",") if part.strip()})
    if not concurrency_levels or any(level < 1 for level in concurrency_levels):
        raise SystemExit("concurrency levels must be positive integers")
    if args.rounds < 1:
        raise SystemExit("rounds must be >= 1")
    if args.startup_repeats < 1:
        raise SystemExit("startup-repeats must be >= 1")

    random.seed(args.seed)
    out_dir = Path(args.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    plots_dir = out_dir / "plots"
    raw_dir = out_dir / "raw" / "oha"
    logs_dir = out_dir / "logs"
    for stale in (plots_dir, out_dir / "raw", logs_dir):
        if stale.exists():
            shutil.rmtree(stale)
    plots_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    java = find_java()
    jvm_args = expand_jvm_args(args.jvm_args)
    oha_base = detect_oha()

    # CPU pinning: auto-pin server and load generator to disjoint CPU sets when possible.
    server_affinity: str | None = None
    client_affinity: str | None = None
    server_prefix: list[str] = []
    client_prefix: list[str] = []
    taskset = shutil.which("taskset")
    available_cpus: list[int] = []
    try:
        available_cpus = sorted(os.sched_getaffinity(0))
    except Exception:
        available_cpus = list(range(os.cpu_count() or 0))
    if not args.no_pin and taskset and (args.server_cpus or args.client_cpus or len(available_cpus) >= 8):
        if args.server_cpus:
            server_affinity = args.server_cpus
        else:
            server_affinity = ",".join(str(cpu) for cpu in available_cpus[:4])
        if args.client_cpus:
            client_affinity = args.client_cpus
        else:
            client_affinity = ",".join(str(cpu) for cpu in available_cpus[4:8])
        server_prefix = [taskset, "-c", server_affinity]
        client_prefix = [taskset, "-c", client_affinity]

    log(f"output directory: {out_dir}")
    log(f"java: {java}")
    log(f"oha: {' '.join(oha_base)}")
    if server_affinity:
        log(f"CPU pinning: server={server_affinity}, load generator={client_affinity}")
    else:
        log("CPU pinning: disabled")

    if not args.skip_build:
        build_apps(apps, out_dir)

    artifacts: dict[str, dict[str, Any]] = {}
    for app in apps:
        artifact, size = artifact_paths(app)
        artifacts[app] = {"path": str(artifact), "bytes": size}

    meta = collect_metadata(java, oha_base, jvm_args, server_affinity, client_affinity)
    meta["command"] = " ".join(sys.argv)
    results: dict[str, Any] = {
        "meta": meta,
        "config": {
            "apps": apps,
            "scenarios": scenarios,
            "concurrency": concurrency_levels,
            "duration_s": args.duration,
            "warmup_s": args.warmup,
            "rounds": args.rounds,
            "startup_repeats": args.startup_repeats,
            "max_tasks": args.max_tasks,
            "jvm_args": jvm_args,
            "seed": args.seed,
        },
        "artifacts": artifacts,
        "parity": {},
        "startup": {},
        "load": [],
        "load_memory": {},
        "aggregates": {},
    }

    # 1. API parity verification.
    if not args.skip_parity:
        for app in apps:
            log(f"verifying API parity: {app}")
            parity = verify_parity(
                app, java, jvm_args, args.max_tasks, server_prefix, logs_dir
            )
            results["parity"][app] = parity
            if not parity["passed"]:
                failed = [c["name"] for c in parity["checks"] if not c["ok"]]
                log(f"parity FAILED for {app}: {failed}")
                (out_dir / "results.json").write_text(
                    json.dumps(results, indent=2) + "\n", encoding="utf-8"
                )
                return 1
            log(f"parity OK: {app} ({parity['duration_s']:.2f}s)")
    else:
        log("skipping API parity verification")

    # 2. Cold startup measurements.
    log(f"measuring startup ({args.startup_repeats} repeats per app)")
    startup_runs: dict[str, list[float]] = {app: [] for app in apps}
    startup_rss: dict[str, list[float]] = {app: [] for app in apps}
    for repeat in range(args.startup_repeats):
        order = apps[repeat % len(apps):] + apps[:repeat % len(apps)]
        for app in order:
            port = free_port()
            server = AppServer(
                app,
                port,
                logs_dir / f"startup-{app}-r{repeat + 1}.log",
                java,
                jvm_args,
                args.max_tasks,
                server_prefix,
            )
            try:
                elapsed = server.start()
                startup_runs[app].append(elapsed)
                startup_rss[app].append(server.rss_mb())
            finally:
                server.stop()
            log(f"  startup {DISPLAY_NAMES[app]} repeat {repeat + 1}: {elapsed:.0f} ms")
    for app in apps:
        runs = startup_runs[app]
        rss_values = startup_rss[app]
        results["startup"][app] = {
            "runs_ms": [round(v, 3) for v in runs],
            "median_ms": statistics.median(runs),
            "mean_ms": statistics.mean(runs),
            "min_ms": min(runs),
            "max_ms": max(runs),
            "rss_ready_mb": [round(v, 2) for v in rss_values],
            "rss_ready_median_mb": statistics.median(rss_values),
        }

    # 3. Load sweep.
    log(
        "running load sweep: "
        f"apps={apps} scenarios={scenarios} concurrency={concurrency_levels} "
        f"duration={args.duration}s warmup={args.warmup}s rounds={args.rounds}"
    )
    load_rows: list[dict[str, Any]] = []
    load_memory: dict[str, list[float]] = {app: [] for app in apps}
    warmup_concurrency = max(concurrency_levels)
    scenario_offset = 0
    def new_load_server(app: str, scenario: str, suffix: str = "") -> tuple[AppServer, int]:
        port = free_port()
        server = AppServer(
            app,
            port,
            logs_dir / f"load-{app}-{scenario}{suffix}.log",
            java,
            jvm_args,
            args.max_tasks,
            server_prefix,
        )
        server.start()
        return server, port

    def warmup_server(server: AppServer, port: int, app: str, scenario: str) -> None:
        if args.warmup > 0:
            run_oha(
                oha_base,
                client_prefix,
                port,
                scenario,
                warmup_concurrency,
                args.warmup,
                None,
                f"{app}/{scenario}/warmup",
            )

    def record_measurement(
        server: AppServer,
        port: int,
        app: str,
        scenario: str,
        round_index: int,
        concurrency: int,
    ) -> float:
        label = f"{app}/{scenario}/c{concurrency}/r{round_index}"
        raw_path = raw_dir / app / f"{scenario}-c{concurrency}-r{round_index}.json"
        log(f"  {label} ...")
        metrics = run_oha(
            oha_base,
            client_prefix,
            port,
            scenario,
            concurrency,
            args.duration,
            raw_path,
            label,
        )
        rss_after = server.rss_mb()
        row = {
            "app": app,
            "scenario": scenario,
            "concurrency": concurrency,
            "round": round_index,
            **metrics,
            "rss_mb": round(rss_after, 2),
            "success_rate_expected": expected_status_success(metrics, scenario),
            "raw_file": str(raw_path.relative_to(out_dir)),
        }
        load_rows.append(row)
        log(
            f"    {metrics['rps']:,.0f} req/s, "
            f"p99={metrics['p99_ms']:.2f} ms, "
            f"avg={metrics['avg_ms']:.2f} ms, "
            f"status={metrics['status_codes']}"
        )
        return rss_after

    for scenario in scenarios:
        order = apps[scenario_offset % len(apps):] + apps[:scenario_offset % len(apps)]
        scenario_offset += 1
        destructive = bool(SCENARIOS[scenario].get("destructive", False))
        for app in order:
            peak_rss = 0.0
            if destructive:
                # Fresh JVM for every timed point so growing stores (create_task) cannot
                # hit capacity and memory use stays comparable between rounds.
                for round_index in range(1, args.rounds + 1):
                    concurrency_order = list(concurrency_levels)
                    if round_index % 2 == 0:
                        concurrency_order.reverse()
                    for concurrency in concurrency_order:
                        server, port = new_load_server(
                            app, scenario, f"-r{round_index}-c{concurrency}"
                        )
                        try:
                            warmup_server(server, port, app, scenario)
                            peak_rss = max(peak_rss, server.rss_mb())
                            peak_rss = max(
                                peak_rss,
                                record_measurement(
                                    server, port, app, scenario, round_index, concurrency
                                ),
                            )
                        finally:
                            server.stop()
                load_memory[app].append(round(peak_rss, 2))
                continue

            server, port = new_load_server(app, scenario)
            try:
                warmup_server(server, port, app, scenario)
                peak_rss = server.rss_mb()
                for round_index in range(1, args.rounds + 1):
                    concurrency_order = list(concurrency_levels)
                    if round_index % 2 == 0:
                        concurrency_order.reverse()
                    for concurrency in concurrency_order:
                        peak_rss = max(
                            peak_rss,
                            record_measurement(
                                server, port, app, scenario, round_index, concurrency
                            ),
                        )
                load_memory[app].append(round(peak_rss, 2))
            finally:
                server.stop()

    results["load"] = load_rows
    results["load_memory"] = load_memory
    results["aggregates"] = median_aggregates(load_rows)

    # 4. Persist results, CSV, charts, and report.
    (out_dir / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    csv_fields = [
        "app",
        "scenario",
        "concurrency",
        "round",
        "rps",
        "avg_ms",
        "p50_ms",
        "p90_ms",
        "p99_ms",
        "p999_ms",
        "max_ms",
        "time_per_request_ms",
        "success_rate_expected",
        "requests",
        "errors",
        "rss_mb",
        "raw_file",
    ]
    with open(out_dir / "results.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        for row in load_rows:
            writer.writerow(row)

    plots: list[str] = []
    if not args.no_plots:
        log("generating charts and report")
        plots = make_plots(apps, scenarios, concurrency_levels, results, plots_dir)
    write_report(out_dir, results, plots, apps, scenarios, concurrency_levels)

    # Print a compact terminal summary.
    log("summary (median over rounds, highest concurrency):")
    max_concurrency = max(concurrency_levels)
    header = f"{'app':<12} {'scenario':<16} {'conc':>4} {'req/s':>10} {'avg ms':>9} {'p99 ms':>9} {'time/req':>9}"
    print(header)
    print("-" * len(header))
    for app in apps:
        for scenario in scenarios:
            entry = aggregate_lookup(results["aggregates"], app, scenario, max_concurrency)
            if not entry:
                continue
            print(
                f"{app:<12} {scenario:<16} {max_concurrency:>4} "
                f"{entry['rps']:>10,.0f} {entry['avg_ms']:>9.3f} "
                f"{entry['p99_ms']:>9.3f} {entry['time_per_request_ms']:>9.4f}"
            )
    for app in apps:
        s = results["startup"][app]
        print(
            f"startup {app:<12} median={s['median_ms']:7.1f} ms "
            f"(min {s['min_ms']:.1f}, max {s['max_ms']:.1f}), "
            f"rss={s['rss_ready_median_mb']:.1f} MiB, "
            f"artifact={artifacts[app]['bytes'] / (1024 * 1024):.1f} MiB"
        )
    log(f"results written to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
