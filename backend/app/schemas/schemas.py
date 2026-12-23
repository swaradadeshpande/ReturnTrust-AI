"""
schemas.py
----------
Pydantic request models for the API. Kept in one file since the schema
surface is still small enough to read easily in one place.
"""

from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class ReturnRequestIn(BaseModel):
    customer_id: Optional[str] = Field(None, description="Omit to auto-generate a new customer")
    customer_name: Optional[str] = "Unknown"
    return_id: Optional[str] = None
    order_id: Optional[str] = None
    device_id: Optional[str] = None

    account_age_days: int
    city_tier: str
    city: str
    pincode: str
    payment_mode: str
    product_category: str
    order_value: float
    days_to_return: int
    return_reason: str
    return_ratio_30d: float
    cod_to_prepaid_ratio: float
    device_id_user_count: int
    category_risk_score: float
    zip_code_fraud_rate: float

    order_date: Optional[str] = None
    return_request_date: Optional[str] = None
    actual_label: Optional[int] = None  # only meaningful when scoring synthetic dataset rows

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "customer_id": "CUST-DEMO-001",
            "account_age_days": 12,
            "city_tier": "Tier-1",
            "city": "Mumbai",
            "pincode": "411001",
            "payment_mode": "COD",
            "product_category": "Electronics",
            "order_value": 18500.0,
            "days_to_return": 1,
            "return_reason": "Wrong Item Received",
            "return_ratio_30d": 0.71,
            "cod_to_prepaid_ratio": 0.88,
            "device_id_user_count": 4,
            "category_risk_score": 0.8,
            "zip_code_fraud_rate": 0.41,
        }
    })


class ReviewDecisionIn(BaseModel):
    reviewer_decision: str
    reviewer_notes: Optional[str] = None
    reviewer: Optional[str] = "demo_reviewer"


class FeedbackIn(BaseModel):
    actual_outcome: str
