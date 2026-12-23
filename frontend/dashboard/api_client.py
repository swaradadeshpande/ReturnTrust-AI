"""
api_client.py
--------------
Shared HTTP client for the dashboard pages. API_BASE lives in
st.session_state so it's consistent across every page in the multipage app.
"""

import requests
import streamlit as st

DEFAULT_API_BASE = "http://localhost:8000"


def get_api_base():
    if "api_base" not in st.session_state:
        st.session_state["api_base"] = DEFAULT_API_BASE
    return st.session_state["api_base"]


def api_get(path, params=None, timeout=10):
    base = get_api_base()
    r = requests.get(f"{base}{path}", params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def api_post(path, json_body=None, timeout=15):
    base = get_api_base()
    r = requests.post(f"{base}{path}", json=json_body, timeout=timeout)
    r.raise_for_status()
    return r.json()


def require_backend():
    """Call at the top of every page. Shows a clear error and stops if the
    backend isn't reachable, instead of a raw stack trace."""
    try:
        api_get("/api/health")
    except requests.exceptions.RequestException:
        st.error(
            "Can't reach the backend API at "
            f"`{get_api_base()}`. Start it first:\n\n"
            "`cd backend && uvicorn app.main:app --reload --port 8000`\n\n"
            "Set the correct URL in the sidebar on the Home page if it's running elsewhere."
        )
        st.stop()


RISK_TAG = {
    "APPROVE_RETURN": "🟢 Low",
    "REQUIRE_INSPECTION_PROOF": "🟡 Medium",
    "DISABLE_COD": "🟠 High",
    "REJECT_RETURN": "🔴 Critical",
}

INTERVENTION_LABEL = {
    "NORMAL_RETURN": "Normal return",
    "REQUEST_PHOTO_PROOF": "Request photo proof",
    "REQUEST_UNBOXING_VIDEO": "Request unboxing video",
    "INSPECTION_REQUIRED": "Inspection required",
    "DELAY_REFUND_PENDING_INSPECTION": "Delay refund pending inspection",
    "HUMAN_REVIEW": "Human review",
    "PREPAID_ONLY_FOR_FUTURE_ORDER": "Prepaid only (future orders)",
    "ESCALATE_CASE": "Escalate case",
}
