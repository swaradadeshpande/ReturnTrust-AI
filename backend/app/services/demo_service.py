"""
demo_service.py
----------------
Helpers for demos: draw rows from the synthetic dataset and (optionally)
score a batch of them through the normal scoring pipeline.

These go through `score_return_request` exactly like a real submission --
nothing here bypasses the risk policy, persistence or audit logging.
"""

import functools

import pandas as pd

from app.config import DATASET_PATH
from app.services.scoring_service import score_return_request

FORM_FIELDS = [
    "account_age_days", "city_tier", "city", "pincode", "payment_mode",
    "product_category", "order_value", "days_to_return", "return_reason",
    "return_ratio_30d", "cod_to_prepaid_ratio", "device_id_user_count",
    "category_risk_score", "zip_code_fraud_rate",
]
INT_FIELDS = {"account_age_days", "days_to_return", "device_id_user_count"}
FLOAT_FIELDS = {"order_value", "return_ratio_30d", "cod_to_prepaid_ratio",
                "category_risk_score", "zip_code_fraud_rate"}


@functools.lru_cache(maxsize=1)
def _dataset() -> pd.DataFrame:
    return pd.read_csv(DATASET_PATH, dtype={"pincode": str})


def _row_to_payload(row, include_ids: bool) -> dict:
    payload = {}
    for f in FORM_FIELDS:
        v = row[f]
        payload[f] = int(v) if f in INT_FIELDS else float(v) if f in FLOAT_FIELDS else str(v)
    if include_ids:
        payload["customer_id"] = str(row["customer_id"])
        payload["device_id"] = str(row["device_id"])
    return payload


def sample_return(kind: str = "random") -> dict:
    """kind: 'abuse' | 'legit' | 'random'. Returns a ReturnRequestIn-shaped dict
    (without customer/device ids, so submitting it creates a fresh customer)."""
    df = _dataset()
    if kind == "abuse":
        df = df[df["is_return_abuse"] == 1]
    elif kind == "legit":
        df = df[df["is_return_abuse"] == 0]
    row = df.sample(1).iloc[0]
    payload = _row_to_payload(row, include_ids=False)
    payload["_source_label"] = "abuse" if int(row["is_return_abuse"]) == 1 else "legit"
    return payload


def seed_batch(db, loaded_model, n: int, actor: str) -> dict:
    """Score `n` rows from the synthetic dataset through the normal pipeline.

    For batches of 10+, three of the accounts are made to share one device so
    the Network Intelligence page has a (clearly synthetic) ring to show.
    """
    df = _dataset().sample(n)
    scored = []
    for i, (_, row) in enumerate(df.iterrows()):
        record = _row_to_payload(row, include_ids=True)
        if n >= 10 and i < 3:
            record["device_id"] = "DEV-DEMO-RING-01"
        res = score_return_request(record, loaded_model, db, actor=actor, persist=True)
        scored.append({
            "case_id": res["case_id"], "customer_id": res["customer_id"],
            "risk_score": res["risk_score"], "decision": res["decision"],
        })
    return {"requested": n, "scored": len(scored), "results": scored}
