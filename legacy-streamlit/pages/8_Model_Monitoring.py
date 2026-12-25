import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from api_client import api_get, require_backend

st.set_page_config(page_title="Model Monitoring", layout="wide")
require_backend()

st.title("Model Monitoring")
st.caption("Features M & N — drift detection and probability calibration, computed on real data, "
           "with honest limitations stated where they apply.")

st.header("Drift Monitoring (PSI)")
drift = api_get("/api/analytics/monitoring")

if drift["status"] == "INSUFFICIENT_LIVE_DATA":
    st.info(drift["note"])
else:
    badge = {"STABLE": "🟢", "MODERATE_SHIFT": "🟡", "POTENTIAL_DRIFT": "🔴"}.get(drift["status"], "")
    st.subheader(f"{badge} {drift['flag']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("PSI", drift["psi"])
    c2.metric("Avg score (live)", drift["avg_score_live"])
    c3.metric("Avg score (training reference)", drift["avg_score_reference"])
    c4, c5 = st.columns(2)
    c4.metric("High-risk % (live)", f"{drift['high_risk_pct_live']}%")
    c5.metric("High-risk % (reference)", f"{drift['high_risk_pct_reference']}%")
    st.warning(drift["limitation"])

st.divider()
st.header("Probability Calibration")
model_quality = api_get("/api/analytics/model")
cal = model_quality["calibration"]

c1, c2 = st.columns(2)
c1.metric("Brier score", cal["brier_score"])
c2.metric("Populated bins", cal["n_bins_populated"])
st.write(cal["interpretation"])
st.caption(cal["caveat"])

if cal["calibration_curve"]:
    curve_df = pd.DataFrame(cal["calibration_curve"])
    st.dataframe(curve_df, width='stretch')
    st.line_chart(curve_df.set_index("bin_range")[["mean_predicted_score", "observed_abuse_rate"]])

st.divider()
st.header("Model vs. Human Outcomes (Feature L)")
mvh = model_quality["model_vs_human_outcomes"]
if mvh["n_reviewed"] == 0:
    st.info(mvh["note"])
else:
    cm = mvh["confusion_matrix"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("TP", cm["TP"])
    c2.metric("FP", cm["FP"])
    c3.metric("FN", cm["FN"])
    c4.metric("TN", cm["TN"])
    st.write(f"Precision: {mvh['precision']} · Recall: {mvh['recall']}")
    st.warning(mvh["caveat"])
