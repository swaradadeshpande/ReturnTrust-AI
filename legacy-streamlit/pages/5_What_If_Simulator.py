import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_client import api_post, require_backend, RISK_TAG, INTERVENTION_LABEL

st.set_page_config(page_title="What-If Simulator", layout="wide")
require_backend()

st.title("What-If Customer Simulator")
st.caption("Feature I — edit any signal, see the risk assessment change live. Nothing here is persisted.")

col1, col2, col3 = st.columns(3)
with col1:
    account_age_days = st.slider("Account age (days)", 0, 1800, 30)
    return_ratio_30d = st.slider("Return ratio (30d)", 0.0, 1.0, 0.2, 0.01)
    device_id_user_count = st.slider("Accounts sharing this device", 1, 8, 1)
with col2:
    order_value = st.number_input("Order value (₹)", value=3000.0, step=100.0)
    days_to_return = st.slider("Days to return", 0, 20, 5)
    cod_to_prepaid_ratio = st.slider("COD usage ratio", 0.0, 1.0, 0.3, 0.01)
with col3:
    payment_mode = st.selectbox("Payment mode", ["UPI", "COD", "Credit Card", "Debit Card", "NetBanking"])
    product_category = st.selectbox("Product category", ["Electronics", "Apparel", "Jewelry", "Footwear", "Home", "Beauty"])
    return_reason = st.selectbox("Return reason", ["Wrong Item Received", "Didn't Fit", "Changed Mind",
                                                      "Not as Described", "Defective Product", "Size Issue"])

CATEGORY_RISK = {"Jewelry": 0.90, "Electronics": 0.80, "Apparel": 0.60, "Footwear": 0.50, "Beauty": 0.40, "Home": 0.30}
zip_code_fraud_rate = st.slider("Pincode historical fraud rate", 0.0, 0.6, 0.1, 0.01)

payload = {
    "account_age_days": account_age_days, "city_tier": "Tier-1", "city": "Mumbai", "pincode": "400001",
    "payment_mode": payment_mode, "product_category": product_category, "order_value": order_value,
    "days_to_return": days_to_return, "return_reason": return_reason, "return_ratio_30d": return_ratio_30d,
    "cod_to_prepaid_ratio": cod_to_prepaid_ratio, "device_id_user_count": device_id_user_count,
    "category_risk_score": CATEGORY_RISK[product_category], "zip_code_fraud_rate": zip_code_fraud_rate,
}

result = api_post("/api/simulator/whatif", payload)

st.divider()
c1, c2, c3 = st.columns(3)
c1.metric("Risk Score", f"{result['risk_score']}/100")
c2.metric("Risk Band", RISK_TAG.get(result["decision"], result["decision"]))
c3.metric("Human Review Required", "Yes" if result["intervention"]["requires_human_approval"] else "No")

st.subheader("Recommended intervention")
st.write(f"**{INTERVENTION_LABEL.get(result['intervention']['intervention'])}**")
st.caption(result["intervention"]["reason"])
if result["intervention"]["secondary_recommendation"]:
    st.caption(f"Secondary: {INTERVENTION_LABEL.get(result['intervention']['secondary_recommendation'])}")

st.subheader("Top drivers")
for d in result["top_risk_drivers"][:3]:
    st.write(f"- **{d['feature']}** = {d['value']} (SHAP contribution: {d['shap_contribution']:+.3f}, category: {d['category']})")

st.subheader("Risk decomposition")
st.bar_chart(result["risk_decomposition"])
