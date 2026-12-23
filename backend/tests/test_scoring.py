"""
Tests for feature preparation and end-to-end scoring against the real
trained model. Uses persist=False so nothing touches the database.
"""

import pytest

from app.ml.model_loader import get_model
from app.ml.feature_prep import prepare_row, categorize_column
from app.services.scoring_service import score_return_request

SAMPLE_RECORD = {
    "account_age_days": 12, "city_tier": "Tier-1", "city": "Mumbai", "pincode": "411001",
    "payment_mode": "COD", "product_category": "Electronics", "order_value": 18500.0,
    "days_to_return": 1, "return_reason": "Wrong Item Received", "return_ratio_30d": 0.71,
    "cod_to_prepaid_ratio": 0.88, "device_id_user_count": 4, "category_risk_score": 0.8,
    "zip_code_fraud_rate": 0.41,
}

LOW_RISK_RECORD = {
    "account_age_days": 800, "city_tier": "Tier-2", "city": "Jaipur", "pincode": "302001",
    "payment_mode": "UPI", "product_category": "Home", "order_value": 900.0,
    "days_to_return": 10, "return_reason": "Defective Product", "return_ratio_30d": 0.1,
    "cod_to_prepaid_ratio": 0.2, "device_id_user_count": 1, "category_risk_score": 0.3,
    "zip_code_fraud_rate": 0.05,
}


@pytest.fixture(scope="module")
def loaded_model():
    return get_model()


def test_prepare_row_produces_expected_columns(loaded_model):
    row = prepare_row(SAMPLE_RECORD, loaded_model.feature_columns)
    assert list(row.columns) == loaded_model.feature_columns
    assert row.shape[0] == 1


def test_categorize_column_buckets_correctly():
    assert categorize_column("return_ratio_30d") == "behavioral"
    assert categorize_column("order_value") == "transaction"
    assert categorize_column("device_id_user_count") == "network"
    assert categorize_column("category_risk_score") == "product"
    assert categorize_column("product_category_Electronics") == "product"
    assert categorize_column("payment_mode_COD") == "transaction"


def test_high_risk_record_scores_higher_than_low_risk(loaded_model):
    high = score_return_request(SAMPLE_RECORD, loaded_model, db=None, persist=False)
    low = score_return_request(LOW_RISK_RECORD, loaded_model, db=None, persist=False)
    assert high["risk_score"] > low["risk_score"]


def test_score_response_has_required_keys(loaded_model):
    result = score_return_request(SAMPLE_RECORD, loaded_model, db=None, persist=False)
    required = {
        "risk_score", "decision", "requires_human_confirmation", "intervention",
        "risk_decomposition", "top_risk_drivers", "human_readable_reason",
        "suggested_merchant_action", "explanation_source", "model_version", "threshold_used",
    }
    assert required.issubset(result.keys())


def test_risk_decomposition_buckets_sum_close_to_risk_score(loaded_model):
    result = score_return_request(SAMPLE_RECORD, loaded_model, db=None, persist=False)
    decomp = result["risk_decomposition"]
    total = sum(decomp.values())
    # buckets are share-of-magnitude scaled to the score -- should land close, not exact
    assert abs(total - result["risk_score"]) < 5.0


def test_unpersisted_scoring_has_no_case_id(loaded_model):
    result = score_return_request(SAMPLE_RECORD, loaded_model, db=None, persist=False)
    assert "case_id" not in result
