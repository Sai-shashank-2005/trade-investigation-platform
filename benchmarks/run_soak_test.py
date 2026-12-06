"""Extended 15-minute mixed-load soak test with RSS, CPU, FD, DB/WAL, and latency-drift telemetry."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import subprocess
import tempfile
import time
from datetime import UTC, datetime

import psutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCUST_BIN = str(ROOT / "backend" / ".venv" / "bin" / "locust")
LOCUSTFILE = str(pathlib.Path(__file__).resolve().parent / "locustfile.py")
SOAK_OUT = pathlib.Path(__file__).resolve().parent / "soak_results.json"


def _parse_mem_mb(mem_str: str) -> float:
    # e.g. "124.5MiB / 15.27GiB" -> 124.5 MiB
    part = mem_str.split("/", 1)[0].strip()
    if part.endswith("GiB"):
        return float(part[:-3]) * 1024.0
    if part.endswith("MiB"):
        return float(part[:-3])
    if part.endswith("KiB"):
        return float(part[:-3]) / 1024.0
    return 0.0


def _sample_container() -> dict[str, object]:
    stats_out = subprocess.check_output(
        [
            "docker",
            "stats",
            "--no-stream",
            "--format",
            "{{.CPUPerc}}|{{.MemUsage}}|{{.PIDs}}",
            "trade-sentinel-backend",
        ],
        text=True,
    ).strip()
    cpu_raw, mem_raw, pids_raw = stats_out.split("|", 2)
    cpu_pct = float(cpu_raw.strip().rstrip("%") or 0.0)
    mem_mb = _parse_mem_mb(mem_raw)

    # Check DB, WAL, SHM sizes and open file descriptors of PID 1
    inspect_cmd = (
        "stat -c '%n:%s' /data/sentinel.db /data/sentinel.db-wal /data/sentinel.db-shm 2>/dev/null || true; "
        "echo FDS:$(ls /proc/1/fd 2>/dev/null | wc -l)"
    )
    exec_out = subprocess.check_output(
        ["docker", "exec", "trade-sentinel-backend", "sh", "-c", inspect_cmd],
        text=True,
    )
    sizes_bytes: dict[str, int] = {}
    fd_count = 0
    for line in exec_out.splitlines():
        if line.startswith("FDS:"):
            fd_count = int(line.split(":", 1)[1].strip() or 0)
        elif ":" in line:
            name, sz = line.rsplit(":", 1)
            sizes_bytes[pathlib.Path(name).name] = int(sz.strip() or 0)

    return {
        "ts": datetime.now(UTC).isoformat(),
        "cpu_pct": round(cpu_pct, 2),
        "rss_mb": round(mem_mb, 2),
        "mem_raw": mem_raw.strip(),
        "pids": int(pids_raw.strip() or 0),
        "open_fds": fd_count,
        "db_mb": round(sizes_bytes.get("sentinel.db", 0) / (1024 * 1024), 3),
        "wal_mb": round(sizes_bytes.get("sentinel.db-wal", 0) / (1024 * 1024), 3),
        "shm_kb": round(sizes_bytes.get("sentinel.db-shm", 0) / 1024.0, 2),
    }


def _check_backend_lock_errors(since_iso: str) -> int:
    logs = subprocess.check_output(
        ["docker", "logs", "--since", since_iso, "trade-sentinel-backend"],
        stderr=subprocess.STDOUT,
        text=True,
    )
    return sum(
        1
        for line in logs.splitlines()
        if "database is locked" in line.lower() or "traceback" in line.lower()
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration", type=int, default=900, help="Soak duration in seconds (default 900s / 15m)")
    parser.add_argument("--users", type=int, default=25, help="Concurrent mixed users")
    args = parser.parse_args()

    avail_gb = psutil.virtual_memory().available / (1024**3)
    if avail_gb < 1.2:
        raise RuntimeError(f"Aborted: host available RAM too low ({avail_gb:.2f} GB)")

    start_iso = datetime.now(UTC).isoformat()
    samples: list[dict[str, object]] = [_sample_container()]

    with tempfile.TemporaryDirectory() as tmp:
        prefix = pathlib.Path(tmp) / "soak"
        cmd = [
            LOCUST_BIN,
            "-f",
            LOCUSTFILE,
            "MixedUser",
            "--headless",
            "--host",
            "http://127.0.0.1:9999",
            "-u",
            str(args.users),
            "-r",
            str(args.users),
            "-t",
            f"{args.duration}s",
            "--csv",
            str(prefix),
            "--csv-full-history",
            "--only-summary",
        ]
        t0 = time.perf_counter()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        while proc.poll() is None:
            time.sleep(30)
            if psutil.virtual_memory().available / (1024**3) < 0.8:
                proc.terminate()
                raise RuntimeError("Soak aborted cleanly due to host memory pressure (<0.8GB free)")
            samples.append(_sample_container())

        out, _ = proc.communicate(timeout=30)
        elapsed = time.perf_counter() - t0
        samples.append(_sample_container())

        stats_file = pathlib.Path(f"{prefix}_stats.csv")
        agg_row: dict[str, str] = {}
        endpoints: list[dict[str, object]] = []
        if stats_file.exists():
            with stats_file.open() as fh:
                for r in csv.DictReader(fh):
                    if r.get("Name") == "Aggregated":
                        agg_row = r
                    elif r.get("Name") and not r["Name"].endswith("[init]"):
                        endpoints.append({
                            "name": r["Name"],
                            "requests": int(r["Request Count"] or 0),
                            "failures": int(r["Failure Count"] or 0),
                            "rps": round(float(r.get("Requests/s") or 0.0), 2),
                            "p50_ms": float(r.get("50%") or 0.0),
                            "p95_ms": float(r.get("95%") or 0.0),
                            "p99_ms": float(r.get("99%") or 0.0),
                            "max_ms": float(r.get("Max Response Time") or 0.0),
                        })

        # Compute early vs mid vs late window p50/p95/p99 latency drift from stats_history
        hist_file = pathlib.Path(f"{prefix}_stats_history.csv")
        hist_rows = []
        if hist_file.exists():
            with hist_file.open() as fh:
                for r in csv.DictReader(fh):
                    if r.get("Name") == "Aggregated" and int(r.get("Total Request Count") or 0) > 0:
                        hist_rows.append(r)

        def _window_stats(slice_rows: list[dict[str, str]]) -> dict[str, float]:
            if not slice_rows:
                return {}
            p50s = [float(r["50%"]) for r in slice_rows if r.get("50%") not in (None, "", "N/A")]
            p95s = [float(r["95%"]) for r in slice_rows if r.get("95%") not in (None, "", "N/A")]
            p99s = [float(r["99%"]) for r in slice_rows if r.get("99%") not in (None, "", "N/A")]
            return {
                "mean_p50_ms": round(sum(p50s) / max(len(p50s), 1), 2),
                "mean_p95_ms": round(sum(p95s) / max(len(p95s), 1), 2),
                "mean_p99_ms": round(sum(p99s) / max(len(p99s), 1), 2),
            }

        n_h = len(hist_rows)
        third = max(1, n_h // 3)
        early_w = _window_stats(hist_rows[:third])
        mid_w = _window_stats(hist_rows[third : 2 * third])
        late_w = _window_stats(hist_rows[2 * third :])

    req_total = int(agg_row.get("Request Count") or 0)
    fail_total = int(agg_row.get("Failure Count") or 0)
    lock_or_trace_errors = _check_backend_lock_errors(start_iso)

    rss_vals = [float(s["rss_mb"]) for s in samples]
    cpu_vals = [float(s["cpu_pct"]) for s in samples]
    wal_vals = [float(s["wal_mb"]) for s in samples]
    fd_vals = [int(s["open_fds"]) for s in samples]

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "workload": "MixedUser (50% GET /transactions, 20% GET /analytics/overview, 30% POST /live-trades)",
        "users": args.users,
        "duration_s": round(elapsed, 2),
        "total_requests": req_total,
        "failed_requests": fail_total,
        "error_rate_pct": round(fail_total / max(req_total, 1) * 100.0, 4),
        "throughput_rps": round((req_total - fail_total) / max(elapsed, 1e-6), 2),
        "p50_ms": float(agg_row.get("50%") or 0.0),
        "p95_ms": float(agg_row.get("95%") or 0.0),
        "p99_ms": float(agg_row.get("99%") or 0.0),
        "max_ms": float(agg_row.get("Max Response Time") or 0.0),
        "endpoints": endpoints,
        "latency_drift": {
            "early_third": early_w,
            "middle_third": mid_w,
            "final_third": late_w,
        },
        "resource_stability": {
            "sample_count": len(samples),
            "rss_start_mb": rss_vals[0],
            "rss_end_mb": rss_vals[-1],
            "rss_peak_mb": max(rss_vals),
            "rss_growth_mb": round(rss_vals[-1] - rss_vals[0], 2),
            "cpu_mean_pct": round(sum(cpu_vals) / max(len(cpu_vals), 1), 2),
            "cpu_peak_pct": max(cpu_vals),
            "db_start_mb": samples[0]["db_mb"],
            "db_end_mb": samples[-1]["db_mb"],
            "wal_peak_mb": max(wal_vals),
            "wal_end_mb": wal_vals[-1],
            "fds_start": fd_vals[0],
            "fds_end": fd_vals[-1],
            "fds_peak": max(fd_vals),
            "backend_lock_or_traceback_errors": lock_or_trace_errors,
        },
        "samples": samples,
    }
    SOAK_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2))


if __name__ == "__main__":
    main()
