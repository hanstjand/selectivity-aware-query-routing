# Methodology

This document defines the current runner's methods, metrics and decisions, following the project
proposal. The question is whether a cached row estimate and one calibrated threshold can choose between
exact search and iterative HNSW while meeting the quality targets. No new index type is built; PostgreSQL
and pgvector are used unmodified.

## Data and workload

Download Qdrant's public `laion-small-clip.tgz` and verify its configured SHA-256. The full experiment
stores 100,000 vectors with 512 dimensions. Source float16 values are converted losslessly to float32.
Point IDs remain row indices. The metadata filter is `similarity BETWEEN lo AND hi`; this attribute
is distinct from the cosine distance to the query vector.

Deduplicate test query vectors and select 300 with the configured random seed. Split query IDs into
210 calibration and 90 test vectors. All nine filters of a query stay together. Generate quantile
range windows at 0.1%, 0.5%, 1%, 2%, 5%, 10%, 25%, 50%, and 90% target selectivity. Count boundary ties
when recording actual selectivity. Zero-imputed metadata remains stored but is excluded from windows.

NumPy computes exact cosine top-k results in float64 from the same float32 inputs as PostgreSQL.
Break equal-distance ties by ID. Before accepting new ground truth, reproduce the public benchmark's
IDs under its original filters, requiring mean overlap of at least 0.99 and tie-aware overlap of exactly 1.0.
Small tie differences are logged; unexplained differences fail preparation.

## Database and methods

Docker runs PostgreSQL 17 with pgvector 0.8.7 (`docker-compose.yml`): defaults except `shared_buffers=2GB`,
maintenance memory for the index build, and `jit=off`. Planner cost constants are untouched.
Load with binary COPY, create a metadata B-tree and cosine HNSW index, then VACUUM FREEZE ANALYZE.
Vectors are stored inline, and table autovacuum is disabled during the static experiment.

| Method | Behavior |
|---|---|
| B1 | Exact filtering and distance ranking; `enable_indexscan=off` excludes HNSW |
| B2-plain | Forced HNSW; iterative scanning off |
| B2-iter | Forced HNSW; `hnsw.iterative_scan=relaxed_order` |
| B3 | PostgreSQL planner's choice, with the shared fixed HNSW settings |
| P1 | Estimated rows ≤ T selects B1; otherwise selects B2-iter |
| Oracle | Faster measured B1/B2-iter result per configuration, without enforcing quality |

The proposal describes B1 as B-tree filtering followed by exact ranking. B1 sets `enable_indexscan=off`,
pgvector's documented way to get exact search: HNSW is reachable only through an index scan, so it cannot
be used, while PostgreSQL still chooses between a bitmap B-tree scan and a sequential scan for the filter.
Plans are recorded. B1 is exact in both cases.

For B2, adding `0.0::float8` to the metadata expression prevents the B-tree from taking over the
query. Finite values are unchanged; verification checks predicate equivalence. All methods share fixed
HNSW settings: m=16, ef_construction=64, ef_search=100, max_scan_tuples=20000, scan_mem_multiplier=1.
Iterative scanning can stop before returning k valid rows; completeness is measured, not assumed.

Each method keeps one connection. Prepared statements are disabled so queries use their actual filter
parameters. Read back session settings and check every method/configuration with EXPLAIN. Abort on an
incorrect forced plan or changed statistics. Prewarm the table and indexes before timing.

## Estimation and calibration

Read `pg_class` and `pg_stats` once. Cache table row count, histogram bounds, most-common-value
frequencies, and null fraction. Interpolate linearly inside histogram buckets:

```text
estimated rows = table rows × [P(value ≤ hi) − P(value < lo)]
```

Routing performs no database queries. Explicit counts are used only during correctness checks.

Run B1, B2-plain, B2-iter, and B3 on the calibration split. For candidate thresholds 0, infinity, and
midpoints between distinct row estimates, simulate choosing the measured B1 or B2-iter result.
Add the measured routing overhead. Choose the lowest mean latency subject to mean strict Recall@10 ≥
0.95 and completeness ≥ 99%. Break ties by lower p95, then larger T. Freeze T, settings, and the
configuration/statistics hashes and a hash of the calibration measurements before the held-out phase.
Reject test rows during calibration. Evaluation verifies those hashes before opening database sessions.

## Measurements and report

Run one discarded warm-up and five timed repetitions for the full experiment. Randomly interleave
query/method pairs within each pass. The smoke configuration uses fewer vectors and repetitions only
for development. Experiments are sequential on one host with a warm cache.

Latency surrounds execute plus fetch; P1 also includes estimation and the routing decision. Store
returned IDs, errors, routing decisions, and overhead. Aggregate each configuration's latency by its
median repetition, then report p50, p95, and mean over configurations.

Strict Recall@10 is ID overlap with exact ground truth divided by min(10, eligible rows). An empty
eligible set has undefined recall and is excluded from recall means. Completeness requires returning
min(10, eligible rows). Errors are incomplete and have zero recall for nonempty eligible sets.
Tie-tolerant recall is retained internally to diagnose float-rounding differences; success criteria
always use strict recall.

Evaluate the held-out split against the proposal's targets: recall ≥ 0.95, completeness ≥ 99%, and
p50/p95 no slower than the best qualifying fixed baseline. Report results overall and at every
selectivity level, including failures. Oracle gain is `(best − P1) / (best − Oracle)` for each latency
statistic. Mark it unavailable when no baseline qualifies or the denominator offers negligible
headroom (below 10 µs or 1% of the best baseline, whichever is larger).

The report contains the method rows (plus B3+iter when timed), success criteria, estimation errors, and
the plots. HNSW settings are fixed in advance. `configs/full.yaml` also enables the paper's extras:
four calibration-only HNSW variants (ef_search 40 and 200, strict ordering, max_scan_tuples 100,000),
reported in `calibration_sensitivity_*.csv` and `hnsw_sensitivity.png` and never used to choose T; a
pre-registered recall guard that raises ef_search from 100 to 200 for every method if B2-iter's
calibration recall at the broadest level is below 0.95 (decided before T); the supplementary B3+iter on
the test split; and paired query-vector bootstrap intervals (2,000 resamples overall, 1,000 per level) in
`bootstrap_ci_test*.csv` and `latency_comparison_ci.csv`. `configs/smoke.yaml` leaves them off.

The measurements in `results/full/` were taken on 25 November 2026 on a Windows 10 host (Intel Core i7-8700, 32 GB RAM) with PostgreSQL
in Docker (`env/host_env.json`, `env/server_env.json`). Absolute timings depend on the host, cache
state, and database build, so a rerun produces different timings and possibly a different threshold.
The saved-result tests check that the committed measurements reproduce the frozen threshold, every
held-out routing decision, and every reported table. Success targets are evaluated as measured, including
the levels where P1 fails them.

## Audit safeguards and paper provenance

`prepare.py` verifies the exact result's count, distinct IDs, dataset bounds and filter membership before
accepting a numerical near-tie. `benchmark.py` rejects IDs outside the dataset before indexing NumPy arrays
and rejects out-of-filter results before aggregation. Calibration measurements are fingerprinted in the
frozen router and checked before held-out timing.

Starting the held-out phase creates `test/started.json` before connecting to the database. That marker,
or existing held-out measurements/metadata, prevents subsequent benchmark and calibration commands from
reusing the run. Interrupted attempts also count. The complete pipeline checks this before preparation
or database setup. Use a fresh run ID for another experiment; report generation remains repeatable.

The current four-page paper uses `results/full-29757-1359/`, measured on 8 December 2026 with the runner
at commit `d56f7f3`, before the seven-module reorganization. That archived protocol includes eight
calibration methods and six timed test methods: 75,600 and 24,300 timed executions respectively.
The current runner restores that protocol with `configs/full.yaml`: eight calibration methods (four
baselines and four HNSW variants) and six timed test methods (four baselines, B3+iter and P1), the same
75,600 and 24,300 timed executions. The Oracle is calculated, not timed.
Overall archived intervals use 2,000 paired query-cluster resamples; per-level intervals use 1,000.

The pre-reorganization audit reproduced all 2,700 ground-truth configurations, checked all 99,900 timed
records, reconstructed calibration and headline metrics, and passed 86 tests including database checks.
Those are historical audit results, not a claim that the reorganized code collected that experiment.
The report's generated provenance records hashes of its archived inputs. Retain that run when rebuilding
the paper; changing measurement sources requires reviewing the reported protocol and narrative too.
