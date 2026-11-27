import os
import time

import numpy as np
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "10000"))
NUM_RUNS = int(os.getenv("NUM_RUNS", "30"))
WARMUP_RUNS = int(os.getenv("WARMUP_RUNS", "5"))
N_FEATURES = int(os.getenv("N_FEATURES", "10"))


def main():
    rng = np.random.default_rng(42)
    batch = rng.normal(size=(BATCH_SIZE, N_FEATURES)).tolist()
    url = f"{BASE_URL.rstrip('/')}/score"

    latencies_ms = []
    for run_index in range(WARMUP_RUNS + NUM_RUNS):
        start = time.perf_counter()
        response = requests.post(url, json=batch, timeout=60)
        response.raise_for_status()
        elapsed_ms = (time.perf_counter() - start) * 1000

        if run_index >= WARMUP_RUNS:
            latencies_ms.append(elapsed_ms)

    print(f"Batch rows: {BATCH_SIZE}")
    print(f"Measured runs: {NUM_RUNS}")
    print(f"p50 latency: {np.percentile(latencies_ms, 50):.2f} ms")
    print(f"p95 latency: {np.percentile(latencies_ms, 95):.2f} ms")
    print(f"p99 latency: {np.percentile(latencies_ms, 99):.2f} ms")


if __name__ == "__main__":
    main()
