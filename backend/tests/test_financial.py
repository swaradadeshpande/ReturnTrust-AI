"""
Unit tests for financial metric calculations. Uses hand-computable inputs
so the expected values can be verified by arithmetic, not just re-running
the same code.
"""

import numpy as np

from ml_pipeline.metrics_utils import financial_metrics, standard_metrics


def test_financial_metrics_hand_computed():
    y_true = np.array([1, 1, 0, 0, 1])
    y_pred = np.array([1, 0, 1, 0, 1])
    order_values = np.array([100, 200, 300, 400, 500])
    avg_return_item_value = 250

    result = financial_metrics(y_true, y_pred, order_values, avg_return_item_value)

    # TP: indices 0 and 4 (true=1, pred=1) -> 2
    # FP: index 2 (true=0, pred=1) -> 1
    # FN: index 1 (true=1, pred=0) -> 1
    # TN: index 3 (true=0, pred=0) -> 1
    assert result["TP"] == 2
    assert result["FP"] == 1
    assert result["FN"] == 1
    assert result["TN"] == 1

    fraud_loss_saved = 2 * avg_return_item_value  # 500
    from ml_pipeline.metrics_utils import CUSTOMER_LTV_LOSS, MANUAL_REVIEW_COST
    fp_friction_cost = 1 * (CUSTOMER_LTV_LOSS + MANUAL_REVIEW_COST)
    fn_loss = 1 * avg_return_item_value
    expected_net = fraud_loss_saved - fp_friction_cost - fn_loss

    assert result["fraud_loss_saved"] == fraud_loss_saved
    assert result["net_margin_saved"] == expected_net


def test_standard_metrics_perfect_prediction():
    y_true = np.array([1, 0, 1, 0])
    y_pred = np.array([1, 0, 1, 0])
    result = standard_metrics(y_true, y_pred)
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1"] == 1.0


def test_standard_metrics_all_wrong():
    y_true = np.array([1, 1, 0, 0])
    y_pred = np.array([0, 0, 1, 1])
    result = standard_metrics(y_true, y_pred)
    assert result["precision"] == 0.0
    assert result["recall"] == 0.0
