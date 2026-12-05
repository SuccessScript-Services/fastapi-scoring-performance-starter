# Recording Script: FastAPI Scoring Optimization (v3, WHERE on every action)

## How to read this script

| Mark | Meaning |
|---|---|
| Plain text | What you say |
| **▶ DO:** | The action |
| `code` | Type it in the **Terminal at the bottom of PyCharm**, then press Return |
| ↑ | Up arrow to recall a command. Say it the first time: "I'm pressing the up arrow to bring back the last command." |
| (expect …) | The quiet-Mac result. Say the number you actually see. |

**The WHERE rule (check 24):** before **every** action, say **what** you act on **and where it is on screen**. Repeat the place if more than 60 seconds pass on the same element. The script already has a WHERE phrase in every action line. Never skip it, even for an up-arrow re-run.

Standard places:
- **Terminal panel at the bottom of PyCharm**
- **editor in the middle of PyCharm**, line N of a file
- **Project panel on the left of PyCharm**
- **Docker Desktop, Containers list in the middle**

Other rules: type in bursts under 45 seconds, and talk while builds run.

## Pre-flight (before you press Record, not on camera)

1. Reset the project to the original starter. This keeps your old fix safe in a git stash.
   ```bash
   cd ~/PycharmProjects/fastapi-scoring-performance-starter && git stash && git status --short
   ```
   `git status` must print nothing.
2. Remove the old CSV, if there is one:
   ```bash
   rm -f ~/PycharmProjects/fastapi-scoring-performance-starter/"final output 2.csv"
   ```
3. Stop the old container:
   ```bash
   cd ~/PycharmProjects/fastapi-scoring-performance-starter && docker compose down
   ```
4. Open Docker Desktop (leave it running in the background).
5. Quit Claude, Chrome and anything heavy. Keep PyCharm, Docker Desktop, the recorder and Word.
6. Close the project in PyCharm so you start from the Welcome screen.

## Time plan

| Part | Time |
|---|---|
| Opening | 0–2 |
| Diagnose | 2–12 |
| Compare | 12–22 |
| Implement | 22–30 |
| Verify + CSV | 30–36 |
| Conclusion | 36–40 |

That leaves about 10 minutes of buffer.

## Part 1: Opening (0:00–2:00)

**▶ DO:** Start recording on the PyCharm Welcome screen.

Hi. In this recording I'm going to diagnose and optimize a FastAPI service that scores batches of data with a softmax function.

It has two known problems: the exponential is computed with an approximation, so results aren't accurate enough, and its response time inside Docker is too slow.

My targets:
- a maximum relative error of at most one times ten to the minus six
- a 95th-percentile latency of at most 130 milliseconds for a 10,000-row batch
- one CPU and 512 megabytes of memory for the container
- a Docker image of at most 400 megabytes

I'll work in four phases (diagnose, compare, implement, verify) and save the before-and-after results to a CSV file.

**▶ DO:** Click **Open** in the middle of the Welcome screen, select the starter folder, click **Open**.
I'm clicking the Open button in the middle of the PyCharm Welcome screen and selecting the fastapi-scoring-performance-starter folder.

**▶ DO:** Point at the Project panel.
The project is open. In the Project panel on the left of PyCharm:
- the app folder has the service code
- tests has the accuracy test
- bench has the load benchmark
- the Dockerfile and docker-compose.yml are at the bottom of the list

## Part 2: Phase 1, Diagnose (2:00–12:00)

Phase 1, diagnosis. I want to understand the code and see both failures before changing anything.

### 2a. Read the code (about 3 min)

**▶ DO:** In the Project panel on the left, expand **app** and double-click **main.py**.
In the Project panel on the left, I'm opening app, main.py. It opens in the editor in the middle.

**▶ DO:** Point at line 15, then line 21.
In the editor, on line 15, the /score endpoint takes rows of numbers. On line 17 it converts them to a float32 array and calls score_batch. On line 21 it returns a plain dictionary with a predictions key, so FastAPI encodes the response itself with its generic encoder. I'll measure that.

**▶ DO:** In the Project panel on the left, double-click **app/score.py**. Point at lines 4–13, then lines 28–36.
Now score.py, from the Project panel on the left. In the editor, lines 4 to 13 are fast_exp. It approximates e to the x with a bit trick: it scales the input, adds an offset, and reinterprets the integer bits as a float. That's the accuracy problem. Lower down, on lines 28 to 36, score_batch loops over the rows in Python, one at a time. That's my first latency suspect.

**▶ DO:** In the Project panel on the left, double-click **docker-compose.yml**. Point at lines 7–8.
docker-compose.yml, from the bottom of the Project panel. In the editor, lines 7 and 8 set one CPU and 512 megabytes, which I'll keep. There's no volume mount, so after each code change I rebuild.

**▶ DO:** In the Project panel on the left, double-click **tests/test_accuracy.py**. Point at line 6, then line 27.
tests, test_accuracy.py, from the Project panel on the left. In the editor:
- Line 6 is a float64 reference softmax.
- Line 21 computes the relative error.
- Line 27 asserts it's at most one times ten to the minus six, on 1,000 rows.

### 2b. Build, start and look in Docker Desktop (about 2 min)

**▶ DO:** View menu at the top → Tool Windows → Terminal.
I'm opening the terminal from the View menu at the top of the screen, Tool Windows, Terminal. It opens as a panel at the bottom of PyCharm.

In the Terminal at the bottom of PyCharm, I'm building and starting the service. The --build option rebuilds the image first.

**▶ DO:** `docker compose up -d --build`

While that runs: Docker builds from the Python 3.11 slim image, installs the requirements, and starts the container in the background.

**▶ DO:** Cmd+Tab to **Docker Desktop**. Click **Containers** in the left sidebar. Point at the **scoring-api** row in the list in the middle.
I'm switching to Docker Desktop. I'm clicking Containers in the left sidebar. In the containers list in the middle, scoring-api is running on port 8000.

**▶ DO:** Click the **scoring-api** row, then the **Stats** tab near the top.
I'm clicking the scoring-api row, then the Stats tab near the top. It shows CPU and memory usage, against the 512-megabyte limit.

**▶ DO:** Cmd+Tab back to PyCharm.
Back to PyCharm.

### 2c. Reproduce accuracy (about 1.5 min)

In the Terminal at the bottom of PyCharm, I'm running the accuracy test inside the container. I expect it to fail because of fast_exp. I'm using python -m pytest so the app package can be imported.

**▶ DO:** `docker compose exec scoring-api python -m pytest tests/test_accuracy.py -v`

It fails. The maximum relative error is 0.045 (expect 0.044995709), about 45,000 times the limit. Accuracy problem confirmed.

### 2d. Baseline benchmark, saved to the CSV (about 2 min)

In the Terminal at the bottom of PyCharm, I'll record the baseline with a small report script I prepared. It runs the official benchmark, bench/load.py:
- 5 warm-up and 30 measured requests of 10,000 rows from my Mac
- each timed as a whole HTTP request, including JSON

It also measures:
- the maximum relative error inside the container, against the same float64 reference as the test
- the container's memory, its CPU limit and the image size

Then it appends one row to a CSV called "final output 2.csv" in the project folder.

**▶ DO:** `~/bench-venv/bin/python ~/Documents/recording-tools/report.py before "Original starter"`

p95 is [value] (expect about 167–171 quiet). The error is 0.045 (FAIL). Memory is [value] of 512, the CPU limit is 1.0, and the image is [value] on disk. In the Project panel on the left, the new file "final output 2.csv" has appeared with the baseline row.

### 2e. Where does the time go? (about 2 min)

If most of the time isn't in the scoring, fixing the maths alone won't reach the target. In the Terminal at the bottom of PyCharm, I'll use Python's timeit module inside the container to time the scoring function by itself on 10,000 rows.

**▶ DO:** `docker compose exec scoring-api python -m timeit -s "import numpy as np; from app.score import score_batch as f; X=np.random.rand(10000,10)" "f(X)"`

Scoring takes about [value] milliseconds per batch (expect about 30).

Back in the Terminal at the bottom of PyCharm, now the response side: FastAPI's generic encoder plus the standard JSON library, on 10,000 rows of results.

**▶ DO:** `docker compose exec scoring-api python -m timeit -s "import numpy as np, json; from fastapi.encoders import jsonable_encoder as j; d={'p': np.random.rand(10000,10).tolist()}" "j(d)" "json.dumps(d)"`

Encoding the response takes about [value] milliseconds (expect about 53), more than the scoring itself. So there are two bottlenecks: the scoring loop and the response encoding.

### 2f. Threads (about 1.5 min)

In the Terminal at the bottom of PyCharm, I'm checking how many CPUs the container sees.

**▶ DO:** `docker compose exec scoring-api nproc`

It sees 10 (expect 10).

Still in the Terminal at the bottom, I'm reading the cgroup CPU quota.

**▶ DO:** `docker compose exec scoring-api cat /sys/fs/cgroup/cpu.max`

The quota is 100,000 out of 100,000 microseconds: one CPU. So NumPy's OpenBLAS could start ten threads competing for one CPU.

In the Terminal at the bottom of PyCharm, I'll re-time the scoring with OpenBLAS limited to one thread.

**▶ DO:** `docker compose exec -e OPENBLAS_NUM_THREADS=1 scoring-api python -m timeit -s "import numpy as np; from app.score import score_batch as f; X=np.random.rand(10000,10)" "f(X)"`

About the same (expect about 29–33 ms). Softmax is element-wise, not the matrix maths BLAS threads speed up, so threads aren't a factor. I'll leave the Docker configuration alone.

To sum up the diagnosis:
- Accuracy: fast_exp.
- Latency: the scoring loop and the response encoding. Threads aren't a factor.

⏱ About 12:00

## Part 3: Phase 2, Compare and decide (12:00–22:00)

Phase 2. My rules:
1. Pass one times ten to the minus six first.
2. Then the fastest wins.
3. Then the fewest dependencies, since the image is about 379 megabytes against 400.

### 3a. NumPy float64, vectorized (about 4 min)

**▶ DO:** Click the **score.py** tab at the top of the editor. Select lines 4 to 15 (`def fast_exp` down to the blank lines after its return) and press Delete.
In the editor in the middle, in the score.py tab, I'm selecting lines 4 to 15, the whole fast_exp function, and deleting it. NumPy's exact np.exp replaces it.

**▶ DO:** On line 11, change `dtype=np.float32` to `dtype=np.float64`.
In the editor, on line 11 of score.py, I'm changing float32 to float64 for precision.

**▶ DO:** Select lines 16 to 24 (`results = []` down to the last return) and type:
```python
    shifted = X - np.max(X, axis=1, keepdims=True)
    exp_values = np.exp(shifted)
    probabilities = exp_values / np.sum(exp_values, axis=1, keepdims=True)
    return probabilities.astype(np.float32)
```
In the editor, I'm replacing lines 16 to 24, the row loop, with four vectorized lines:
- the maximum and sum are taken per row with axis=1
- np.exp replaces fast_exp
- the result is returned as float32 like before, so main.py doesn't change

**▶ DO:** On lines 8–9, select the docstring sentence and type: `All rows are processed at once with NumPy's exact exponential.`
In the editor, on lines 8 and 9 of score.py, I'm updating the docstring to match the new code.

**▶ DO:** Click into the **Terminal at the bottom**. ↑ to `docker compose up -d --build`, Return.
I'm clicking into the Terminal at the bottom of PyCharm and pressing the up arrow to bring back the build command. Only the code layer changed, so this takes a few seconds.

In the Terminal at the bottom of PyCharm, I'm measuring this version's error against the test's own reference.

**▶ DO:** `docker compose exec scoring-api python -c "import numpy as np; from app.score import score_batch as f; from tests.test_accuracy import reference_softmax as r; X=np.random.default_rng(42).normal(size=(1000,10)); print(np.max(abs(f(X)-r(X))/r(X)))"`

The error is [value] (expect 5.87e-08), well inside the limit.

**▶ DO:** In the Terminal at the bottom, ↑ to the first timeit command (scoring only), Return.
In the Terminal at the bottom of PyCharm, up arrow to the scoring timeit. It takes about [value] milliseconds (expect about 0.5–1 ms), down from about 30.

### 3b. NumPy float32 (about 2 min)

**▶ DO:** Click into the **editor**, score.py **line 11**, change `float64` to `float32`.
In the editor in the middle, on line 11 of score.py, I'm trying float32, which has only about seven significant digits.

**▶ DO:** In the Terminal at the bottom: ↑ to build, Return. Then ↑ to the accuracy one-liner, Return.
In the Terminal at the bottom of PyCharm, rebuild, then the accuracy one-liner. The error is [value] (expect 4.43e-07). It passes, but with only about a twofold margin.

**▶ DO:** In the Terminal at the bottom, ↑ to the scoring timeit, Return.
Back in the Terminal at the bottom, the scoring timeit. A fraction of a millisecond faster: negligible. A thin margin for no real gain, so float64 wins.

**▶ DO:** In the editor, score.py line 11, change back to `float64`.
In the editor, on line 11 of score.py, back to float64.

### 3c. SciPy (about 2 min)

SciPy's softmax is the same formula I just wrote, so the real question is its cost. In the Terminal at the bottom of PyCharm, I'll install it in a throwaway container from the same base image and measure its size, without touching my image.

**▶ DO:** `docker run --rm python:3.11-slim sh -c "pip install -q scipy; du -shc /usr/local/lib/python3.11/site-packages/scipy* | tail -1"`

While it installs, about 20 seconds: this runs in a temporary container that's deleted afterwards.

In the Terminal at the bottom, SciPy is 149 megabytes (expect 149M), against about 21 megabytes of headroom. Rejected: it would break the image limit, and NumPy already scores in about a millisecond.

### 3d. Decide (about 1 min)

Decision:
- **Scoring:** NumPy float64, vectorized. It's accurate with a large margin and adds no dependency.
- **Rejected:** float32 for its thin margin, SciPy on size, and thread tuning because it had no effect.
- **Next:** the response encoding.

⏱ About 22:00

## Part 4: Phase 3, Implement (22:00–30:00)

### Step 1: measure the score.py fix (about 1.5 min)

**▶ DO:** In the Terminal at the bottom: ↑ to build, Return.
In the Terminal at the bottom of PyCharm, rebuilding with the float64 version.

**▶ DO:** In the Terminal at the bottom: ↑ to the pytest command, Return.
In the Terminal at the bottom, the test passes. Accuracy is fixed.

**▶ DO:** `~/bench-venv/bin/python bench/load.py`
In the Terminal at the bottom of PyCharm, the benchmark. p95 is [value] (expect 130–133), down, but not enough on its own.

### Step 2: skip FastAPI's generic encoder (about 2 min)

**▶ DO:** Click the **main.py** tab at the top of the editor. On a new **line 2**, type `from fastapi.responses import JSONResponse`.
In the editor in the middle, in the main.py tab, I'm adding a new line 2 that imports JSONResponse.

**▶ DO:** On **line 22**, change the return to: `return JSONResponse({"predictions": predictions.tolist()})`
In the editor, on line 22 of main.py, I'm returning a JSONResponse directly. That skips the jsonable_encoder pass over all 100,000 values.

**▶ DO:** In the Terminal at the bottom: ↑ build, Return. ↑ benchmark, Return.
In the Terminal at the bottom of PyCharm, rebuild and benchmark. p95 is [value] (expect about 94).

### Step 3: a faster JSON encoder (about 2.5 min)

**▶ DO:** In the editor, main.py, change `JSONResponse` to `ORJSONResponse` on **line 2** and **line 22**.
In the editor, on lines 2 and 22 of main.py, I'm switching to ORJSONResponse, which uses orjson, a compiled JSON library of about 1 megabyte.

**▶ DO:** In the Project panel on the left, double-click **requirements.txt**. On a new **line 7**, type `orjson==3.13.0`.
In the Project panel on the left, I'm opening requirements.txt. In the editor, on a new line 7, I'm pinning orjson 3.13.0 like the other packages.

**▶ DO:** In the Terminal at the bottom: ↑ build, Return.
In the Terminal at the bottom of PyCharm, rebuilding. requirements.txt changed, so Docker reinstalls the packages, which takes about 15 to 20 seconds.

**▶ DO:** In the Terminal at the bottom: ↑ benchmark, Return.
In the Terminal at the bottom, p95 is [value] (expect about 68 quiet, 107–119 busy).

### Step 4: parse the request with orjson (about 3 min)

The remaining server cost is the request side: the standard library parses 2 megabytes of JSON, then Pydantic validates 100,000 numbers one by one.

**▶ DO:** Click the **main.py** tab at the top of the editor and make four edits:
1. **Line 1:** add `, Request`, so it reads `from fastapi import FastAPI, HTTPException, Request`
2. **New line 4**, under `import numpy as np`: `import orjson`
3. **Line 17:** `async def score(request: Request):`
4. **New line 19**, the first line inside `try:`: `        data = orjson.loads(await request.body())`

In the editor, in the main.py tab:
- On line 1, I'm importing Request.
- On a new line 4, I'm importing orjson.
- On line 17, the endpoint now takes the raw request.
- On a new line 19, inside try, I'm parsing the body with orjson.

np.asarray still converts and validates the data, and the existing checks still return 400 for bad input.

**▶ DO:** In the Terminal at the bottom: ↑ build, Return. ↑ benchmark, Return.
In the Terminal at the bottom of PyCharm, rebuild and benchmark. p95 is [value] (expect about 80–88 busy).

**▶ DO:** `curl -H 'Content-Type: application/json' -d '[["a"]]' http://localhost:8000/score`
In the Terminal at the bottom, bad input is still rejected with a 400. Before, it was FastAPI's 422. That's a trade-off I'll note.

### Step 4b: send float32 values directly (about 1.5 min)

**▶ DO:** In the editor, main.py **line 24**, delete `.tolist()`, so it reads `return ORJSONResponse({"predictions": predictions})`
In the editor, on line 24 of main.py, I'm deleting .tolist(). ORJSONResponse can serialize the float32 NumPy array directly, at float32's own precision. That shrinks the response from about 2 megabytes to 1.15.

**▶ DO:** In the Terminal at the bottom: ↑ build, Return. ↑ benchmark, Return.
In the Terminal at the bottom of PyCharm, rebuild and benchmark. p95 is [value] (expect about 72 busy).

### Step 5: review

**▶ DO:** `git diff --stat`
In the Terminal at the bottom of PyCharm, git diff shows three files changed: score.py, main.py and requirements.txt. The Dockerfile and docker-compose.yml are untouched, so the limits are unchanged.

⏱ About 30:00

## Part 5: Phase 4, Verify and save the CSV (30:00–36:00)

**▶ DO:** In the Terminal at the bottom: ↑ to the pytest command, Return.
In the Terminal at the bottom of PyCharm, the accuracy test on the final build: PASSED.

In the Terminal at the bottom of PyCharm, I'm running the same report script as the baseline, for the final build. It adds the "after" row to the CSV.

**▶ DO:** `~/bench-venv/bin/python ~/Documents/recording-tools/report.py after "Final build"`

p95 is [value], under 130. The error is [value] (PASS), memory is [value] of 512 megabytes, the CPU limit is 1.0, and the image is [value] on disk, under 400.

**▶ DO:** In the Terminal at the bottom: ↑, Return (second "after" run).
In the Terminal at the bottom, once more to check it's stable: p95 is [value].

**▶ DO:** Cmd+Tab to **Docker Desktop**, **Containers** in the left sidebar, click **scoring-api**, then the **Stats** tab.
I'm switching to Docker Desktop, Containers in the left sidebar, scoring-api, Stats tab: the final container stays well under 512 megabytes.

**▶ DO:** Cmd+Tab back to PyCharm. In the Project panel on the left, double-click **final output 2.csv**.
Back in PyCharm. In the Project panel on the left, I'm opening "final output 2.csv". In the editor in the middle, it has:
- the "before" row: p95 [value], error 0.045, FAIL
- the "after" rows: p95 [value], PASS
- memory, CPU limit and image size for each

That's my before-and-after results file.

⏱ About 36:00

## Part 6: Conclusion (36:00–40:00)

To summarize:
- **Accuracy:** the error went from 0.045 to [value], under one times ten to the minus six.
- **Latency:** p95 went from [baseline] milliseconds to [final], under 130, measured the same way.
- **Resources:** still one CPU, [value] of 512 megabytes, and a [value] image, under 400.

There were two root causes:
- **Accuracy:** the bit-trick fast_exp.
- **Latency:** the Python row loop and the response encoding.

My choices:
- **Vectorized NumPy in float64:** accurate, with no new dependency.
- **orjson:** the only dependency I added, about 1 megabyte, for both the response and the request.

Trade-offs:
- Non-numeric input now returns 400 instead of 422.
- Scores are printed at float32 precision. The values are identical as float32.

What I rejected: float32 math for its thin margin, SciPy at 149 megabytes, and thread limits because they had no effect.

What I didn't change: the limits, the benchmark, the endpoint and the response format.

My deliverables are the optimized repo and the before-and-after CSV. Thanks for watching.

**▶ DO:** Stop recording.

## After recording (off camera): one command builds the zip

```bash
bash ~/Documents/recording-tools/make_deliverables.sh
```

This creates `~/Documents/Deliverables.zip`:
- `input 1/`: the original repo, from git HEAD
- `final output 1/`: your edited repo
- `final output 2.csv`: the CSV from the recording

Any older zip is moved to `~/Documents/recording-tools/old/`.

## If something goes wrong on camera

| Problem | What to say and do |
|---|---|
| `file or directory not found: test/...` | "The folder is tests, plural." Retype it. |
| `No module named 'app'` | "I need python -m so app is importable." |
| `Run this from the repo root` from report.py | In the Terminal at the bottom, run `cd ~/PycharmProjects/fastapi-scoring-performance-starter`, then ↑. |
| Baseline p95 about 300+ | Stop recording. The Mac is busy. |
| One p95 spike | "p50 is unchanged, so rerunning once." ↑ |
| Build fails | Say why, check Docker Desktop is running, rebuild once. |
| Port in use | `docker ps`, stop that container, then `docker compose up -d`. |
