import streamlit as st
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from api_client import api_get, require_backend

st.set_page_config(page_title="Audit Logs", layout="wide")
require_backend()

st.title("Audit Logs")
st.caption("Feature Q — every model scoring, case creation, and reviewer decision is logged here.")

limit = st.slider("Number of events", 10, 500, 100)
data = api_get("/api/audit", params={"limit": limit})
events = data["events"]

if not events:
    st.info("No audit events yet.")
    st.stop()

df = pd.DataFrame(events)
df["metadata"] = df["metadata"].apply(lambda m: str(m))

event_type_filter = st.multiselect("Filter by event type", sorted(df["event_type"].unique()))
if event_type_filter:
    df = df[df["event_type"].isin(event_type_filter)]

st.dataframe(df[["timestamp", "actor", "event_type", "case_id", "metadata"]], width='stretch')
st.caption(f"{len(df)} event(s) shown.")

st.subheader("Event type breakdown")
st.bar_chart(df["event_type"].value_counts())
