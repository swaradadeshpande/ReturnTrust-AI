"""
feature_prep.py
----------------
Turns a raw return-request record into the one-hot encoded row the model
expects, and maps feature columns to the four risk categories used for
the Risk Score Decomposition panel (behavioral / transaction / network /
product) -- see FEATURE_E in the product spec.
"""

import numpy as np
import pandas as pd

PRETTY_NAMES = {
    "return_ratio_30d": "return ratio in the last 30 days",
    "account_age_days": "account age",
    "cod_to_prepaid_ratio": "COD usage ratio",
    "device_id_user_count": "number of accounts sharing this device",
    "category_risk_score": "product category risk",
    "zip_code_fraud_rate": "pincode historical fraud rate",
    "days_to_return": "days between delivery and return request",
    "order_value": "order value",
}

# Every raw / one-hot-prefix column maps to exactly one of these 4 buckets.
# This mapping is used to decompose SHAP contributions, not to fabricate
# new signal -- the underlying numbers are the model's real SHAP values.
CATEGORY_PREFIXES = {
    "behavioral": ["return_ratio_30d", "account_age_days", "return_reason"],
    "transaction": ["order_value", "payment_mode", "days_to_return", "cod_to_prepaid_ratio"],
    "network": ["device_id_user_count", "zip_code_fraud_rate", "pincode", "city_tier", "city"],
    "product": ["category_risk_score", "product_category"],
}


def categorize_column(col_name):
    for category, prefixes in CATEGORY_PREFIXES.items():
        for p in prefixes:
            if col_name == p or col_name.startswith(p + "_"):
                return category
    return "other"


def prepare_row(record, feature_columns):
    df = pd.DataFrame([record])
    df = pd.get_dummies(df, columns=["city_tier", "city", "pincode", "payment_mode",
                                      "product_category", "return_reason"])
    for col in feature_columns:
        if col not in df.columns:
            df[col] = 0
    return df[feature_columns]


def normalize_value(raw_value):
    """Cast numpy scalar types to plain Python types for JSON-serializability."""
    if isinstance(raw_value, (np.bool_, bool)):
        return bool(raw_value)
    if isinstance(raw_value, (np.integer,)):
        return int(raw_value)
    if isinstance(raw_value, (np.floating,)):
        return float(raw_value)
    return raw_value
