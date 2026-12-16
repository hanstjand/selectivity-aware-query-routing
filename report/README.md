# Four-page IEEE report

[main.pdf](main.pdf) is the current **four-page, two-column** paper, *Selectivity-Aware Query Routing for
Filtered Vector Search*. It reports run `full-29757-1359`, measured on 2026-12-08 on the Windows/Docker host.

The earlier Windows experiment remains in [results/full](../results/full/) for saved-result regression tests.
Historical Apple M4 measurements and the earlier eight-page paper can be recovered from Git history.
These experiments are not pooled.

The paper's December measurements were collected with the runner at commit `d56f7f3`, before the module
reorganization. That runner included calibration sensitivity variants, a supplementary planner variant and
bootstrap analysis. The current runner restores these with `configs/full.yaml`: four calibration-only HNSW
variants, the recall guard, B3+iter on the test split, and bootstrap intervals, then computes an Oracle reference.
The paper assets rebuild from the archived CSV inputs; a new run needs its protocol and narrative reviewed.

## What is included

- `main.tex`: title, abstract, keywords and section includes.
- `sections/`: introduction, related work, method, setup, results, discussion and conclusion.
- `figures/`: two regenerated vector figures for the current run.
- `generated/`: metrics, result tables and input hashes generated from the same run.
- `scripts/make_figures.py`: regenerates those assets without running database queries.
- `references.bib`: bibliography; only cited entries appear in the PDF.

The shortened paper retains the protocol, headline confidence intervals, the per-level negative results, and
the limitation that this is a rerun of the same seeded workload rather than a new independent query sample.

## Rebuild assets

From the repository root:

```cmd
uv run python report/scripts/make_figures.py --run-id full-29757-1359
```

This reads these saved inputs:

- `results/full-29757-1359/tables/summary_test_overall.csv`
- `results/full-29757-1359/tables/summary_test_by_level.csv`
- `results/full-29757-1359/tables/criterion2_by_level.csv`
- `results/full-29757-1359/tables/bootstrap_ci_test.csv`
- `results/full-29757-1359/tables/success_criteria.csv`
- `results/full-29757-1359/calibration/frozen_router.json`

The generated `provenance.json` records the selected run and the SHA-256 of each input. `metrics.tex` is used by
the abstract, results and conclusion; both tables are generated from CSV. Do not edit those numbers individually.
Environment and protocol details are checked against the saved `env/`, phase metadata and verification files.
Changing to a future run also requires reviewing narrative claims, environment details and page count.

## Rebuild the PDF

Use a TeX distribution containing `IEEEtran`, `cite`, AMS math, `booktabs`, `graphicx` and `hyperref`.

```cmd
cd report
```

```cmd
latexmk -pdf main.tex
```

Tectonic is an alternative compiler:

```cmd
tectonic --keep-logs main.tex
```

This revision was built with Tectonic 0.17.0. Its local executable/cache are build tools and are not part of the
commit. See the [Tectonic installation documentation](https://tectonic-typesetting.github.io/book/latest/installation/).

For Overleaf, upload the complete `report/` directory, including `generated/` and `figures/`, and compile
`main.tex`. The saved assets allow compilation without Python or the raw benchmark data.

`fvs report` generates `results/<run_id>/report.md`; it does not rebuild this PDF.

## Measurements retained for review

[The run report](../results/full-29757-1359/report.md) contains the complete analysis beyond the four-page limit.
The committed evidence includes its linked PNG figures, CSV tables, per-configuration measurements, threshold
curve, frozen router, setup/statistics records, phase metadata, sampled-plan summaries and verification outputs.
`prepared_manifest.json` preserves the preparation manifest from the ignored processed-data directory.

Large raw timed executions, complete plan dumps, downloaded vectors, logs and local build tools remain local.
A new benchmark uses a fresh run ID; the paper can be regenerated from the committed summaries without rerunning it.

## Main result

P1 obtains mean strict Recall@10 0.9905, 100% completeness, p50 2.442 ms and p95 5.171 ms. The best qualifying
primary baseline has p50 4.384 ms and p95 26.064 ms, giving 44.3% and 80.2% reductions respectively. Both paired
headline intervals exclude zero. No selectivity level passes both strict latency comparisons; the paper retains
the five distinguishable per-level losses and the uncertain 5% tail penalty.

The Oracle is a reference computed from baseline medians. The live router was measured separately, so tiny
differences crossing that reference through timing noise are not interpreted as surpassing a physical bound.

The subsequent thorough audit reproduced all 2,700 exact answers, checked all 99,900 timed execution records,
reconstructed calibration and the headline results, and passed 86 tests including database tests. Overall
bootstrap intervals use 2,000 resamples; per-level intervals use 1,000. The paper now states both counts;
the measured values and intervals are unchanged. That test count describes the pre-reorganization audit.
See the audit and provenance notes in [METHODOLOGY.md](../docs/METHODOLOGY.md) for the safeguards carried
into the current layout.
