import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_client import api_get, require_backend

st.set_page_config(page_title="Policy Simulator", layout="wide")
require_backend()

st.title("Financial Impact / Policy Simulator")
st.caption("Feature H — SIMULATED results on the fixed held-out test set. "
           "Never a new model fit. Always clearly separated from measured results.")

official = api_get("/api/analytics/financial")
st.info(f"Officially reported operating point: threshold **{official['flag_threshold']}**, "
        f"Net Margin Saved **₹{official['ml']['net_margin_saved']:,.0f}** (measured, not simulated).")

st.subheader("Adjust assumptions")
col1, col2, col3 = st.columns(3)
with col1:
    threshold = st.slider("Risk threshold", 0.0, 1.0, float(official["flag_threshold"]), 0.01)
with col2:
    ltv_loss = st.number_input("Customer LTV loss per false positive (₹)", value=800, step=50)
with col3:
    review_cost = st.number_input("Manual review cost per flagged case (₹)", value=40, step=10)

sim = api_get("/api/simulator/policy", params={
    "threshold": threshold, "customer_ltv_loss": ltv_loss, "manual_review_cost": review_cost,
})

st.warning(f"⚠️ {sim['mode']}")

st.subheader("Standard metrics")
m = sim["standard_metrics"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Precision", m["precision"])
c2.metric("Recall", m["recall"])
c3.metric("F1", m["f1"])
c4.metric("ROC-AUC", m["roc_auc"])

st.subheader("Financial impact")
fi = sim["financial_impact"]
cm = sim["confusion_matrix"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Fraud Loss Prevented", f"₹{fi['fraud_loss_prevented']:,.0f}")
c2.metric("Manual Review Cost", f"₹{fi['manual_review_cost']:,.0f}")
c3.metric("False Positive Cost", f"₹{fi['false_positive_cost']:,.0f}")
c4.metric("Net Impact", f"₹{fi['net_impact']:,.0f}")

st.caption(f"Confusion matrix on held-out test set at threshold {threshold}: "
           f"TP={cm['TP']}, FP={cm['FP']}, FN={cm['FN']}, TN={cm['TN']}")

st.divider()
st.subheader("Sweep the threshold")
if st.button("Run sweep (0.05 to 0.95)"):
    import pandas as pd
    rows = []
    for t in [round(x * 0.05, 2) for x in range(1, 20)]:
        s = api_get("/api/simulator/policy", params={
            "threshold": t, "customer_ltv_loss": ltv_loss, "manual_review_cost": review_cost,
        })
        rows.append({"threshold": t, "net_impact": s["financial_impact"]["net_impact"],
                      "precision": s["standard_metrics"]["precision"], "recall": s["standard_metrics"]["recall"]})
    df = pd.DataFrame(rows).set_index("threshold")
    st.line_chart(df[["net_impact"]])
    st.line_chart(df[["precision", "recall"]])
    best = df["net_impact"].idxmax()
    st.success(f"Best net impact in this sweep: threshold {best} → ₹{df.loc[best, 'net_impact']:,.0f}")
