"""The paper run's extras: HNSW sensitivity variants, recall guard, B3+iter and bootstrap intervals."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fvsroute.benchmark import calibrate, cluster_bootstrap, recall_guard
from fvsroute.config import load_config
from fvsroute.search import PRED_NOSARG, PRED_PLAIN, method_settings, query_sql

from .conftest import SMOKE

FULL = SMOKE.parent / "full.yaml"


def test_full_config_restores_the_paper_extras():
    cfg = load_config(FULL)
    assert [v.name for v in cfg.sensitivity] == ["B2-iter-ef40", "B2-iter-ef200", "B2-strict", "B2-iter-mst100k"]
    assert cfg.guard.ef_search == 200 and cfg.guard.min_recall == 0.95
    assert cfg.evaluation.supplementary_b3_iter is True
    assert cfg.evaluation.bootstrap_resamples == 2000
    assert cfg.evaluation.bootstrap_resamples_per_level == 1000


def test_smoke_config_keeps_extras_off():
    cfg = load_config(SMOKE)
    assert cfg.sensitivity == () and cfg.guard is None
    assert cfg.evaluation.supplementary_b3_iter is False


def test_extra_method_settings():
    cfg = load_config(FULL)
    settings = method_settings(cfg, include_supplementary=True, include_sensitivity=True)
    assert list(settings)[:4] == ["B1", "B2-plain", "B2-iter", "B3"]
    assert settings["B3+iter"]["hnsw.iterative_scan"] == "relaxed_order"
    assert not any(name.startswith("enable_") for name in settings["B3+iter"])
    assert PRED_PLAIN in query_sql("B3+iter", "items", 10)
    assert settings["B2-iter-ef40"]["hnsw.ef_search"] == "40"
    assert settings["B2-iter-ef200"]["hnsw.ef_search"] == "200"
    assert settings["B2-strict"]["hnsw.iterative_scan"] == "strict_order"
    assert settings["B2-iter-mst100k"]["hnsw.max_scan_tuples"] == "100000"
    for variant in cfg.sensitivity:
        assert settings[variant.name]["enable_seqscan"] == "off"
        assert PRED_NOSARG in query_sql(variant.name, "items", 10)
    raised = method_settings(cfg, ef_search=200)
    assert {values["hnsw.ef_search"] for values in raised.values()} == {"200"}


def _calibration(recall_at_broadest):
    rows = []
    for level in range(3):
        for query in range(4):
            cid = f"q{query}_l{level}"
            est = 10.0 ** (level + 1)
            for method, latency, recall in (
                ("B1", est / 10, 1.0),
                ("B2-iter", 5.0 - level, recall_at_broadest if level == 2 else 1.0),
                ("B2-iter-ef200", 6.0 - level, 1.0),
            ):
                rows.append(
                    {"config_id": cid, "method": method, "latency_ms_median": latency, "recall": recall,
                     "complete": 1.0, "split": "calibration", "level_idx": level, "query_id": query,
                     "est": est}
                )
    pc = pd.DataFrame(rows)
    return pc.drop(columns="est"), pc.drop_duplicates("config_id").set_index("config_id")["est"]


@pytest.mark.parametrize("recall, triggered", [(0.99, False), (0.90, True)])
def test_recall_guard(recall, triggered):
    cfg = load_config(FULL)
    pc, est = _calibration(recall)
    record, source, ef = recall_guard(cfg, pc)
    assert record["triggered"] is triggered
    assert source == ("B2-iter-ef200" if triggered else "B2-iter")
    assert ef == (200 if triggered else 100)
    frozen, _ = calibrate(cfg, pc, est, {"median_ns": 5000}, "sha")
    assert frozen["guard"]["triggered"] is triggered
    assert frozen["hnsw"]["ef_search"] == ef
    assert np.isfinite(frozen["p95_optimal_feasible_T"]) or frozen["p95_optimal_feasible_T"] == np.inf


def test_no_guard_without_config():
    cfg = replace(load_config(FULL), guard=None)
    pc, _ = _calibration(0.5)
    assert recall_guard(cfg, pc) == (None, "B2-iter", 100)


def test_cluster_bootstrap_pairs_by_query():
    rows = []
    for query in range(20):
        for level in range(3):
            cid = f"q{query}_l{level}"
            rows.append({"config_id": cid, "method": "P1", "latency_ms_median": 1.0 + level, "recall": 1.0,
                         "complete": 1.0, "query_id": query})
            rows.append({"config_id": cid, "method": "B1", "latency_ms_median": 3.0 + level, "recall": 1.0,
                         "complete": 1.0, "query_id": query})
    ci = cluster_bootstrap(pd.DataFrame(rows), ["B1", "P1"], "P1", 200, seed=1)
    diff = ci[(ci["method"] == "P1 - B1") & (ci["stat"] == "mean_ms")].iloc[0]
    assert diff["ci_low"] == pytest.approx(-2.0) and diff["ci_high"] == pytest.approx(-2.0)
    assert set(ci["kind"]) == {"value", "difference"}
