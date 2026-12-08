"""Regressions for invalid results that could otherwise look like numerical ties."""

import numpy as np
import pandas as pd
import pytest

from fvsroute import benchmark, prepare


@pytest.mark.parametrize("ids", [[0], [0, 0], [-1, 1], [0, 4], [0, 3]])
def test_exact_verification_rejects_invalid_results_even_at_equal_distances(ids):
    valid, near_tie = prepare.check_exact_result(
        ids, [0, 1], 2, np.array([0.1, 0.2, 0.3, 0.8]), 0.0, 0.4,
        np.tile([1.0, 0.0], (4, 1)), np.array([1.0, 0.0]), 0.0,
    )
    assert not valid and not near_tie


def test_exact_verification_accepts_eligible_equal_distance_alternative():
    assert prepare.check_exact_result(
        [0, 2], [0, 1], 2, np.array([0.1, 0.2, 0.3]), 0.0, 0.4,
        np.tile([1.0, 0.0], (3, 1)), np.array([1.0, 0.0]), 0.0,
    ) == (True, True)


@pytest.mark.parametrize("item_id", [-1, 2])
def test_metric_evaluation_rejects_ids_outside_dataset(item_id):
    with pytest.raises(ValueError, match="outside the dataset"):
        benchmark.evaluate_executions(
            pd.DataFrame([dict(config_id="q", ids=[item_id], error=None)]),
            pd.DataFrame([dict(config_id="q", query_id=0, n_eligible=2, lo=0.0, hi=1.0)]),
            pd.DataFrame([dict(config_id="q", gt_ids=[0, 1], gt_kth_dist=1.0)]),
            np.array([0.1, 0.2]), np.eye(2), {0: np.array([1.0, 0.0])}, 2,
        )


def test_aggregation_rejects_out_of_filter_results():
    with pytest.raises(ValueError, match="outside its metadata filter"):
        benchmark.per_config(pd.DataFrame({"filter_ok": [False]}), pd.DataFrame())
