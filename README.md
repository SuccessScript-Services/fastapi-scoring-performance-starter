# FastAPI Scoring Performance Investigation

This is an intentionally unfinished starter repository for a performance
engineering task. It contains two issues that must be investigated:

1. `app/score.py` uses a bit-manipulation approximation for `exp()` that
   does not meet the accuracy requirement.
2. `app/score.py` processes rows in a Python loop. The real latency bottleneck
   must be established by profiling, not assumed.

## Acceptance targets

- Batch size: 10,000 rows
- Docker CPU limit: 1 CPU
- Docker memory limit: 512 MB
- Maximum relative error against float64 reference: `1e-6`
- p95 request latency: `90 ms` or less
- Docker image size: `400 MB` or less

These are targets, not measured results.

## Project structure

- `app/main.py`: FastAPI health and scoring endpoints
- `app/score.py`: intentionally flawed scoring implementation
- `tests/test_accuracy.py`: float64 reference accuracy test
- `bench/load.py`: 10,000-row HTTP benchmark
- `Dockerfile`: container build
- `docker-compose.yml`: CPU and memory limits

## Run locally

Use Python 3.11.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

Run the initial accuracy test. It is expected to fail:

```bash
pytest tests/test_accuracy.py -v
```

Start the API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In another terminal:

```bash
python bench/load.py
```

## Run in Docker

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f scoring-api
```

Check health:

```bash
curl http://localhost:8000/health
```

Run the benchmark from the host:

```bash
python bench/load.py
```

Inspect container resource usage:

```bash
docker stats scoring-api
docker exec scoring-api cat /sys/fs/cgroup/cpu.max
docker exec scoring-api cat /sys/fs/cgroup/cpu.stat
docker exec scoring-api cat /sys/fs/cgroup/memory.current
```

Run tests inside the container:

```bash
docker compose exec scoring-api pytest tests/test_accuracy.py -v
```

## Developer instructions

Do not fix the starter code before capturing the baseline. First record the
failing accuracy test, baseline latency, profiler output, Docker resource
statistics, and numerical-library thread information.

Then compare the proposed alternatives and select a solution based on actual
measurements. Preserve the original scoring semantics and the stated
container limits.

The benchmark measures HTTP request latency, including serialization and
network overhead. Record that fact when reporting results. Do not claim the
90 ms target is met unless the measured p95 is at or below 90 ms under the
specified conditions.
