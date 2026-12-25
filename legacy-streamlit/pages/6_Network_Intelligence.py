import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_client import api_get, require_backend

st.set_page_config(page_title="Network Intelligence", layout="wide")
require_backend()

st.title("Network Intelligence")
st.caption("Feature D — customer/device relationships. Linked accounts are evidence to review, "
           "never automatic proof of fraud.")

data = api_get("/api/network")
clusters = data["clusters"]

if not clusters:
    st.info("No coordinated clusters detected in the current session's data. "
            "Try scoring return requests that share a device_id to see this in action "
            "(the What-If simulator doesn't persist, so use Return Queue with real dataset rows, "
            "which occasionally share devices by construction).")
    st.stop()

st.metric("Clusters detected", data["cluster_count"])

for cluster in clusters:
    with st.expander(f"Cluster of {cluster['cluster_size']} accounts — "
                      f"₹{cluster['total_return_value']:,.0f} total return value"):
        st.warning(cluster["flag"])
        st.write(f"**Customer IDs:** {', '.join(cluster['customer_ids'])}")
        st.write(f"**Shared devices:** {', '.join(cluster['shared_devices'])}")
        st.write(f"**Categories involved:** {', '.join(cluster['categories_involved'])}")
