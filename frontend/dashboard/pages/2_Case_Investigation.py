import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from api_client import api_get, require_backend, RISK_TAG

st.set_page_config(page_title="Case Investigation", layout="wide")
require_backend()

st.title("Case Investigation")
st.caption("Feature P — the full evidence bundle behind a single risk decision.")

cases = api_get("/api/cases", params={"limit": 100})
if not cases:
    st.info("No cases yet. Go to Return Queue and score a batch first.")
    st.stop()

case_labels = {c["case_id"]: f"{c['case_id']} — {c['customer_id']} — {RISK_TAG.get(c['decision'], c['decision'])}" for c in cases}
selected = st.selectbox("Select a case", list(case_labels.keys()), format_func=lambda x: case_labels[x])

detail = api_get(f"/api/cases/{selected}")

cs = detail["case_summary"]
risk = detail["risk"]

st.header(f"Case {cs['case_id']}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Overall Risk Score", f"{risk['overall_score']}/100")
c2.metric("Decision", RISK_TAG.get(risk["decision"], risk["decision"]))
c3.metric("Status", cs["status"])
c4.metric("Requires Human Confirmation", "Yes" if risk["requires_human_confirmation"] else "No")

st.subheader("Case Summary")
col1, col2 = st.columns(2)
with col1:
    st.write(f"**Customer:** {cs['customer_id']}")
    st.write(f"**Order:** {cs['order_id']}")
    st.write(f"**Product category:** {cs['product_category']}")
with col2:
    st.write(f"**Order value:** ₹{cs['order_value']:,.0f}")
    st.write(f"**Return reason:** {cs['return_reason']}")
    st.write(f"**Created:** {cs['created_at']}")

st.divider()
st.subheader("Risk Score Decomposition (Feature E)")
decomp = risk["decomposition"]
if decomp:
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Behavioral", f"+{decomp['behavioral']}")
    d2.metric("Transaction", f"+{decomp['transaction']}")
    d3.metric("Network", f"+{decomp['network']}")
    d4.metric("Product", f"+{decomp['product']}")
    st.bar_chart(pd.Series(decomp))

st.subheader("Top SHAP Drivers")
drivers_df = pd.DataFrame(detail["shap_drivers"])
if not drivers_df.empty:
    st.dataframe(drivers_df, width='stretch')

st.divider()
st.subheader("Why this return? (Feature F)")
rec = detail["recommended_action"]
st.markdown(f"**Why was this flagged?**\n\n{rec['reason']}")
st.markdown(f"**What should the merchant do?**\n\n{rec['suggested_merchant_action']}")
st.markdown(
    "**What should NOT happen?**\n\n"
    "Do not automatically reject solely on the model score. Human confirmation is "
    "required for any high-impact action -- see the decision policy in `app/risk/policy.py`."
)
st.caption(f"Explanation source: `{rec['explanation_source']}`" +
           (" (LLM was unavailable — deterministic fallback used)" if rec["explanation_source"] == "fallback_template" else " (LLM-phrased)"))

st.divider()
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Customer Timeline (Feature B)")
    timeline = detail["customer_timeline"]
    if timeline:
        for t in timeline:
            st.write(f"**{t['timestamp'][:10]}** — {t['product_category']}, ₹{t['order_value']:,.0f} "
                      f"→ risk {t['risk_score']} → {RISK_TAG.get(t['decision'], t['decision'])}")
    else:
        st.write("No prior history for this customer.")

with col_b:
    st.subheader("Related Accounts (Feature D)")
    related = detail["related_accounts"]
    if related.get("related_accounts"):
        st.warning(related["flag"])
        for r in related["related_accounts"]:
            st.write(f"- **{r['related_customer_id']}** via {r['relation']} "
                      f"(device `{r['shared_device_id']}`), categories: {r['their_categories_returned']}")
    else:
        st.write("No linked accounts detected.")

st.divider()
st.subheader("Pattern Detection (Feature C)")
patterns = detail["patterns"]
if patterns:
    for p in patterns:
        st.write(f"**{p['pattern_type']}** — severity: {p['severity']}, confidence: {p['confidence']:.2f}")
        st.caption("Evidence: " + "; ".join(p["evidence"]))
else:
    st.write("No behavioral patterns flagged.")

st.divider()
st.subheader("Human Decisions & Feedback")
if detail["human_decisions"]:
    for d in detail["human_decisions"]:
        st.write(f"- {d['decided_at'][:19]} — **{d['decision']}** by {d['reviewer']}"
                  + (f" — _{d['notes']}_" if d["notes"] else ""))
else:
    st.write("No human review recorded yet. Go to **Human Review** to act on this case.")

if detail["feedback"]:
    st.write(f"**Recorded outcome:** {detail['feedback']['actual_outcome']}")

st.caption(f"Model version: {detail['model_info']['model_version']} · "
           f"Threshold: {detail['model_info']['threshold']}")
