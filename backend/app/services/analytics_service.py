"""
analytics_service.py
---------------------
Feature 23 (Executive Dashboard metrics) and Feature L (model predictions
vs. human outcomes, from actual recorded feedback -- not fabricated).
"""

import json

from app.config import METRICS_SUMMARY_PATH
from app.models.db_models import ReviewCase, RiskAssessment, ReturnRequest, ReviewDecision, Feedback


def get_overview(db):
    total_cases = db.query(ReviewCase).count()
    high_risk = db.query(ReviewCase).filter(ReviewCase.status == "HIGH_RISK").count()
    human_review = db.query(ReviewCase).filter(ReviewCase.status == "HUMAN_REVIEW").count()
    new_backlog = db.query(ReviewCase).filter(ReviewCase.status == "NEW").count()

    confirmed_abuse = db.query(Feedback).filter(Feedback.actual_outcome == "CONFIRMED_ABUSE").count()
    false_positive_reviews = db.query(ReviewDecision).filter(
        ReviewDecision.reviewer_decision == "MARK_LEGITIMATE"
    ).count()

    assessments = db.query(RiskAssessment).all()
    avg_risk_score = round(sum(a.risk_score for a in assessments) / len(assessments), 1) if assessments else 0.0

    returns_with_values = db.query(ReturnRequest).all()
    confirmed_abuse_cases = (
        db.query(Feedback, ReviewCase, ReturnRequest)
        .join(ReviewCase, Feedback.case_id == ReviewCase.case_id)
        .join(ReturnRequest, ReviewCase.return_id == ReturnRequest.return_id)
        .filter(Feedback.actual_outcome == "CONFIRMED_ABUSE")
        .all()
    )
    potential_loss_prevented = round(sum(rr.order_value for _, _, rr in confirmed_abuse_cases), 2)

    reviewed_total = db.query(ReviewDecision).count()
    false_positive_rate = round(false_positive_reviews / reviewed_total, 3) if reviewed_total else None

    return {
        "total_return_requests": total_cases,
        "high_risk_returns": high_risk,
        "returns_requiring_review": human_review,
        "review_backlog": new_backlog + human_review,
        "confirmed_abuse_count": confirmed_abuse,
        "potential_loss_prevented_live": potential_loss_prevented,
        "false_positive_rate_live": false_positive_rate,
        "false_positive_rate_note": (
            "Based on reviewer decisions recorded so far in this session -- "
            "with very few reviews, this is directional, not a stable estimate."
        ),
        "average_risk_score": avg_risk_score,
        "note": "These are LIVE figures from cases scored in this running session, "
                "separate from the officially reported held-out test metrics below.",
        "official_held_out_metrics": json.loads(METRICS_SUMMARY_PATH.read_text()) if METRICS_SUMMARY_PATH.exists() else {},
    }


def get_model_vs_human(db):
    rows = (
        db.query(Feedback, ReviewCase, RiskAssessment)
        .join(ReviewCase, Feedback.case_id == ReviewCase.case_id)
        .join(RiskAssessment, RiskAssessment.return_id == ReviewCase.return_id)
        .all()
    )

    if not rows:
        return {
            "n_reviewed": 0,
            "note": "No feedback recorded yet. Score and review some cases, then record an outcome "
                    "via POST /api/review/{case_id}/feedback to populate this.",
        }

    tp = fp = fn = tn = 0
    for feedback, case, assessment in rows:
        model_flagged = assessment.decision != "APPROVE_RETURN"
        actually_abuse = feedback.actual_outcome == "CONFIRMED_ABUSE"
        if model_flagged and actually_abuse:
            tp += 1
        elif model_flagged and not actually_abuse:
            fp += 1
        elif not model_flagged and actually_abuse:
            fn += 1
        else:
            tn += 1

    n = tp + fp + fn + tn
    precision = round(tp / (tp + fp), 3) if (tp + fp) else None
    recall = round(tp / (tp + fn), 3) if (tp + fn) else None

    return {
        "n_reviewed": n,
        "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        "precision": precision,
        "recall": recall,
        "caveat": (
            f"Based on only {n} human-reviewed case(s) in this demo session. "
            "Far too small a sample to be statistically meaningful -- shown for "
            "workflow demonstration, not as a validated accuracy claim."
        ) if n < 30 else "Sample size is reasonable but still session-local, not a formal validation run.",
    }
