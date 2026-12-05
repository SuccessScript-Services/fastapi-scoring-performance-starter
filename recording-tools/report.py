"""Measure the running scoring service and append one row to a results CSV.

Usage (run from the repo root, with the container running):
    ~/bench-venv/bin/python ~/Documents/recording-tools/report.py before "Original starter"
    ~/bench-venv/bin/python ~/Documents/recording-tools/report.py after "Final build"

Each run:
  1. runs bench/load.py and reads its p50 / p95 / p99 latency,
  2. computes the maximum relative error of score_batch inside the container
     against the same float64 reference softmax as tests/test_accuracy.py,
  3. reads the container's memory use and its CPU / memory limits,
  4. reads the Docker image size,
then appends the row to "final output 2.csv" (override with CSV_PATH).

Environment: CONTAINER (default scoring-api), CSV_PATH, plus anything
bench/load.py reads (BASE_URL, BATCH_SIZE, NUM_RUNS, ...).
"""
import csv
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()  # run from the repo root
CONTAINER = os.getenv("CONTAINER", "scoring-api")
CSV_PATH = Path(os.getenv("CSV_PATH", ROOT / "final output 2.csv"))

ACCURACY_CODE = """
import numpy as np
from app.score import score_batch
rng = np.random.default_rng(42)
X = rng.normal(size=(1000, 10))
shifted = X - np.max(X, axis=1, keepdims=True)
expected = np.exp(shifted) / np.sum(np.exp(shifted), axis=1, keepdims=True)
actual = np.asarray(score_batch(X)).astype(np.float64)
err = np.abs(actual - expected) / np.maximum(np.abs(expected), 1e-12)
print(repr(float(np.max(err))))
"""

FIELDS = [
    "timestamp_utc", "stage", "description",
    "batch_rows", "measured_runs", "p50_ms", "p95_ms", "p99_ms",
    "max_relative_error", "accuracy_within_1e-6",
    "memory_used_mib", "memory_limit_mib", "cpu_limit",
    "image_disk_usage", "image_content_size_mb",
]


def run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs).stdout.strip()


def to_mib(text):
    value, unit = re.match(r"([\d.]+)\s*([KMG]i?B|B)", text).groups()
    scale = {"B": 1 / 2**20, "KiB": 1 / 1024, "KB": 1 / 1024, "MiB": 1, "MB": 1,
             "GiB": 1024, "GB": 1024}[unit]
    return round(float(value) * scale, 1)


def benchmark():
    out = subprocess.run([sys.executable, str(ROOT / "bench" / "load.py")],
                         check=True, capture_output=True, text=True).stdout
    print(out, end="")
    grab = lambda label: re.search(rf"{label}:\s*([\d.]+)", out).group(1)
    return {
        "batch_rows": grab("Batch rows"),
        "measured_runs": grab("Measured runs"),
        "p50_ms": grab("p50 latency"),
        "p95_ms": grab("p95 latency"),
        "p99_ms": grab("p99 latency"),
    }


def accuracy():
    err = float(run(["docker", "exec", "-i", CONTAINER, "python", "-"], input=ACCURACY_CODE))
    return {"max_relative_error": f"{err:.8g}", "accuracy_within_1e-6": "PASS" if err <= 1e-6 else "FAIL"}


def container():
    used, limit = run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", CONTAINER]).split(" / ")
    nano_cpus, image_id = run(["docker", "inspect", "-f", "{{.HostConfig.NanoCpus}} {{.Image}}", CONTAINER]).split()
    content = int(run(["docker", "image", "inspect", "-f", "{{.Size}}", image_id]))
    disk = ""
    for line in run(["docker", "images", "--no-trunc", "--format", "{{.ID}} {{.Size}}"]).splitlines():
        ident, size = line.split(" ", 1)
        if ident == image_id:
            disk = size
            break
    return {
        "memory_used_mib": to_mib(used),
        "memory_limit_mib": to_mib(limit),
        "cpu_limit": int(nano_cpus) / 1e9 if int(nano_cpus) else "none",
        "image_disk_usage": disk,
        "image_content_size_mb": round(content / 1e6, 1),
    }


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if not (ROOT / "bench" / "load.py").exists():
        sys.exit("Run this from the repo root (the folder that has bench/load.py).")
    row = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "stage": sys.argv[1],
        "description": " ".join(sys.argv[2:]),
    }
    row.update(benchmark())
    row.update(accuracy())
    row.update(container())

    new_file = not CSV_PATH.exists()
    with CSV_PATH.open("a", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)

    for key in FIELDS[3:]:
        print(f"{key}: {row[key]}")
    print(f"Row added to {CSV_PATH}")


if __name__ == "__main__":
    main()
