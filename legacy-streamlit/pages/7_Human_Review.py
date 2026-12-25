import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_client import api_get, api_post, require_backend, RISK_TAG

st.set_page_config(page_title="Human Review", layout="wide")
require_backend()

st.title("Human-in-the-Loop Review")
st.caption("Feature K — every high-impact action waits here for a human decision.")

cases = api_get("/api/cases", params={"status": "HUMAN_REVIEW", "limit": 50})
cases += api_get("/api/cases", params={"status": "HIGH_RISK", "limit": 50})

if not cases:
    st.info("No cases currently waiting for review.")
    st.stop()

case_labels = {c["case_id"]: f"{c['case_id']} — {c['customer_id']} — {RISK_TAG.get(c['decision'], c['decision'])} — {c['status']}"
               for c in cases}
selected = st.selectbox("Select a case to review", list(case_labels.keys()), format_func=lambda x: case_labels[x])

detail = api_get(f"/api/cases/{selected}")
cs = detail["case_summary"]
risk = detail["risk"]

c1, c2, c3 = st.columns(3)
c1.metric("Risk Score", f"{risk['overall_score']}/100")
c2.metric("Model Decision", RISK_TAG.get(risk["decision"], risk["decision"]))
c3.metric("Status", cs["status"])

st.write(f"**Reason:** {detail['recommended_action']['reason']}")
st.write(f"**Model suggests:** {detail['recommended_action']['suggested_merchant_action']}")

if detail["patterns"]:
    st.warning(f"{len(detail['patterns'])} behavioral pattern(s) flagged — see Case Investigation for detail.")

st.divider()
st.subheader("Reviewer decision")

with st.form("review_form"):
    decision = st.selectbox("Decision", [
        "APPROVE", "APPROVE_WITH_INSPECTION", "REQUEST_MORE_EVIDENCE",
        "REJECT", "MARK_LEGITIMATE", "MARK_CONFIRMED_ABUSE",
    ])
    notes = st.text_area("Notes (optional)")
    submitted = st.form_submit_button("Submit decision")

    if submitted:
        res = api_post(f"/api/review/{selected}", {"reviewer_decision": decision, "reviewer_notes": notes})
        st.success(f"Recorded: {res['reviewer_decision']} → case status now {res['new_status']}")
        st.rerun()

st.divider()
st.subheader("Record actual outcome (feeds Model Monitoring)")
with st.form("feedback_form"):
    outcome = st.selectbox("Actual outcome", ["LEGITIMATE", "CONFIRMED_ABUSE", "UNCERTAIN"])
    fb_submitted = st.form_submit_button("Record outcome")
    if fb_submitted:
        res = api_post(f"/api/review/{selected}/feedback", {"actual_outcome": outcome})
        st.success(f"Outcome recorded: {res['actual_outcome']}")
