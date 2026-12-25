"""
db_models.py
------------
SQLAlchemy ORM entities. Kept intentionally flat -- a single-node database,
not a distributed system, per the project's own "don't overengineer" rule.
Runs on PostgreSQL (production-style, schema managed by Alembic) and on
SQLite (quick local runs and tests).

Entities: customers, return_requests, risk_assessments, risk_drivers,
review_cases, review_decisions, feedback, audit_logs, model_versions,
policy_configs, users.
"""

import datetime as dt

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String, primary_key=True)
    # Name is stored only for demo readability. In a real deployment this
    # would be hashed/pseudonymized -- see docs/PRIVACY.md.
    customer_name = Column(String)
    account_age_days = Column(Integer)
    city_tier = Column(String)
    city = Column(String)
    pincode = Column(String)
    device_id = Column(String)
    cod_bias = Column(Float, default=0.0)
    created_at = Column(DateTime, default=now)

    returns = relationship("ReturnRequest", back_populates="customer")


class ReturnRequest(Base):
    __tablename__ = "return_requests"

    return_id = Column(String, primary_key=True)
    order_id = Column(String)
    customer_id = Column(String, ForeignKey("customers.customer_id"), index=True)
    product_category = Column(String)
    order_value = Column(Float)
    payment_mode = Column(String)
    days_to_return = Column(Integer)
    return_reason = Column(String)
    return_ratio_30d = Column(Float)
    cod_to_prepaid_ratio = Column(Float)
    device_id_user_count = Column(Integer)
    category_risk_score = Column(Float)
    zip_code_fraud_rate = Column(Float)
    order_date = Column(String)
    return_request_date = Column(String)
    actual_label = Column(Integer, nullable=True)  # ground truth, synthetic data only
    created_at = Column(DateTime, default=now)

    customer = relationship("Customer", back_populates="returns")
    assessments = relationship("RiskAssessment", back_populates="return_request")
    case = relationship("ReviewCase", back_populates="return_request", uselist=False)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    return_id = Column(String, ForeignKey("return_requests.return_id"), index=True)
    risk_score = Column(Float)          # 0-100
    decision = Column(String)           # APPROVE_RETURN / REQUIRE_INSPECTION_PROOF / ...
    requires_human_confirmation = Column(Boolean)
    behavioral_contribution = Column(Float, default=0.0)
    transaction_contribution = Column(Float, default=0.0)
    network_contribution = Column(Float, default=0.0)
    product_contribution = Column(Float, default=0.0)
    human_readable_reason = Column(Text)
    suggested_merchant_action = Column(Text)
    explanation_source = Column(String)  # "llm" | "fallback_template"
    model_version = Column(String)
    threshold_used = Column(Float)
    created_at = Column(DateTime, default=now)

    return_request = relationship("ReturnRequest", back_populates="assessments")
    drivers = relationship("RiskDriver", back_populates="assessment")


class RiskDriver(Base):
    __tablename__ = "risk_drivers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    assessment_id = Column(Integer, ForeignKey("risk_assessments.id"), index=True)
    feature = Column(String)
    value = Column(String)
    shap_contribution = Column(Float)
    category = Column(String)  # behavioral / transaction / network / product

    assessment = relationship("RiskAssessment", back_populates="drivers")


class ReviewCase(Base):
    __tablename__ = "review_cases"

    case_id = Column(String, primary_key=True)
    return_id = Column(String, ForeignKey("return_requests.return_id"), index=True)
    status = Column(String, default="NEW", index=True)  # NEW / HIGH_RISK / HUMAN_REVIEW / RESOLVED
    assigned_reviewer = Column(String, nullable=True)
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now, onupdate=now)

    return_request = relationship("ReturnRequest", back_populates="case")
    decisions = relationship("ReviewDecision", back_populates="case")
    feedback = relationship("Feedback", back_populates="case", uselist=False)


class ReviewDecision(Base):
    __tablename__ = "review_decisions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String, ForeignKey("review_cases.case_id"), index=True)
    reviewer = Column(String, default="demo_reviewer")
    reviewer_decision = Column(String)  # APPROVE / APPROVE_WITH_INSPECTION / REQUEST_MORE_EVIDENCE / REJECT / MARK_LEGITIMATE / MARK_CONFIRMED_ABUSE
    reviewer_notes = Column(Text, nullable=True)
    model_score_at_review = Column(Float)
    model_recommendation_at_review = Column(String)
    decided_at = Column(DateTime, default=now)

    case = relationship("ReviewCase", back_populates="decisions")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String, ForeignKey("review_cases.case_id"), index=True)
    actual_outcome = Column(String)  # LEGITIMATE / CONFIRMED_ABUSE / UNCERTAIN
    recorded_at = Column(DateTime, default=now)

    case = relationship("ReviewCase", back_populates="feedback")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=now, index=True)
    actor = Column(String, index=True)          # user email, or "system"
    event_type = Column(String, index=True)     # CASE_CREATED / MODEL_SCORED / REVIEWER_DECISION / LOGIN_SUCCESS / ...
    case_id = Column(String, nullable=True, index=True)
    event_metadata = Column(Text, nullable=True)  # JSON-encoded string


class ModelVersionRecord(Base):
    __tablename__ = "model_versions"

    version = Column(String, primary_key=True)
    training_date = Column(String)
    dataset_version = Column(String)
    feature_schema_version = Column(String)
    threshold = Column(Float)
    metrics_json = Column(Text)
    registered_at = Column(DateTime, default=now)


class PolicyConfig(Base):
    __tablename__ = "policy_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    threshold = Column(Float)
    customer_ltv_loss = Column(Float)
    manual_review_cost = Column(Float)
    updated_at = Column(DateTime, default=now)
    updated_by = Column(String, default="system")


# ---------------------------------------------------------------------------
# Authentication / authorization
# ---------------------------------------------------------------------------
ROLE_ADMIN = "ADMIN"
ROLE_ANALYST = "RISK_ANALYST"
ROLE_REVIEWER = "REVIEWER"
ALL_ROLES = (ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default=ROLE_REVIEWER)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=now)
    last_login_at = Column(DateTime, nullable=True)
