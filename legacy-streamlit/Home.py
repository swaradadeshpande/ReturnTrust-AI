"""
Home.py
-------
Executive Overview. Run with:  streamlit run Home.py  (from frontend/dashboard/)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st
from api_client import get_api_base, api_get, require_backend

st.set_page_config(page_title="Return Risk & Trust Platform", layout="wide", page_icon="🛡️")

st.sidebar.title("🛡️ Risk Platform")
st.session_state["api_base"] = st.sidebar.text_input("API base URL", value=get_api_base())
st.sidebar.caption("Start the backend first:\n`cd backend && uvicorn app.main:app --reload --port 8000`")
st.sidebar.divider()
st.sidebar.markdown(
    "**Navigation**\n\n"
    "Use the pages list above to move between:\n"
    "Return Queue · Case Investigation · Trust Profiles · Policy Simulator · "
    "What-If Simulator · Network Intelligence · Human Review · Model Monitoring · Audit Logs"
)

require_backend()

st.title("Executive Overview")
st.caption("Return Risk & Trust Management Platform · Razorpay AI Buildathon, Track 2")

overview = api_get("/api/analytics/overview")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Return Requests", overview["total_return_requests"])
c2.metric("High-Risk Returns", overview["high_risk_returns"])
c3.metric("Review Backlog", overview["review_backlog"])
c4.metric("Confirmed Abuse (session)", overview["confirmed_abuse_count"])

c5, c6, c7, c8 = st.columns(4)
c5.metric("Avg Risk Score", overview["average_risk_score"])
c6.metric("Potential Loss Prevented (session)", f"₹{overview['potential_loss_prevented_live']:,.0f}")
fpr = overview["false_positive_rate_live"]
c7.metric("False Positive Rate (session)", f"{fpr:.1%}" if fpr is not None else "n/a")
official = overview.get("official_held_out_metrics", {})
c8.metric("Official Net Margin Saved (held-out)", f"₹{official.get('ml', {}).get('net_margin_saved', 0):,.0f}")

st.info(overview["note"])
if overview.get("false_positive_rate_note"):
    st.caption(overview["false_positive_rate_note"])

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Official held-out test metrics (Phase 2, never re-tuned)")
    ml = official.get("ml", {})
    baseline = official.get("rule_baseline", {})
    st.write(f"**Threshold:** {official.get('flag_threshold', 'n/a')} (tuned on validation split)")
    st.table({
        "Metric": ["Precision", "Recall", "F1", "ROC-AUC", "Net Margin Saved (₹)"],
        "ML Risk Engine": [str(ml.get("precision")), str(ml.get("recall")), str(ml.get("f1")), str(ml.get("roc_auc")),
                            f"{ml.get('net_margin_saved', 0):,.0f}"],
        "Rule Baseline": [str(baseline.get("precision")), str(baseline.get("recall")), str(baseline.get("f1")), "n/a",
                           f"{baseline.get('net_margin_saved', 0):,.0f}"],
    })

with col_right:
    st.subheader("Quick actions")
    st.markdown(
        "- **Return Queue** → see recently scored requests\n"
        "- **What-If Simulator** → try hypothetical return scenarios live\n"
        "- **Policy Simulator** → explore threshold/cost trade-offs\n"
        "- **Network Intelligence** → check for coordinated return rings\n"
    )
    st.caption(
        "This system never auto-rejects a return. Every high-impact action "
        "requires human confirmation -- see the Human Review page."
    )
