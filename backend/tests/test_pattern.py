"""
Tests for pattern_service.detect_patterns, using an isolated in-memory
SQLite database seeded with hand-crafted return history -- not the real
app database.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.db_models import Base, ReturnRequest
from app.services import pattern_service


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def _make_return(return_id, customer_id, **overrides):
    defaults = dict(
        return_id=return_id, order_id=f"ORD-{return_id}", customer_id=customer_id,
        product_category="Electronics", order_value=1000.0, payment_mode="COD",
        days_to_return=5, return_reason="Changed Mind", return_ratio_30d=0.2,
        cod_to_prepaid_ratio=0.5, device_id_user_count=1, category_risk_score=0.5,
        zip_code_fraud_rate=0.1, order_date="2026-01-01", return_request_date="2026-01-06",
    )
    defaults.update(overrides)
    return ReturnRequest(**defaults)


def test_high_return_velocity_detected(db_session):
    for i in range(5):
        db_session.add(_make_return(f"RTN-{i}", "CUST-X"))
    db_session.commit()

    patterns = pattern_service.detect_patterns(db_session, "CUST-X", {"return_reason": "Changed Mind",
                                                                        "device_id_user_count": 1,
                                                                        "product_category": "Electronics"})
    types = [p["pattern_type"] for p in patterns]
    assert "HIGH_RETURN_VELOCITY" in types


def test_no_patterns_for_single_clean_return(db_session):
    db_session.add(_make_return("RTN-1", "CUST-CLEAN"))
    db_session.commit()

    patterns = pattern_service.detect_patterns(db_session, "CUST-CLEAN", {"return_reason": "Changed Mind",
                                                                           "device_id_user_count": 1,
                                                                           "product_category": "Home"})
    assert patterns == []


def test_repeated_high_value_returns_detected(db_session):
    db_session.add(_make_return("RTN-1", "CUST-HV", order_value=8000))
    db_session.add(_make_return("RTN-2", "CUST-HV", order_value=9000))
    db_session.commit()

    patterns = pattern_service.detect_patterns(db_session, "CUST-HV", {"return_reason": "Changed Mind",
                                                                        "device_id_user_count": 1,
                                                                        "product_category": "Electronics"})
    types = [p["pattern_type"] for p in patterns]
    assert "REPEATED_HIGH_VALUE_RETURNS" in types
    pattern = next(p for p in patterns if p["pattern_type"] == "REPEATED_HIGH_VALUE_RETURNS")
    assert len(pattern["evidence"]) >= 1


def test_device_sharing_pattern_from_current_record(db_session):
    db_session.add(_make_return("RTN-1", "CUST-DEV"))
    db_session.commit()

    patterns = pattern_service.detect_patterns(db_session, "CUST-DEV", {"return_reason": "Changed Mind",
                                                                          "device_id_user_count": 5,
                                                                          "product_category": "Electronics"})
    types = [p["pattern_type"] for p in patterns]
    assert "DEVICE_SHARING" in types
