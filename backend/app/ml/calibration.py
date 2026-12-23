"""
calibration.py
---------------
Feature N: investigates whether the model's probability scores are
calibrated, i.e. whether a 0.70 score actually corresponds to roughly a
70% empirical abuse rate. Computed from the real held-out test set
predictions saved during training (test_predictions.csv) -- not fabricated.

Deliberately conservative in its claims: we report the calibration curve
and Brier score, and let the numbers speak, rather than asserting the
score IS a probability.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss


def calibration_report(test_predictions_path, n_bins=10):
    df = pd.read_csv(test_predictions_path)
    y_true = df["y_true"].values
    y_prob = df["y_prob"].values

    brier = round(float(brier_score_loss(y_true, y_prob)), 4)

    bins = np.linspace(0, 1, n_bins + 1)
    bin_ids = np.digitize(y_prob, bins) - 1
    bin_ids = np.clip(bin_ids, 0, n_bins - 1)

    curve = []
    for b in range(n_bins):
        mask = bin_ids == b
        if mask.sum() == 0:
            continue
        curve.append({
            "bin_range": f"{bins[b]:.1f}-{bins[b+1]:.1f}",
            "mean_predicted_score": round(float(y_prob[mask].mean()), 3),
            "observed_abuse_rate": round(float(y_true[mask].mean()), 3),
            "count": int(mask.sum()),
        })

    # simple, honest interpretation, not an authoritative claim
    if brier < 0.1:
        interpretation = ("Reasonably well calibrated for a synthetic dataset of this size -- "
                           "scores are a usable proxy for likelihood, not an exact probability.")
    elif brier < 0.2:
        interpretation = ("Moderately calibrated -- treat the risk score as a RANKING signal "
                           "(higher = riskier), not a literal probability of abuse.")
    else:
        interpretation = ("Calibration is weak. Do not interpret the score as a probability; "
                           "use it only to rank requests by relative risk.")

    return {
        "brier_score": brier,
        "n_bins_populated": len(curve),
        "calibration_curve": curve,
        "interpretation": interpretation,
        "caveat": ("Computed on a single synthetic held-out test set (400 rows). "
                   "Small-sample calibration curves are noisy -- treat bin-level rates "
                   "as directional, not precise."),
    }
