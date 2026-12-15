"""Build the four-page paper's figures, tables and numbers from one saved run.

Run from the repository root:
    uv run python report/scripts/make_figures.py --run-id full-29757-1359
This reads saved results; it never runs queries or changes measurements.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, LogLocator, NullLocator

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "report"
METHODS = ["B1", "B2-plain", "B2-iter", "B3", "P1", "Oracle", "B3+iter"]
COLORS = {
    "B1": "#2a78d6",
    "B2-plain": "#eb6834",
    "B2-iter": "#1b9270",
    "B3": "#b57c00",
    "P1": "#bd4678",
    "Oracle": "#52514e",
}
MARKERS = {"B1": "o", "B2-plain": "s", "B2-iter": "D", "B3": "^", "P1": "P", "Oracle": "_"}
# Internal method codes stay in the data; the paper shows these names instead.
LABELS = {
    "B1": "Exact",
    "B2-plain": "Plain HNSW",
    "B2-iter": "Iterative HNSW",
    "B3": "Planner",
    "P1": "Router (ours)",
    "Oracle": "Oracle",
    "B3+iter": "Planner + iterative",
}


def plot_methods(ax, by_level, statistic, methods):
    for method in methods:
        values = by_level[by_level["method"] == method].sort_values("target_sel")
        ax.plot(
            values["target_sel"] * 100,
            values[statistic],
            label=LABELS[method],
            color=COLORS[method],
            marker=MARKERS[method],
            markersize=3,
            linewidth=1,
        )
    levels = sorted(by_level["target_sel"].unique() * 100)
    ax.set_xscale("log")
    ax.set_xticks(levels, [f"{level:g}" for level in levels])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.grid(True, color="#dededb", linewidth=0.4)
    ax.spines[["top", "right"]].set_visible(False)


def write_tables(summary, comparisons, output):
    rows = [
        r"\begin{tabular}{@{}lrrrrrc@{}}",
        r"\toprule",
        r"Method & p50 & p95 & Mean & R@10 & Compl. & Q\\",
        r"\midrule",
    ]
    for method in METHODS:
        values = summary.loc[method]
        label = rf"\textbf{{{LABELS[method]}}}" if method == "P1" else LABELS[method]
        quality = "--" if method == "Oracle" else ("yes" if values["meets_quality"] else "no")
        rows.append(
            f"{label} & {values.p50_ms:.3f} & {values.p95_ms:.3f} & {values.mean_ms:.3f} & "
            f"{values.recall:.4f} & {values.completeness * 100:.1f}\\% & {quality}" + r"\\"
        )
    rows.extend([r"\bottomrule", r"\end{tabular}"])
    (output / "overall_table.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")

    # Keep distinguishable losses and the crossover's uncertain tail loss.
    chosen = comparisons[
        (comparisons["ci_low"] > 0) | ((comparisons["level"] == "5%") & (comparisons["stat"] == "p95_ms"))
    ]
    rows = [
        r"\begin{tabular}{@{}rllrr@{}}",
        r"\toprule",
        r"Level & Stat. & Best & $\Delta$ & 95\% CI\\",
        r"\midrule",
    ]
    for row in chosen.itertuples(index=False):
        level = row.level.replace("%", r"\%")
        rows.append(
            f"{level} & {row.stat[:3]} & {LABELS[row.best_baseline]} & {row.diff_ms:+.3f} & "
            f"$[{row.ci_low:+.3f},{row.ci_high:+.3f}]$" + r"\\"
        )
    rows.extend([r"\bottomrule", r"\end{tabular}"])
    (output / "negative_table.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="full-29757-1359")
    args = parser.parse_args()
    results = ROOT / "results" / args.run_id
    figures, generated = PAPER / "figures", PAPER / "generated"
    figures.mkdir(parents=True, exist_ok=True)
    generated.mkdir(parents=True, exist_ok=True)

    inputs = [
        "tables/summary_test_overall.csv",
        "tables/summary_test_by_level.csv",
        "tables/criterion2_by_level.csv",
        "tables/bootstrap_ci_test.csv",
        "tables/success_criteria.csv",
        "calibration/frozen_router.json",
    ]
    summary = pd.read_csv(results / inputs[0]).set_index("method")
    by_level = pd.read_csv(results / inputs[1])
    comparisons = pd.read_csv(results / inputs[2])
    intervals = pd.read_csv(results / inputs[3])
    criteria = pd.read_csv(results / inputs[4])
    frozen = json.loads((results / inputs[5]).read_text())
    router = summary.loc["P1"]
    numbers = {
        "ResultsRun": args.run_id,
        "RouterMedian": f"{router.p50_ms:.3f}",
        "RouterTail": f"{router.p95_ms:.3f}",
        "RouterMean": f"{router.mean_ms:.3f}",
        "RouterRecall": f"{router.recall:.4f}",
        "RouterComplete": f"{router.completeness * 100:.0f}",
        "Threshold": f"{frozen['threshold_T']:,.0f}".replace(",", "{,}"),
        "MedianReduction": f"{100 * (1 - router.p50_ms / summary.loc['B2-iter', 'p50_ms']):.1f}",
        "TailReduction": f"{100 * (1 - router.p95_ms / summary.loc['B1', 'p95_ms']):.1f}",
    }
    for name, method, statistic in [
        ("MedianDiff", "P1 - B2-iter", "p50_ms"),
        ("TailDiff", "P1 - B1", "p95_ms"),
    ]:
        interval = intervals[(intervals["method"] == method) & (intervals["stat"] == statistic)].iloc[0]
        numbers[name + "Low"] = f"{interval.ci_low:.3f}"
        numbers[name + "High"] = f"{interval.ci_high:.3f}"
    for name, statistic in [("GainMedian", "p50_ms"), ("GainTail", "p95_ms"), ("GainMean", "mean_ms")]:
        result = criteria[
            (criteria["scope"] == "overall") & (criteria["criterion"] == f"3 gain captured ({statistic})")
        ].iloc[0]
        numbers[name] = result["result"].removesuffix("%")
    (generated / "metrics.tex").write_text(
        f"% Generated from results/{args.run_id}; do not edit individual numbers.\n"
        + "\n".join(rf"\newcommand{{\{name}}}{{{value}}}" for name, value in numbers.items())
        + "\n",
        encoding="utf-8",
    )
    provenance = {
        "run_id": args.run_id,
        "inputs_sha256": {name: hashlib.sha256((results / name).read_bytes()).hexdigest() for name in inputs},
    }
    (generated / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    write_tables(summary, comparisons, generated)

    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "font.size": 7,
            "axes.labelsize": 7,
            "axes.titlesize": 7,
            "legend.fontsize": 7,
            "xtick.labelsize": 6.5,
            "ytick.labelsize": 6.5,
            "pdf.fonttype": 42,
            "savefig.facecolor": "white",
        }
    )
    methods = [method for method in METHODS if method != "B3+iter"]
    fig, axes = plt.subplots(1, 2, figsize=(7.16, 1.85))
    for ax, statistic, title in zip(axes, ["p50_ms", "p95_ms"], ["(a) p50 latency", "(b) p95 latency"]):
        plot_methods(ax, by_level, statistic, methods)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_xlabel("filter selectivity (%)")
        ax.set_ylabel("latency (ms)")
        ax.set_title(title, loc="left")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=6, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=(0, 0, 1, 0.87), pad=0.4, w_pad=1)
    fig.savefig(figures / "latency_vs_selectivity.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(3.5, 2.12), sharex=True)
    for ax, statistic, target, label in zip(
        axes, ["recall", "completeness"], [0.95, 0.99], ["strict Recall@10", "completeness"]
    ):
        plot_methods(ax, by_level, statistic, methods[:-1])
        ax.axhline(target, color="#666666", linestyle="--", linewidth=0.6)
        ax.set_ylim(-0.03, 1.04)
        ax.set_ylabel(label)
    axes[-1].set_xlabel("filter selectivity (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=(0, 0, 1, 0.82), pad=0.4, h_pad=0.6)
    fig.savefig(figures / "quality_vs_selectivity.pdf", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print(f"Generated paper assets from {results.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
