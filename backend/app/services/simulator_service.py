"""
simulator_service.py
---------------------
Feature H: Financial Impact / Policy Simulator. Recomputes standard +
financial metrics on the SAME saved held-out test set (test_predictions.csv)
at merchant-chosen threshold/cost assumptions. Never re-fits or re-tunes
the model -- this is a "what would our numbers look like" exploration,
clearly labeled as simulated, not measured.

Feature I (What-If Customer Simulator) reuses scoring_service directly with
persist=False, so it isn't duplicated here.
"""

import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score

from app.config import TEST_PREDICTIONS_PATH


def simulate_policy(threshold, customer_ltv_loss, manual_review_cost, avg_return_item_value=None):
    df = pd.read_csv(TEST_PREDICTIONS_PATH)
    y_true = df["y_true"].values
    y_prob = df["y_prob"].values
    order_values = df["order_value"].values

    if avg_return_item_value is None:
        # same convention as training: mean order value of the true abuse cases in this set
        abuse_mask = y_true == 1
        avg_return_item_value = float(order_values[abuse_mask].mean()) if abuse_mask.sum() else float(order_values.mean())

    y_pred = (y_prob >= threshold).astype(int)

    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())

    fraud_loss_prevented = tp * avg_return_item_value
    # Same convention as the official training report (ml_pipeline/metrics_utils.py):
    # the review cost is charged on false alarms only (as part of their friction cost), so that
    # simulating the official threshold with the official assumptions reproduces the official numbers.
    review_cost = fp * manual_review_cost
    false_positive_cost = fp * customer_ltv_loss
    false_negative_loss = fn * avg_return_item_value
    net_impact = fraud_loss_prevented - review_cost - false_positive_cost - false_negative_loss

    return {
        "mode": "SIMULATED -- on the same fixed held-out test set, not a new model fit",
        "convention": "Manual-review cost is charged on false alarms only, matching the official training report.",
        "inputs": {
            "threshold": threshold,
            "customer_ltv_loss": customer_ltv_loss,
            "manual_review_cost": manual_review_cost,
            "avg_return_item_value": round(avg_return_item_value, 2),
        },
        "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        "standard_metrics": {
            "precision": round(precision_score(y_true, y_pred, zero_division=0), 3),
            "recall": round(recall_score(y_true, y_pred, zero_division=0), 3),
            "f1": round(f1_score(y_true, y_pred, zero_division=0), 3),
            "roc_auc": round(roc_auc_score(y_true, y_prob), 3),
        },
        "financial_impact": {
            "fraud_loss_prevented": round(fraud_loss_prevented, 0),
            "manual_review_cost": round(review_cost, 0),
            "false_positive_cost": round(false_positive_cost, 0),
            "false_negative_loss": round(false_negative_loss, 0),
            "net_impact": round(net_impact, 0),
        },
    }
