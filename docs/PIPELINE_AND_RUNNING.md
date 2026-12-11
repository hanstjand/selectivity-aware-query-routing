# Pipeline and running guide

This guide explains the experiment and how to run it in **Windows Command Prompt (CMD)**.
For the research definitions and proposal comparison, see [METHODOLOGY.md](METHODOLOGY.md).

**Copy one command block at a time, press Enter, and wait for that command to finish.**
Keep the same CMD window open so the run-ID variables remain available. Commands such as
`set "FULL_RUN_ID=..."` use CMD syntax.

## 1. What the project does

The project tests whether choosing a search method for each query improves filtered vector search.
It estimates how many rows match a metadata range using cached PostgreSQL statistics, then applies:

```text
estimated matching rows <= T  -> exact search (B1)
estimated matching rows >  T  -> iterative HNSW (B2-iter)
```

The router is called **P1** in the code and results, and **B4** in the proposal PDF.
Estimating and routing do not issue a COUNT(*) query. Their cost is included in P1's measured latency.

| Method | What it does |
|---|---|
| B1 | Exact distance ranking after filtering; PostgreSQL may choose a B-tree bitmap or sequential scan |
| B2-plain | Forced HNSW search with post-filtering and iterative scanning disabled |
| B2-iter | Forced HNSW search with iterative scanning enabled; scan limits can still cause incomplete results |
| B3 | PostgreSQL's own plan choice under the shared HNSW settings |
| P1 / B4 | Chooses B1 or B2-iter using the estimated matching-row count and calibrated threshold T |
| Oracle | Evaluation reference: the faster measured routing arm for each query, in hindsight, ignoring quality |

## 2. Pipeline

`fvs all` runs these eight stages in order:

| Stage | What happens | Main output |
|---|---|---|
| `download` | Download the public LAION/CLIP benchmark if needed, validate the archive checksum, and extract it | `data/raw/laion-small-clip/` |
| `prepare` | Select query vectors, split them into calibration/test sets, generate range filters, check the benchmark's original IDs, and compute exact NumPy ground truth | `data/processed/<run-id>/` |
| `db-setup` | Load vectors and metadata, build B-tree/HNSW indexes, run ANALYZE, and save statistics and environment details | `results/<run-id>/env/` |
| `verify` | Check stored data, cosine distances, filter counts, exact results, and estimated row counts | `results/<run-id>/verify/` |
| `bench --phase calibration` | Audit settings and plans, warm up, and measure the four baselines on the calibration split | `results/<run-id>/calibration/` |
| `calibrate` | Choose T to minimize simulated mean latency subject to recall/completeness targets, then freeze the router | `calibration/frozen_router.json` |
| `bench --phase test` | Evaluate baselines and the frozen router on held-out query vectors | `results/<run-id>/test/` |
| `report` | Calculate metrics, success criteria, six figures, and tables from saved measurements | `results/<run-id>/report.md` |

The split is by **query vector**: all nine filters of a query stay together. Calibration uses 70% of
the query vectors; evaluation uses the remaining 30%. Threshold selection does not use held-out measurements.

Calibration is **offline**. During a live query the router estimates matching rows and compares that estimate
with frozen T; it does not recalibrate T. Online calibration is outside this project's scope.

| Setting | Smoke: `configs/smoke.yaml` | Full: `configs/full.yaml` |
|---|---|---|
| Base vectors | 5,000 | 100,000 |
| Dimensions and distance | 512, cosine | 512, cosine |
| Query vectors | 20 | 300 |
| Filters per query | 9 | 9 |
| Total query/filter configurations | 180 | 2,700 |
| Calibration/test query vectors | 14 / 6 | 210 / 90 |
| Warm-up passes | 1 | 1 |
| Timed repetitions | 2 | 5 |
| Requested neighbors, k | 10 | 10 |

The selectivity levels are 0.1%, 0.5%, 1%, 2%, 5%, 10%, 25%, 50%, and 90%.
Smoke runs check that the pipeline works; use the full configuration for the proposal experiment.

## 3. Start the environment

You need Docker Desktop with its Linux engine running and `uv` installed. The project pins Python 3.12
through `.python-version`. The commands below use `uv` to manage the Python environment, so manual
activation of `.venv` is optional.

Open CMD and enter the project directory:

```cmd
cd /d "C:\Users\desri\selectivity-aware-query-routing"
```

Install or synchronize dependencies:

```cmd
uv sync
```

Open Docker Desktop and wait for its engine to start. Start PostgreSQL:

```cmd
docker compose up -d
```

Check the container:

```cmd
docker compose ps
```

Wait until `fvs-postgres` shows **healthy**. If it shows `health: starting`, give it time and check again.
The database is exposed on `127.0.0.1:55432`. Full runs use database `fvs`; smoke runs use `fvs_smoke`.

## 4. Run the smoke experiment

Create a fresh run ID:

```cmd
set "RUN_ID=smoke-%RANDOM%-%RANDOM%"
```

Check the value in a separate command:

```cmd
set RUN_ID
```

It should look like `RUN_ID=smoke-12345-6789`. The numbers will differ. The value should contain only
the run name, with no quotes or command text after it.

Start the complete smoke pipeline:

```cmd
uv run fvs all --config configs/smoke.yaml --run-id "%RUN_ID%"
```

Watch the progress in the terminal. Wait until the CMD prompt returns. A successful run ends with messages
such as `report written to ...`; inspect any errors before proceeding.

Open the results report:

```cmd
notepad "results\%RUN_ID%\report.md"
```

## 5. Run the automated tests

After the smoke experiment finishes, run:

```cmd
uv run pytest -q
```

The tests check calculations, routing, calibration safeguards, benchmark orchestration, actual database
queries, and the end-to-end pipeline. Passing tests verifies software behavior; the benchmark results
evaluate the research hypothesis. Run tests separately from benchmarks so they do not affect query timings.

Tests marked `db` need the running PostgreSQL container and downloaded data. The five integration tests
also read the default smoke artifacts under `data/processed/smoke/` and `results/smoke/`. The end-to-end
test uses its own `fvs_pytest` database and temporary results directory.

On a fresh checkout, a smoke run with a custom ID does not create those default artifact paths. If tests
skip because the default smoke setup is missing, prepare it after other measurements finish:

```cmd
uv run fvs prepare --config configs/smoke.yaml
```

```cmd
uv run fvs db-setup --config configs/smoke.yaml
```

Then run `uv run pytest -q` again. These setup commands recreate the smoke table and indexes.

To run only tests that do not need PostgreSQL:

```cmd
uv run pytest -m "not db" -q
```

## 6. Run the full proposal experiment

Create a new ID for the full run:

```cmd
set "FULL_RUN_ID=full-%RANDOM%-%RANDOM%"
```

Verify it separately:

```cmd
set FULL_RUN_ID
```

The output should look like `FULL_RUN_ID=full-12345-6789`.

Start the full pipeline:

```cmd
uv run fvs all --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

Keep the machine otherwise idle while queries are being timed. Let the run finish before starting
tests or another benchmark. Runtime depends on the host and database environment.

Open the report after completion:

```cmd
notepad "results\%FULL_RUN_ID%\report.md"
```

For every new measurement, generate a fresh run ID. **Keep the same ID throughout one pipeline run.**
A run ID chooses output directories; it does not create a separate database. Runs using the same
configuration share a database, so run them sequentially.

## 7. Find logs and results

The terminal displays live progress. Each CLI invocation also saves a timestamped log under
`results/<run-id>/logs/`.

For a smoke run, open its log folder after the command finishes:

```cmd
explorer "results\%RUN_ID%\logs"
```

For a full run:

```cmd
explorer "results\%FULL_RUN_ID%\logs"
```

For an `all` invocation, choose the newest file named `all-YYYYMMDD-HHMMSS.log`. Individual steps have
names such as `prepare-...log` or `bench-...log`.

While the experiment is running, read progress in the terminal or browse the log folder in File Explorer.
After a failure, copy the last terminal lines, including the traceback; the log file may not contain
the exception traceback.

| File or folder inside the run directory | Use it for |
|---|---|
| `logs/*.log` | Progress messages and completed stages |
| `report.md` | Human-readable experimental results and interpretation |
| `tables/success_criteria.csv` | Overall and per-level PASS/FAIL results and oracle gain |
| `tables/summary_test_overall.csv` | Held-out latency, recall, and completeness per method |
| `tables/summary_test_by_level.csv` | Results for each selectivity level |
| `figures/` | Generated charts |
| `calibration/frozen_router.json` | Selected threshold, HNSW configuration, constraints, and input hashes |
| `test/phase_meta.json` | Timed execution count, query errors, and phase duration |
| `env/` | Database setup details, statistics snapshot, and environment records |

**A log records execution progress. `report.md` contains the experiment's results.**

## 8. Read the outcome

Use the full run's held-out results to assess the proposal:

1. P1 mean strict Recall@10 must be at least **0.95** and completeness at least **99%**.
2. Its p50 and p95 latency are compared with the best qualifying baseline for each statistic.
3. The report shows how much of the hindsight Oracle's latency gain P1 captures.

Read both overall and per-selectivity results, including failures. Overall improvements do not imply that
P1 wins at every level. A run can finish successfully while a research success criterion fails.
Hardware and database statistics can change absolute latencies and the calibrated threshold.

The four-page paper uses archived run `full-29757-1359`, collected before the code was reorganized.
Its saved analysis includes sensitivity variants and bootstrap intervals; the current runner produces
the same analyses with `configs/full.yaml`. A new run gives slightly different absolute timings and
threshold; see [the report notes](../report/README.md) before replacing the paper's results.

## 9. Run individual stages instead of `all`

Use this sequence if you want to inspect each stage. Begin with a **fresh** `FULL_RUN_ID`, using the
creation and verification commands in section 6. Execute each block separately and inspect any failure
before moving on. This sequence is an alternative to running `fvs all` for that ID.

```cmd
uv run fvs download --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs prepare --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs db-setup --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs verify --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs bench --config configs/full.yaml --phase calibration --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs calibrate --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs bench --config configs/full.yaml --phase test --run-id "%FULL_RUN_ID%"
```

```cmd
uv run fvs report --config configs/full.yaml --run-id "%FULL_RUN_ID%"
```

Once held-out evaluation starts, that run's benchmark and calibration commands are locked against reruns.
An interrupted held-out attempt also counts. Use a fresh ID and start the pipeline again for another
measurement. Keep configuration and calibration inputs unchanged between calibration and evaluation.

If only report generation failed, fix that issue and rerun the `report` command for the existing ID.
Report generation reads saved measurements and can be repeated without timing queries again.

## 10. Common CMD problems

| Symptom | What to do |
|---|---|
| `RUN_ID` contains `uv run fvs ...` | Two commands were joined during pasting. Run the `set` assignment alone, press Enter, then check it with `set RUN_ID` before starting the pipeline |
| `dir` reports `Parameter format not correct` and mentions `smoke.yaml` | Inspect the variable with `set RUN_ID`; reset it if it contains extra command text |
| A variable prints literally as `%RUN_ID%` in a path | The variable is missing in this CMD window. Restore the exact existing run name, or create a new ID for a new experiment |
| Docker reports it cannot connect to its engine | Open Docker Desktop, wait for the Linux engine, then retry `docker compose up -d` |
| Container shows `health: starting` | Wait and run `docker compose ps` again |
| `held-out evaluation already started ... use a new --run-id` | Generate a new ID and run the pipeline again; keep the existing results |
| `config changed after calibration` or frozen-input hash mismatch | Start a fresh run with consistent inputs |
| Notepad offers to create a missing `report.md` | Check the run ID and log; the report may not have been generated yet |
| Tests are skipped | Read pytest's skip reason, check Docker/database availability, and check the default smoke setup described in section 5 |

Variables exist only in the CMD window where you set them. To reopen an existing run from a new window,
use its exact folder name rather than generating another random ID. For example:

```cmd
set "RUN_ID=smoke-27765-12995"
```

This selects that existing run for commands such as opening its report; creating the variable does not
execute the experiment.
