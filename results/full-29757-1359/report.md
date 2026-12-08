# Results: selectivity-aware query routing (run `full-29757-1359`)

All numbers below are generated from the measured data in this run directory. Latency is client-side end-to-end (includes network round trip and, for P1, routing overhead); per-config latency is the median of 5 timed repetitions; p50/p95/mean are taken over configs. Recall@10 is **strict ID overlap** with the exact top-k; tie-tolerant recall is a diagnostic only.

## Success criteria (held-out test split)

| criterion | detail | result |
|---|---|---|
| 1 quality | recall 0.9905 (>= 0.95), completeness 1.0000 (>= 0.99) | PASS |
| 2 p50_ms | P1 2.442 vs best qualifying baseline B2-iter 4.384 ms | PASS |
| 2 p95_ms | P1 5.171 vs best qualifying baseline B1 26.064 ms | PASS |
| 3 gain captured (p50_ms) | best=B2-iter 4.384, P1 2.442, Oracle 2.440 ms | 99.9% |
| 3 gain captured (p95_ms) | best=B1 26.064, P1 5.171, Oracle 5.172 ms | 100.0% |
| 3 gain captured (mean_ms) | best=B2-iter 10.366, P1 2.713, Oracle 2.667 ms | 99.4% |

Criterion 2 compares against the best single baseline among B1, B2-plain, B2-iter, B3 that meets criterion 1 (B3+iter is supplementary and excluded). Gain captured = (best - P1) / (best - Oracle) for one statistic at a time; the Oracle is the hindsight latency floor (faster of B1/B2-iter per query, no quality requirement), so it is an optimistic bound.

### Per selectivity level

| level | 1 quality | 2 p50_ms | 2 p95_ms | 3 gain captured (mean_ms) | 3 gain captured (p50_ms) | 3 gain captured (p95_ms) |
|---|---|---|---|---|---|---|
| 0.1% | PASS | FAIL | FAIL | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 0.5% | PASS | FAIL | PASS | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 1% | PASS | FAIL | PASS | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 2% | PASS | PASS | FAIL | N/A (headroom 5.9 us < 1% of best: ratio not meaningful) | N/A (headroom 1.9 us < 1% of best: ratio not meaningful) | N/A (no headroom: oracle not faster than the best baseline) |
| 5% | PASS | FAIL | FAIL | -4.1% | N/A (no headroom: oracle not faster than the best baseline) | -755.1% |
| 10% | PASS | PASS | FAIL | N/A (headroom 0.0 us < 1% of best: ratio not meaningful) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 25% | PASS | FAIL | FAIL | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 50% | PASS | FAIL | FAIL | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |
| 90% | PASS | FAIL | FAIL | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) | N/A (no headroom: oracle not faster than the best baseline) |

**Levels where P1 does not meet a criterion under the strict per-level rule (RQ3):** 0.1%, 0.5%, 1%, 2%, 5%, 10%, 25%, 50%, 90%.

Criterion 2 per level with effect sizes (P1 minus the best qualifying baseline *at that level*; 95% paired bootstrap CI over the level's configs). The pre-registered verdict is strict (P1 must be <= best); the CI shows whether a FAIL is distinguishable from measurement noise:

| level | stat | best_baseline | best_ms | p1_ms | diff_ms | diff_pct | ci_low | ci_high | verdict |
|---|---|---|---|---|---|---|---|---|---|
| 0.1% | p50_ms | B3 | 1.191 | 1.215 | 0.024 | 2.002 | 0.001 | 0.053 | FAIL (P1 slower; CI excludes 0) |
| 0.1% | p95_ms | B1 | 1.339 | 1.358 | 0.018 | 1.362 | -0.056 | 0.057 | FAIL (difference within bootstrap CI of 0) |
| 0.5% | p50_ms | B1 | 1.685 | 1.696 | 0.010 | 0.614 | -0.042 | 0.055 | FAIL (difference within bootstrap CI of 0) |
| 0.5% | p95_ms | B3 | 1.921 | 1.866 | -0.055 | -2.875 | -0.202 | 0.018 | PASS |
| 1% | p50_ms | B1 | 2.238 | 2.260 | 0.022 | 0.992 | -0.025 | 0.059 | FAIL (difference within bootstrap CI of 0) |
| 1% | p95_ms | B1 | 2.489 | 2.463 | -0.026 | -1.044 | -0.138 | 0.058 | PASS |
| 2% | p50_ms | B1 | 3.369 | 3.367 | -0.003 | -0.082 | -0.049 | 0.033 | PASS |
| 2% | p95_ms | B1 | 3.572 | 3.582 | 0.010 | 0.288 | -0.058 | 0.106 | FAIL (difference within bootstrap CI of 0) |
| 5% | p50_ms | B2-iter | 4.347 | 4.444 | 0.097 | 2.226 | -0.113 | 0.449 | FAIL (difference within bootstrap CI of 0) |
| 5% | p95_ms | B1 | 6.726 | 8.117 | 1.391 | 20.673 | -0.084 | 3.743 | FAIL (difference within bootstrap CI of 0) |
| 10% | p50_ms | B2-iter | 3.165 | 3.113 | -0.052 | -1.638 | -0.183 | 0.076 | PASS |
| 10% | p95_ms | B2-iter | 5.757 | 5.792 | 0.035 | 0.603 | -0.232 | 0.281 | FAIL (difference within bootstrap CI of 0) |
| 25% | p50_ms | B2-iter | 2.521 | 2.565 | 0.044 | 1.753 | -0.026 | 0.138 | FAIL (difference within bootstrap CI of 0) |
| 25% | p95_ms | B2-iter | 3.235 | 3.316 | 0.081 | 2.517 | -0.129 | 0.239 | FAIL (difference within bootstrap CI of 0) |
| 50% | p50_ms | B3 | 2.352 | 2.512 | 0.159 | 6.774 | 0.067 | 0.266 | FAIL (P1 slower; CI excludes 0) |
| 50% | p95_ms | B3 | 2.985 | 3.154 | 0.169 | 5.666 | 0.093 | 0.313 | FAIL (P1 slower; CI excludes 0) |
| 90% | p50_ms | B3 | 2.388 | 2.495 | 0.106 | 4.448 | 0.018 | 0.200 | FAIL (P1 slower; CI excludes 0) |
| 90% | p95_ms | B2-plain | 3.002 | 3.165 | 0.162 | 5.411 | 0.105 | 0.286 | FAIL (P1 slower; CI excludes 0) |

Statistically distinguishable per-level losses: 0.1% p50_ms vs B3, 50% p50_ms vs B3, 50% p95_ms vs B3, 90% p50_ms vs B3, 90% p95_ms vs B2-plain.

## Held-out summary (all levels, each level weighted 1/9)

| method | role | n_configs | p50_ms | p95_ms | mean_ms | recall | recall_tol | completeness | meets_quality | n_errors |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 | baseline | 810 | 6.468 | 26.064 | 11.057 | 1.000 | 1.000 | 1.000 | True | 0 |
| B2-plain | baseline | 810 | 2.419 | 3.039 | 2.435 | 0.509 | 0.509 | 0.395 | False | 0 |
| B2-iter | baseline | 810 | 4.384 | 36.339 | 10.366 | 0.968 | 0.968 | 0.995 | True | 0 |
| B3 | baseline | 810 | 2.273 | 2.959 | 2.195 | 0.828 | 0.828 | 0.728 | False | 0 |
| P1 | proposed | 810 | 2.442 | 5.171 | 2.713 | 0.990 | 0.991 | 1.000 | True | 0 |
| Oracle | reference (latency floor, ignores quality) | 810 | 2.440 | 5.172 | 2.667 | 0.991 | n/a | 1.000 | True | 0 |
| Oracle-V | supplementary | 810 | 2.473 | 11.093 | 3.681 | 1.000 | n/a | 1.000 | True | 0 |
| B3+iter | supplementary | 810 | 2.442 | 8.210 | 3.198 | 0.989 | 0.989 | 1.000 | True | 0 |

95% cluster-bootstrap CIs (resampling query vectors) for the proposed router and paired differences (negative = P1 faster / lower):

| method | mean_ms | p50_ms | p95_ms | recall |
|---|---|---|---|---|
| B1 | [11.036, 11.079] | [6.414, 6.506] | [25.973, 26.226] | [1.000, 1.000] |
| B2-iter | [10.104, 10.645] | [4.270, 4.801] | [35.592, 37.096] | [0.962, 0.974] |
| B2-plain | [2.361, 2.508] | [2.356, 2.530] | [2.968, 3.085] | [0.498, 0.519] |
| B3 | [2.145, 2.244] | [2.226, 2.343] | [2.860, 3.037] | [0.818, 0.837] |
| P1 | [2.636, 2.794] | [2.372, 2.530] | [4.797, 5.691] | [0.987, 0.994] |
| P1 - B1 | [-8.427, -8.258] | [-4.099, -3.935] | [-21.374, -20.359] | [-0.013, -0.006] |
| P1 - B2-iter | [-7.889, -7.429] | [-2.342, -1.825] | [-32.021, -30.297] | [0.018, 0.027] |
| P1 - B2-plain | [0.219, 0.339] | [-0.027, 0.058] | [1.769, 2.644] | [0.471, 0.492] |
| P1 - B3 | [0.464, 0.576] | [0.130, 0.210] | [1.846, 2.723] | [0.153, 0.173] |

### By level

**p50 latency (ms)**

| target_sel | B1 | B2-plain | B2-iter | B3 | P1 | Oracle |
|---|---|---|---|---|---|---|
| 0.1% | 1.199 | 2.452 | 35.916 | 1.191 | 1.215 | 1.199 |
| 0.5% | 1.685 | 2.455 | 20.179 | 1.695 | 1.696 | 1.685 |
| 1% | 2.238 | 2.423 | 12.843 | 2.299 | 2.260 | 2.238 |
| 2% | 3.369 | 2.409 | 6.865 | 2.465 | 3.367 | 3.368 |
| 5% | 6.468 | 2.412 | 4.347 | 2.470 | 4.444 | 4.347 |
| 10% | 11.345 | 2.448 | 3.165 | 2.440 | 3.113 | 3.165 |
| 25% | 23.953 | 2.399 | 2.521 | 2.406 | 2.565 | 2.521 |
| 50% | 22.728 | 2.433 | 2.537 | 2.352 | 2.512 | 2.537 |
| 90% | 26.029 | 2.392 | 2.503 | 2.388 | 2.495 | 2.503 |

**p95 latency (ms)**

| target_sel | B1 | B2-plain | B2-iter | B3 | P1 | Oracle |
|---|---|---|---|---|---|---|
| 0.1% | 1.339 | 3.057 | 42.223 | 1.340 | 1.358 | 1.339 |
| 0.5% | 1.965 | 3.012 | 29.425 | 1.921 | 1.866 | 1.965 |
| 1% | 2.489 | 3.007 | 22.458 | 2.502 | 2.463 | 2.489 |
| 2% | 3.572 | 3.103 | 11.832 | 3.063 | 3.582 | 3.572 |
| 5% | 6.726 | 3.026 | 8.451 | 3.005 | 8.117 | 6.542 |
| 10% | 11.720 | 3.046 | 5.757 | 3.094 | 5.792 | 5.757 |
| 25% | 24.513 | 2.994 | 3.235 | 3.006 | 3.316 | 3.235 |
| 50% | 23.922 | 3.046 | 3.261 | 2.985 | 3.154 | 3.261 |
| 90% | 27.748 | 3.002 | 3.090 | 3.021 | 3.165 | 3.090 |

**mean strict Recall@10**

| target_sel | B1 | B2-plain | B2-iter | B3 | P1 | Oracle |
|---|---|---|---|---|---|---|
| 0.1% | 1.000 | 0.012 | 0.846 | 1.000 | 1.000 | 1.000 |
| 0.5% | 1.000 | 0.040 | 0.979 | 1.000 | 1.000 | 1.000 |
| 1% | 1.000 | 0.079 | 0.987 | 1.000 | 1.000 | 1.000 |
| 2% | 1.000 | 0.216 | 0.986 | 0.216 | 1.000 | 1.000 |
| 5% | 0.999 | 0.520 | 0.979 | 0.520 | 0.979 | 0.983 |
| 10% | 1.000 | 0.764 | 0.980 | 0.764 | 0.980 | 0.980 |
| 25% | 1.000 | 0.978 | 0.986 | 0.978 | 0.986 | 0.986 |
| 50% | 1.000 | 0.983 | 0.983 | 0.983 | 0.983 | 0.983 |
| 90% | 1.000 | 0.987 | 0.987 | 0.987 | 0.987 | 0.987 |

**completeness**

| target_sel | B1 | B2-plain | B2-iter | B3 | P1 | Oracle |
|---|---|---|---|---|---|---|
| 0.1% | 1.000 | 0.000 | 0.956 | 1.000 | 1.000 | 1.000 |
| 0.5% | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1% | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 2% | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 |
| 5% | 1.000 | 0.100 | 1.000 | 0.100 | 1.000 | 1.000 |
| 10% | 1.000 | 0.489 | 1.000 | 0.489 | 1.000 | 1.000 |
| 25% | 1.000 | 0.967 | 1.000 | 0.967 | 1.000 | 1.000 |
| 50% | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 90% | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |

## Routing behaviour vs the hindsight Oracle

| target_sel | n | p1_to_B1 | oracle_to_B1 | agreement | mean_cost_vs_oracle_ms | median_est_rows | median_actual_rows |
|---|---|---|---|---|---|---|---|
| 0.1% | 90 | 90 | 90 | 1.000 | 0.013 | 95.873 | 100.000 |
| 0.5% | 90 | 90 | 90 | 1.000 | -0.008 | 495.761 | 500.000 |
| 1% | 90 | 90 | 90 | 1.000 | 0.007 | 1003.476 | 1000.000 |
| 2% | 90 | 90 | 88 | 0.978 | 0.005 | 2015.465 | 2000.000 |
| 5% | 90 | 4 | 13 | 0.856 | 0.362 | 4989.669 | 5000.000 |
| 10% | 90 | 0 | 0 | 1.000 | -0.010 | 9962.420 | 10000.000 |
| 25% | 90 | 0 | 0 | 1.000 | 0.030 | 25001.524 | 25000.000 |
| 50% | 90 | 0 | 0 | 1.000 | -0.005 | 49999.839 | 50000.000 |
| 90% | 90 | 0 | 0 | 1.000 | 0.019 | 89944.661 | 90000.000 |

P1 routing overhead measured live inside the benchmark loop (estimate + decision, in-process): median 9.8 µs, p95 10.4 µs. Calibration used a tight-loop measurement of 1.5 µs; the live value is higher because the router code runs cold between database round trips. P1 minus its chosen arm's latency in the same session: median 15.7 µs, i.e. the live cost of routing is about 16 µs per query - small against millisecond latencies, but visible at the most selective levels where both P1 and B1 run the same exact plan in < 1.2 ms.

## Selectivity estimation (all configs)

| target_sel | actual_median | est_ours_median | est_pg_median | mean_abs_rel_err_ours | p95_abs_rel_err_ours | mean_abs_rel_err_pg | mean_abs_err_ours_rows |
|---|---|---|---|---|---|---|---|
| 0.1% | 100.000 | 97.054 | 98.000 | 0.112 | 0.238 | 0.114 | 11.189 |
| 0.5% | 500.000 | 495.081 | 496.000 | 0.064 | 0.135 | 0.067 | 32.066 |
| 1% | 1000.000 | 1000.887 | 1002.000 | 0.038 | 0.097 | 0.039 | 37.589 |
| 2% | 2000.000 | 2002.271 | 2003.500 | 0.028 | 0.065 | 0.028 | 55.079 |
| 5% | 5000.000 | 4990.811 | 4992.000 | 0.019 | 0.055 | 0.020 | 97.363 |
| 10% | 10000.000 | 9999.351 | 10000.000 | 0.014 | 0.038 | 0.014 | 142.164 |
| 25% | 25000.000 | 24964.079 | 24965.000 | 0.009 | 0.022 | 0.009 | 227.366 |
| 50% | 50000.000 | 50044.632 | 50046.000 | 0.006 | 0.013 | 0.006 | 302.344 |
| 90% | 90000.000 | 89947.670 | 89949.000 | 0.001 | 0.005 | 0.001 | 102.194 |

Our estimator vs PostgreSQL's own planner estimate: median |relative difference| 0.0002, p95 0.0120.

## Calibration (calibration split only)

- Frozen threshold **T\* = 4,724.5 estimated rows** (p95-optimal feasible T would be 3,088.0); frozen at 2026-12-08T21:11:41+0800.
- HNSW: ef_search = 100, iterative_scan = relaxed_order, max_scan_tuples = 20000, m = 16, ef_construction = 64.
- Guard: B2-iter mean strict recall at the broadest level = 0.9952 (threshold 0.95) -> not triggered.
- Simulated P1 on calibration at T\*: mean 2.678 ms, p50 2.438, p95 4.808, recall 0.9940, completeness 1.0000, 45.1% routed to B1. 1888 candidate thresholds evaluated.
- Flatness of the objective: every feasible T in [2,092, 4,909] is within 1% of the best calibration mean latency, so T* is one point of a near-optimal interval (reported, not re-tuned).

Calibration-split summary of every variant (the four sensitivity variants are report-only):

| method | n_configs | p50_ms | p95_ms | mean_ms | recall | completeness |
|---|---|---|---|---|---|---|
| B1 | 1890 | 6.633 | 27.401 | 11.443 | 1.000 | 1.000 |
| B2-iter | 1890 | 4.204 | 37.210 | 10.222 | 0.977 | 0.996 |
| B2-iter-ef200 | 1890 | 4.816 | 36.923 | 10.743 | 0.980 | 0.996 |
| B2-iter-ef40 | 1890 | 4.090 | 36.958 | 9.955 | 0.971 | 0.996 |
| B2-iter-mst100k | 1890 | 4.057 | 40.417 | 10.611 | 0.979 | 0.998 |
| B2-plain | 1890 | 2.385 | 3.083 | 2.423 | 0.519 | 0.406 |
| B2-strict | 1890 | 4.214 | 36.519 | 10.258 | 0.967 | 0.996 |
| B3 | 1890 | 2.277 | 2.994 | 2.207 | 0.833 | 0.739 |

## Verification

- Ground-truth gate: reproducing Qdrant's exact `closest_ids` for the 300 selected queries under their original conditions - mean overlap 0.9987, exact match 99.0% (3 queries differ), tie-aware overlap 1.0000, max |score diff| 2.30e-07. Every differing id lies at exactly the same distance as one of ours (duplicate images); Qdrant breaks such exact ties differently from our (distance, id) rule.
- `ids`: PASS {'rows': 100000, 'distinct': 100000, 'min': 0, 'max': 99999}
- `filter_values_exact`: PASS {}
- `vectors_exact_sample`: PASS {'n': 1000}
- `cosine_consistency`: PASS {'max_abs_diff': 2.6431426469741837e-07, 'tolerance': 1e-06}
- `predicate_equivalence`: PASS {'rows_where_x_plus_0_differs': 0, 'nonfinite_rows': 0}
- `eligible_counts`: PASS {'n_filters': 2700, 'mismatches': 0}
- `stats_snapshot_current`: PASS {}
- `estimator_matches_planner`: PASS {'median_abs_rel_diff': 0.00024775137256558477, 'p95_abs_rel_diff': 0.01195535872523824}
- `b1_equals_ground_truth`: PASS {'n_configs': 2700, 'strict_mismatches': 2, 'unexplained_mismatches': 0}

Plan audit (plain EXPLAIN on every config x method; EXPLAIN ANALYZE BUFFERS on a stratified sample):

| phase | plans_checked | violations | explain_analyze_samples | max_shared_read_blocks |
|---|---|---|---|---|
| calibration | 15120 | 0 | 180 | 0 |
| test | 4860 | 0 | 270 | 0 |

Plan choice by level (B1 = exact paths; B3 = PostgreSQL default planner decision under the shared HNSW configuration):

| phase | method | target_sel | btree_bitmap | btree_index | hnsw | seq |
|---|---|---|---|---|---|---|
| calibration | B1 | 0.1% | 210 | 0 | 0 | 0 |
| calibration | B1 | 0.5% | 210 | 0 | 0 | 0 |
| calibration | B1 | 1% | 210 | 0 | 0 | 0 |
| calibration | B1 | 2% | 210 | 0 | 0 | 0 |
| calibration | B1 | 5% | 210 | 0 | 0 | 0 |
| calibration | B1 | 10% | 210 | 0 | 0 | 0 |
| calibration | B1 | 25% | 210 | 0 | 0 | 0 |
| calibration | B1 | 50% | 0 | 0 | 0 | 210 |
| calibration | B1 | 90% | 0 | 0 | 0 | 210 |
| calibration | B3 | 0.1% | 206 | 4 | 0 | 0 |
| calibration | B3 | 0.5% | 205 | 5 | 0 | 0 |
| calibration | B3 | 1% | 210 | 0 | 0 | 0 |
| calibration | B3 | 2% | 0 | 0 | 210 | 0 |
| calibration | B3 | 5% | 0 | 0 | 210 | 0 |
| calibration | B3 | 10% | 0 | 0 | 210 | 0 |
| calibration | B3 | 25% | 0 | 0 | 210 | 0 |
| calibration | B3 | 50% | 0 | 0 | 210 | 0 |
| calibration | B3 | 90% | 0 | 0 | 210 | 0 |
| test | B1 | 0.1% | 90 | 0 | 0 | 0 |
| test | B1 | 0.5% | 90 | 0 | 0 | 0 |
| test | B1 | 1% | 90 | 0 | 0 | 0 |
| test | B1 | 2% | 90 | 0 | 0 | 0 |
| test | B1 | 5% | 90 | 0 | 0 | 0 |
| test | B1 | 10% | 90 | 0 | 0 | 0 |
| test | B1 | 25% | 90 | 0 | 0 | 0 |
| test | B1 | 50% | 0 | 0 | 0 | 90 |
| test | B1 | 90% | 0 | 0 | 0 | 90 |
| test | B3 | 0.1% | 87 | 3 | 0 | 0 |
| test | B3 | 0.5% | 88 | 2 | 0 | 0 |
| test | B3 | 1% | 90 | 0 | 0 | 0 |
| test | B3 | 2% | 0 | 0 | 90 | 0 |
| test | B3 | 5% | 0 | 0 | 90 | 0 |
| test | B3 | 10% | 0 | 0 | 90 | 0 |
| test | B3 | 25% | 0 | 0 | 90 | 0 |
| test | B3 | 50% | 0 | 0 | 90 | 0 |
| test | B3 | 90% | 0 | 0 | 90 | 0 |
| test | B3+iter | 0.1% | 87 | 3 | 0 | 0 |
| test | B3+iter | 0.5% | 88 | 2 | 0 | 0 |
| test | B3+iter | 1% | 90 | 0 | 0 | 0 |
| test | B3+iter | 2% | 0 | 0 | 90 | 0 |
| test | B3+iter | 5% | 0 | 0 | 90 | 0 |
| test | B3+iter | 10% | 0 | 0 | 90 | 0 |
| test | B3+iter | 25% | 0 | 0 | 90 | 0 |
| test | B3+iter | 50% | 0 | 0 | 90 | 0 |
| test | B3+iter | 90% | 0 | 0 | 90 | 0 |

## Environment and runtime

- PostgreSQL 17.12 (Debian 17.12-1.pgdg12+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 12.2.0-14+deb12u1) 12.2.0, 64-bit; pgvector 0.8.7.
- Host: Intel64 Family 6 Model 158 Stepping 10, GenuineIntel, 12 cores; Docker 29.3.1 (cpus=12 mem=16748650496); Python 3.12.16.
- Table: 100,000 rows; heap 260 MB (TOAST 0 B), B-tree 2.2 MB, HNSW 260 MB; HNSW build 18.4 s; load 4.5 s.
- Key settings: shared_buffers=2GB, work_mem=4MB, jit=off, max_parallel_workers_per_gather=2, random_page_cost=4, default_statistics_target=100.
- calibration: 1890 configs x 8 methods, 75,600 timed executions, 0 errors, wall clock 13.5 min; `SELECT 1` RTT p50 0.452 ms.
- test: 810 configs x 6 methods, 24,300 timed executions, 0 errors, wall clock 2.7 min; `SELECT 1` RTT p50 0.441 ms.

Per-pass median latency (held-out; drift check):

| method | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| B1 | 6.383 | 6.511 | 6.427 | 6.478 | 6.503 |
| B2-iter | 4.615 | 4.563 | 4.693 | 4.517 | 4.502 |
| B2-plain | 2.478 | 2.448 | 2.465 | 2.441 | 2.433 |
| B3 | 2.275 | 2.270 | 2.288 | 2.283 | 2.273 |
| B3+iter | 2.504 | 2.532 | 2.516 | 2.498 | 2.503 |
| P1 | 2.485 | 2.495 | 2.487 | 2.559 | 2.503 |

## Figures

![latency_p50_vs_selectivity](figures/latency_p50_vs_selectivity.png)
![latency_p95_vs_selectivity](figures/latency_p95_vs_selectivity.png)
![recall_vs_selectivity](figures/recall_vs_selectivity.png)
![completeness_vs_selectivity](figures/completeness_vs_selectivity.png)
![estimated_vs_actual_rows](figures/estimated_vs_actual_rows.png)
![p1_vs_baselines_overall](figures/p1_vs_baselines_overall.png)
![latency_cdf](figures/latency_cdf.png)
![p1_vs_oracle_by_level](figures/p1_vs_oracle_by_level.png)
![calibration_curve](figures/calibration_curve.png)
![hnsw_sensitivity](figures/hnsw_sensitivity.png)
