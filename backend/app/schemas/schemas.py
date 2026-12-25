"""
schemas.py
----------
Pydantic request models for the API.

Return-request fields carry range/length constraints so malformed or absurd
values are rejected with a 422 before they ever reach the model. Categorical
fields (payment_mode, product_category, ...) stay free strings on purpose:
the model one-hot encodes them and treats an unseen value as "none of the
known categories", and the safety tests rely on that behaviour. The React UI
only offers the known values via dropdowns.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

ShortText = Field(..., min_length=1, max_length=100)


class ReturnRequestIn(BaseModel):
    customer_id: Optional[str] = Field(None, max_length=64, description="Omit to auto-generate a new customer")
    customer_name: Optional[str] = Field("Unknown", max_length=120)
    return_id: Optional[str] = Field(None, max_length=64)
    order_id: Optional[str] = Field(None, max_length=64)
    device_id: Optional[str] = Field(None, max_length=64)

    account_age_days: int = Field(..., ge=0, le=20000)
    city_tier: str = ShortText
    city: str = ShortText
    pincode: str = Field(..., min_length=1, max_length=12)
    payment_mode: str = ShortText
    product_category: str = ShortText
    order_value: float = Field(..., gt=0, le=10_000_000)
    days_to_return: int = Field(..., ge=0, le=365)
    return_reason: str = ShortText
    return_ratio_30d: float = Field(..., ge=0, le=1)
    cod_to_prepaid_ratio: float = Field(..., ge=0, le=1)
    device_id_user_count: int = Field(..., ge=1, le=1000)
    category_risk_score: float = Field(..., ge=0, le=1)
    zip_code_fraud_rate: float = Field(..., ge=0, le=1)

    order_date: Optional[str] = Field(None, max_length=32)
    return_request_date: Optional[str] = Field(None, max_length=32)
    actual_label: Optional[int] = Field(None, ge=0, le=1)  # only meaningful when scoring synthetic dataset rows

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
    reviewer_decision: str = Field(..., max_length=64)
    reviewer_notes: Optional[str] = Field(None, max_length=2000)
    # Accepted for backwards compatibility but IGNORED: the reviewer identity
    # always comes from the authenticated user so it cannot be spoofed.
    reviewer: Optional[str] = Field(None, max_length=120)


class FeedbackIn(BaseModel):
    actual_outcome: str = Field(..., max_length=64)


class AssignCaseIn(BaseModel):
    # Only admins may assign to someone other than themselves.
    assignee_email: Optional[str] = Field(None, max_length=255)


# --------------------------------------------------------------------------
# Auth / users
# --------------------------------------------------------------------------
class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    role_label: str
    is_active: bool
    created_at: Optional[str] = None
    last_login_at: Optional[str] = None


class MeOut(UserOut):
    permissions: list[str]


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: MeOut


class UserCreateIn(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)
    role: str = Field(..., max_length=32)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or v.startswith("@") or v.endswith("@") or " " in v:
            raise ValueError("Enter a valid email address.")
        return v


class UserUpdateIn(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    role: Optional[str] = Field(None, max_length=32)
    is_active: Optional[bool] = None


class PasswordResetIn(BaseModel):
    new_password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=1, max_length=128)
