"""
case_service.py
----------------
Feature J: Return Operations Queue (list_cases)
Feature K: Human-in-the-loop review (submit_review_decision, submit_feedback)
Feature P: Case Investigation View (get_case_detail)
"""

import uuid

from app.models.db_models import (
    ReviewCase, ReturnRequest, RiskAssessment, RiskDriver, Customer,
    ReviewDecision, Feedback, User,
)
from app.risk.policy import adaptive_intervention
from app.auth.permissions import has_permission
from app.services.audit_service import log_event
from app.services import trust_service, network_service, pattern_service

VALID_REVIEWER_DECISIONS = {
    "APPROVE", "APPROVE_WITH_INSPECTION", "REQUEST_MORE_EVIDENCE",
    "REJECT", "MARK_LEGITIMATE", "MARK_CONFIRMED_ABUSE",
}
VALID_OUTCOMES = {"LEGITIMATE", "CONFIRMED_ABUSE", "UNCERTAIN"}

# Reviewer decisions that resolve a case outright
RESOLVING_DECISIONS = {"APPROVE", "APPROVE_WITH_INSPECTION", "REJECT", "MARK_LEGITIMATE", "MARK_CONFIRMED_ABUSE"}


def list_cases(db, status=None, limit=50):
    q = db.query(ReviewCase, ReturnRequest, RiskAssessment).join(
        ReturnRequest, ReviewCase.return_id == ReturnRequest.return_id
    ).join(
        RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id
    )
    if status:
        q = q.filter(ReviewCase.status == status.upper())
    q = q.order_by(ReviewCase.created_at.desc()).limit(limit)

    out = []
    for case, rr, assessment in q.all():
        out.append({
            "case_id": case.case_id,
            "customer_id": rr.customer_id,
            "order_id": rr.order_id,
            "return_id": rr.return_id,
            "risk_score": assessment.risk_score,
            "decision": assessment.decision,
            "reason": assessment.human_readable_reason,
            "status": case.status,
            "timestamp": case.created_at.isoformat(),
            "product_category": rr.product_category,
            "order_value": rr.order_value,
            "assigned_reviewer": case.assigned_reviewer,
        })
    return out


def get_case_detail(db, case_id):
    case = db.query(ReviewCase).filter_by(case_id=case_id).first()
    if not case:
        return None

    rr = db.query(ReturnRequest).filter_by(return_id=case.return_id).first()
    assessment = (
        db.query(RiskAssessment)
        .filter_by(return_id=case.return_id)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )
    drivers = db.query(RiskDriver).filter_by(assessment_id=assessment.id).all() if assessment else []
    customer = db.query(Customer).filter_by(customer_id=rr.customer_id).first()
    decisions = db.query(ReviewDecision).filter_by(case_id=case_id).order_by(ReviewDecision.decided_at.asc()).all()
    feedback = db.query(Feedback).filter_by(case_id=case_id).first()

    current_record = {
        "return_reason": rr.return_reason,
        "device_id_user_count": rr.device_id_user_count,
        "product_category": rr.product_category,
    }

    intervention = None
    if assessment is not None:
        intervention = adaptive_intervention(
            assessment.risk_score / 100.0,
            assessment.threshold_used,
            {"product_category": rr.product_category, "payment_mode": rr.payment_mode},
            [{"feature": d.feature} for d in drivers],
        )

    return {
        "case_summary": {
            "case_id": case.case_id,
            "customer_id": rr.customer_id,
            "order_id": rr.order_id,
            "return_id": rr.return_id,
            "product_category": rr.product_category,
            "return_reason": rr.return_reason,
            "order_value": rr.order_value,
            "status": case.status,
            "assigned_reviewer": case.assigned_reviewer,
            "created_at": case.created_at.isoformat(),
        },
        "risk": {
            "overall_score": assessment.risk_score if assessment else None,
            "decision": assessment.decision if assessment else None,
            "requires_human_confirmation": assessment.requires_human_confirmation if assessment else None,
            "decomposition": {
                "behavioral": assessment.behavioral_contribution,
                "transaction": assessment.transaction_contribution,
                "network": assessment.network_contribution,
                "product": assessment.product_contribution,
            } if assessment else None,
        },
        "shap_drivers": [
            {"feature": d.feature, "value": d.value, "shap_contribution": d.shap_contribution, "category": d.category}
            for d in drivers
        ],
        "customer_timeline": trust_service.get_timeline(db, rr.customer_id),
        "related_accounts": network_service.get_related_accounts(db, rr.customer_id),
        "patterns": pattern_service.detect_patterns(db, rr.customer_id, current_record),
        "model_info": {
            "model_version": assessment.model_version if assessment else None,
            "threshold": assessment.threshold_used if assessment else None,
        },
        "intervention": intervention,
        "recommended_action": {
            "reason": assessment.human_readable_reason if assessment else None,
            "suggested_merchant_action": assessment.suggested_merchant_action if assessment else None,
            "explanation_source": assessment.explanation_source if assessment else None,
        },
        "human_decisions": [
            {
                "reviewer": d.reviewer,
                "decision": d.reviewer_decision,
                "notes": d.reviewer_notes,
                "model_score_at_review": d.model_score_at_review,
                "decided_at": d.decided_at.isoformat(),
            }
            for d in decisions
        ],
        "feedback": {
            "actual_outcome": feedback.actual_outcome,
            "recorded_at": feedback.recorded_at.isoformat(),
        } if feedback else None,
    }


def submit_review_decision(db, case_id, reviewer_decision, reviewer_notes=None, reviewer="demo_reviewer", actor=None):
    if reviewer_decision not in VALID_REVIEWER_DECISIONS:
        raise ValueError(f"invalid reviewer_decision: {reviewer_decision}")

    case = db.query(ReviewCase).filter_by(case_id=case_id).first()
    if not case:
        raise LookupError(f"case not found: {case_id}")

    assessment = (
        db.query(RiskAssessment)
        .filter_by(return_id=case.return_id)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )

    decision = ReviewDecision(
        case_id=case_id,
        reviewer=reviewer,
        reviewer_decision=reviewer_decision,
        reviewer_notes=reviewer_notes,
        model_score_at_review=assessment.risk_score if assessment else None,
        model_recommendation_at_review=assessment.decision if assessment else None,
    )
    db.add(decision)

    if reviewer_decision == "REQUEST_MORE_EVIDENCE":
        case.status = "HUMAN_REVIEW"
    elif reviewer_decision in RESOLVING_DECISIONS:
        case.status = "RESOLVED"
    db.add(case)
    db.commit()

    log_event(db, actor=actor or "reviewer", event_type="REVIEWER_DECISION", case_id=case_id, metadata={
        "reviewer_decision": reviewer_decision, "notes": reviewer_notes,
        "new_status": case.status,
        "model_score_at_review": assessment.risk_score if assessment else None,
    })

    return {"case_id": case_id, "new_status": case.status, "reviewer_decision": reviewer_decision}


def submit_feedback(db, case_id, actual_outcome, actor=None):
    if actual_outcome not in VALID_OUTCOMES:
        raise ValueError(f"invalid actual_outcome: {actual_outcome}")

    case = db.query(ReviewCase).filter_by(case_id=case_id).first()
    if not case:
        raise LookupError(f"case not found: {case_id}")

    existing = db.query(Feedback).filter_by(case_id=case_id).first()
    if existing:
        existing.actual_outcome = actual_outcome
    else:
        db.add(Feedback(case_id=case_id, actual_outcome=actual_outcome))
    db.commit()

    log_event(db, actor=actor or "reviewer", event_type="FEEDBACK_RECORDED", case_id=case_id, metadata={
        "actual_outcome": actual_outcome,
    })

    return {"case_id": case_id, "actual_outcome": actual_outcome}


class CaseAlreadyResolved(ValueError):
    pass


class InvalidAssignee(ValueError):
    pass


def assign_case(db, case_id, acting_user, assignee_email=None):
    """Claim a case (default) or, for admins, assign it to another active user
    who is allowed to review. Resolved cases cannot be re-assigned."""
    case = db.query(ReviewCase).filter_by(case_id=case_id).first()
    if not case:
        raise LookupError(f"case not found: {case_id}")
    if case.status == "RESOLVED":
        raise CaseAlreadyResolved("This case is already resolved.")

    target = acting_user
    if assignee_email and assignee_email.strip().lower() != acting_user.email:
        if not has_permission(acting_user.role, "users:manage"):
            raise InvalidAssignee("Only administrators can assign a case to someone else.")
        target = db.query(User).filter(User.email == assignee_email.strip().lower()).first()
        if target is None or not target.is_active:
            raise InvalidAssignee("Assignee must be an existing, active user.")
        if not has_permission(target.role, "review:decide"):
            raise InvalidAssignee("Assignee's role cannot review cases.")

    previous = case.assigned_reviewer
    case.assigned_reviewer = target.email
    db.add(case)
    db.commit()

    log_event(db, actor=acting_user.email, event_type="CASE_ASSIGNED", case_id=case_id, metadata={
        "assigned_to": target.email, "previous": previous,
    })
    return {"case_id": case_id, "assigned_reviewer": target.email, "status": case.status}
