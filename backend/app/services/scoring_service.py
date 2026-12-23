"""
scoring_service.py
-------------------
The central orchestrator. Every return-request scoring flow goes through
here: prepare features -> model score -> SHAP drivers + decomposition ->
deterministic decision + adaptive intervention -> LLM explanation ->
persist Customer/ReturnRequest/RiskAssessment/RiskDriver/ReviewCase ->
audit log.

This is the ONE place that decides "what happens" for a return request.
The API layer and the dashboard both call into this, so they can never
drift from each other.
"""

import uuid

from app.ml.feature_prep import prepare_row
from app.ml.explainability import top_shap_drivers, risk_decomposition, llm_explain
from app.risk.policy import legacy_decision, adaptive_intervention
from app.models.db_models import (
    Customer, ReturnRequest, RiskAssessment, RiskDriver, ReviewCase
)
from app.services.audit_service import log_event

# Cases above this legacy decision level start life in the HIGH_RISK queue
# rather than NEW; everything else starts as NEW / RESOLVED for approvals.
QUEUE_STATUS_BY_DECISION = {
    "APPROVE_RETURN": "RESOLVED",
    "REQUIRE_INSPECTION_PROOF": "NEW",
    "DISABLE_COD": "HIGH_RISK",
    "REJECT_RETURN": "HUMAN_REVIEW",
}


def score_return_request(record, loaded_model, db, actor="api", persist=True):
    """
    record: dict with the raw return-request fields (see schemas.ReturnRequestIn)
    loaded_model: app.ml.model_loader.LoadedModel instance
    db: SQLAlchemy session (ignored if persist=False, e.g. for the What-If simulator)
    """
    row = prepare_row(record, loaded_model.feature_columns)
    prob = float(loaded_model.model.predict_proba(row)[0, 1])
    risk_score = round(prob * 100, 1)

    drivers, contributions, columns = top_shap_drivers(loaded_model.explainer, row, k=5)
    decomposition = risk_decomposition(risk_score, contributions, columns)

    decision, needs_confirm = legacy_decision(prob, loaded_model.flag_threshold)
    intervention = adaptive_intervention(prob, loaded_model.flag_threshold, record, drivers)

    explanation = llm_explain(risk_score, decision, drivers[:3], record)

    result = {
        "risk_score": risk_score,
        "decision": decision,
        "requires_human_confirmation": needs_confirm,
        "intervention": intervention,
        "risk_decomposition": decomposition,
        "top_risk_drivers": drivers,
        "human_readable_reason": explanation["human_readable_reason"],
        "suggested_merchant_action": explanation["suggested_merchant_action"],
        "explanation_source": explanation["explanation_source"],
        "model_version": loaded_model.version,
        "threshold_used": loaded_model.flag_threshold,
    }

    if not persist:
        return result

    return_id = record.get("return_id") or f"RTN-{uuid.uuid4().hex[:10]}"
    order_id = record.get("order_id") or f"ORD-{uuid.uuid4().hex[:10]}"
    customer_id = record.get("customer_id") or f"CUST-{uuid.uuid4().hex[:8]}"

    customer = db.query(Customer).filter_by(customer_id=customer_id).first()
    if not customer:
        customer = Customer(
            customer_id=customer_id,
            customer_name=record.get("customer_name", "Unknown"),
            account_age_days=record["account_age_days"],
            city_tier=record["city_tier"],
            city=record["city"],
            pincode=record["pincode"],
            device_id=record.get("device_id", f"DEV-{uuid.uuid4().hex[:8]}"),
            cod_bias=record.get("cod_to_prepaid_ratio", 0.0),
        )
        db.add(customer)

    rr = ReturnRequest(
        return_id=return_id,
        order_id=order_id,
        customer_id=customer_id,
        product_category=record["product_category"],
        order_value=record["order_value"],
        payment_mode=record["payment_mode"],
        days_to_return=record["days_to_return"],
        return_reason=record["return_reason"],
        return_ratio_30d=record["return_ratio_30d"],
        cod_to_prepaid_ratio=record["cod_to_prepaid_ratio"],
        device_id_user_count=record["device_id_user_count"],
        category_risk_score=record["category_risk_score"],
        zip_code_fraud_rate=record["zip_code_fraud_rate"],
        order_date=str(record.get("order_date", "")),
        return_request_date=str(record.get("return_request_date", "")),
        actual_label=record.get("actual_label"),
    )
    db.add(rr)
    db.flush()

    assessment = RiskAssessment(
        return_id=return_id,
        risk_score=risk_score,
        decision=decision,
        requires_human_confirmation=needs_confirm,
        behavioral_contribution=decomposition["behavioral"],
        transaction_contribution=decomposition["transaction"],
        network_contribution=decomposition["network"],
        product_contribution=decomposition["product"],
        human_readable_reason=explanation["human_readable_reason"],
        suggested_merchant_action=explanation["suggested_merchant_action"],
        explanation_source=explanation["explanation_source"],
        model_version=loaded_model.version,
        threshold_used=loaded_model.flag_threshold,
    )
    db.add(assessment)
    db.flush()

    for d in drivers:
        db.add(RiskDriver(
            assessment_id=assessment.id,
            feature=d["feature"],
            value=str(d["value"]),
            shap_contribution=d["shap_contribution"],
            category=d["category"],
        ))

    case_id = f"CASE-{uuid.uuid4().hex[:10]}"
    status = QUEUE_STATUS_BY_DECISION.get(decision, "NEW")
    case = ReviewCase(case_id=case_id, return_id=return_id, status=status)
    db.add(case)
    db.commit()

    log_event(db, actor=actor, event_type="MODEL_SCORED", case_id=case_id, metadata={
        "return_id": return_id, "risk_score": risk_score, "decision": decision,
        "intervention": intervention["intervention"], "explanation_source": explanation["explanation_source"],
    })
    log_event(db, actor="system", event_type="CASE_CREATED", case_id=case_id, metadata={"status": status})

    result["return_id"] = return_id
    result["customer_id"] = customer_id
    result["case_id"] = case_id
    result["case_status"] = status
    return result
