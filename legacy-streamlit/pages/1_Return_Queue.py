import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from api_client import api_get, api_post, require_backend, RISK_TAG, INTERVENTION_LABEL

DATASET_PATH = Path(__file__).resolve().parent.parent.parent.parent / "backend" / "data" / "return_abuse_data.csv"

st.set_page_config(page_title="Return Queue", layout="wide")
require_backend()

st.title("Return Operations Queue")
st.caption("Feature J — score real dataset rows on demand, or browse everything scored so far.")

tab1, tab2 = st.tabs(["📥 Score new requests", "📋 Recent queue"])

with tab1:
    st.subheader("Score a batch from the synthetic dataset")
    n = st.slider("How many to score", 1, 25, 8)
    if st.button("Score new batch"):
        df = pd.read_csv(DATASET_PATH)
        sample = df.sample(n)

        FIELDS = ["account_age_days", "city_tier", "city", "pincode", "payment_mode",
                   "product_category", "order_value", "days_to_return", "return_reason",
                   "return_ratio_30d", "cod_to_prepaid_ratio", "device_id_user_count",
                   "category_risk_score", "zip_code_fraud_rate"]
        TYPES = {"account_age_days": int, "days_to_return": int, "device_id_user_count": int,
                  "order_value": float, "return_ratio_30d": float, "cod_to_prepaid_ratio": float,
                  "category_risk_score": float, "zip_code_fraud_rate": float}

        results = []
        with st.spinner(f"Scoring {n} requests..."):
            for _, row in sample.iterrows():
                payload = {f: TYPES.get(f, str)(row[f]) for f in FIELDS}
                payload["customer_id"] = row["customer_id"]
                payload["device_id"] = row["device_id"]
                res = api_post("/api/returns/score", payload)
                results.append(res)

        st.success(f"Scored {len(results)} requests.")
        display_df = pd.DataFrame([{
            "case_id": r["case_id"], "customer_id": r["customer_id"],
            "risk_score": r["risk_score"], "risk_tag": RISK_TAG.get(r["decision"], r["decision"]),
            "intervention": INTERVENTION_LABEL.get(r["intervention"]["intervention"]),
            "human_approval_needed": r["intervention"]["requires_human_approval"],
            "reason": r["human_readable_reason"],
        } for r in results])
        st.dataframe(display_df, width='stretch')

with tab2:
    st.subheader("All recently scored return requests")
    status_filter = st.selectbox("Filter by status", ["All", "NEW", "HIGH_RISK", "HUMAN_REVIEW", "RESOLVED"])
    params = {} if status_filter == "All" else {"status": status_filter}
    cases = api_get("/api/cases", params=params)

    if not cases:
        st.info("No cases yet -- score a batch in the tab above first.")
    else:
        df = pd.DataFrame(cases)
        df["risk_tag"] = df["decision"].map(lambda d: RISK_TAG.get(d, d))
        st.dataframe(
            df[["case_id", "customer_id", "product_category", "order_value",
                "risk_score", "risk_tag", "status", "timestamp"]],
            width='stretch',
        )
        st.caption(f"{len(cases)} case(s) shown. Open **Case Investigation** to inspect one in detail.")
