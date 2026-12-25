"""
model_monitor.py
-----------------
Feature M: basic ML monitoring. Compares the risk-score distribution of
LIVE scored requests (this session's RiskAssessment rows) against the
TRAINING-TIME distribution (test_predictions.csv, saved during Phase 2),
using Population Stability Index (PSI) -- a standard, simple drift metric.

HONEST LIMITATION, stated here and surfaced in the API response: on a
demo/synthetic dataset with a small live sample, PSI is noisy and easily
swung by a handful of requests. This is a real computation, not theater,
but it should not be read as a production-grade monitoring signal.
"""

import numpy as np
import pandas as pd

from app.config import TEST_PREDICTIONS_PATH
from app.models.db_models import RiskAssessment

PSI_BINS = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


def _bucket_distribution(scores, bins=PSI_BINS):
    counts, _ = np.histogram(scores, bins=bins)
    props = counts / max(counts.sum(), 1)
    return np.clip(props, 1e-4, None)  # avoid log(0)


def _psi(reference_props, live_props):
    return float(np.sum((live_props - reference_props) * np.log(live_props / reference_props)))


def compute_drift_report(db):
    train_df = pd.read_csv(TEST_PREDICTIONS_PATH)
    train_scores = (train_df["y_prob"].values * 100)

    live_assessments = db.query(RiskAssessment).all()
    live_scores = np.array([a.risk_score for a in live_assessments])

    ref_props = _bucket_distribution(train_scores)
    live_props_for_chart = _bucket_distribution(live_scores) if len(live_scores) else None
    distribution = [
        {
            "bin": f"{PSI_BINS[i]}-{PSI_BINS[i + 1]}",
            "reference": round(float(ref_props[i]), 4),
            "live": round(float(live_props_for_chart[i]), 4) if live_props_for_chart is not None else None,
        }
        for i in range(len(PSI_BINS) - 1)
    ]

    if len(live_scores) < 10:
        return {
            "status": "INSUFFICIENT_LIVE_DATA",
            "distribution": distribution,
            "n_live": len(live_scores),
            "note": f"Only {len(live_scores)} live-scored request(s) so far -- need at least 10 "
                    "for a PSI estimate that means anything. Score more return requests to populate this.",
        }

    live_props = _bucket_distribution(live_scores)
    psi = round(_psi(ref_props, live_props), 4)

    if psi < 0.1:
        status = "STABLE"
        flag = "No significant drift detected."
    elif psi < 0.25:
        status = "MODERATE_SHIFT"
        flag = "Moderate distribution shift -- worth watching, not yet alarming."
    else:
        status = "POTENTIAL_DRIFT"
        flag = "Potential drift detected -- live score distribution differs meaningfully from training."

    return {
        "status": status,
        "flag": flag,
        "psi": psi,
        "distribution": distribution,
        "n_live": len(live_scores),
        "n_reference": len(train_scores),
        "avg_score_live": round(float(live_scores.mean()), 1),
        "avg_score_reference": round(float(train_scores.mean()), 1),
        "high_risk_pct_live": round(float((live_scores >= 65).mean()) * 100, 1),
        "high_risk_pct_reference": round(float((train_scores >= 65).mean()) * 100, 1),
        "limitation": (
            "Computed on synthetic demo data with a small, session-local live sample. "
            "PSI is standard practice for production drift monitoring, but with under a "
            "few hundred live samples the estimate is noisy -- treat this as a working "
            "demonstration of the monitoring mechanism, not a certified drift signal."
        ),
    }
