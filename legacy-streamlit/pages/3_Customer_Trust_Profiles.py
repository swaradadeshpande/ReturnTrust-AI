import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from api_client import api_get, require_backend

st.set_page_config(page_title="Customer Trust Profiles", layout="wide")
require_backend()

st.title("Customer Trust Profiles")
st.caption("Feature A — aggregated, proportional risk/trust signal. Never a permanent label.")

cases = api_get("/api/cases", params={"limit": 200})
customer_ids = sorted({c["customer_id"] for c in cases})

if not customer_ids:
    st.info("No customers scored yet. Go to Return Queue first.")
    st.stop()

selected = st.selectbox("Select a customer", customer_ids)

try:
    profile = api_get(f"/api/customers/{selected}")
except Exception:
    st.error("No profile data for this customer.")
    st.stop()

STATE_COLOR = {
    "LOW_RISK": "🟢", "NORMAL": "⚪", "WATCH": "🟡", "REVIEW": "🟠", "HIGH_RISK": "🔴",
}

st.header(f"{selected} — {STATE_COLOR.get(profile['risk_state'], '')} {profile['risk_state']}")
st.caption(profile["data_scope_note"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Trust Score", f"{profile['trust_score']}/100")
c2.metric("Avg Risk Score", profile["avg_risk_score"])
c3.metric("Total Returns Observed", profile["total_returns_observed"])
c4.metric("Avg Order Value", f"₹{profile['avg_order_value']:,.0f}")

c5, c6, c7, c8 = st.columns(4)
c5.metric("Returns (7d)", profile["returns_last_7d"])
c6.metric("Returns (30d)", profile["returns_last_30d"])
c7.metric("Returns (90d)", profile["returns_last_90d"])
c8.metric("High-Value Returns", profile["high_value_return_count"])

c9, c10, c11 = st.columns(3)
c9.metric("Confirmed Abuse", profile["confirmed_abuse_count"])
c10.metric("False Positives (reviewer-cleared)", profile["false_positive_count"])
c11.metric("Legitimate Confirmed", profile["legitimate_confirmed_count"])

st.divider()
st.subheader("Return Risk Timeline (Feature B)")
timeline = api_get(f"/api/customers/{selected}/timeline")["timeline"]
if timeline:
    tl_df = pd.DataFrame(timeline)
    st.line_chart(tl_df.set_index("timestamp")["risk_score"])
    st.dataframe(tl_df[["timestamp", "product_category", "order_value", "risk_score", "decision", "case_status"]],
                 width='stretch')
