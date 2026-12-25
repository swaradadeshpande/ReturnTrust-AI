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


# ---------------------------------------------------------------------------
# Dashboard aggregates (real data from the DB -- nothing fabricated)
# ---------------------------------------------------------------------------
HIGH_RISK_SCORE = 50.0


def get_dashboard(db, days: int = 30):
    """Chart-ready aggregates for the main dashboard."""
    import datetime as dt
    from collections import Counter, defaultdict

    cutoff = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=days)

    rows = (
        db.query(RiskAssessment.risk_score, RiskAssessment.decision, ReturnRequest.created_at,
                 ReturnRequest.product_category, ReturnRequest.payment_mode, ReturnRequest.order_value)
        .join(ReturnRequest, ReturnRequest.return_id == RiskAssessment.return_id)
        .all()
    )

    decision_distribution = Counter(r.decision for r in rows)

    bins = [0] * 10
    for r in rows:
        bins[min(int(r.risk_score // 10), 9)] += 1
    risk_histogram = [{"bin": f"{i * 10}-{(i + 1) * 10}", "count": bins[i]} for i in range(10)]

    by_day = defaultdict(lambda: {"total": 0, "high_risk": 0})
    for r in rows:
        if r.created_at >= cutoff:
            key = r.created_at.date().isoformat()
            by_day[key]["total"] += 1
            if r.risk_score >= HIGH_RISK_SCORE:
                by_day[key]["high_risk"] += 1
    volume_by_day = [{"date": d, **v} for d, v in sorted(by_day.items())]

    cat = defaultdict(lambda: {"count": 0, "score_sum": 0.0, "high_risk": 0, "value": 0.0})
    for r in rows:
        c = cat[r.product_category]
        c["count"] += 1
        c["score_sum"] += r.risk_score
        c["value"] += r.order_value or 0
        if r.risk_score >= HIGH_RISK_SCORE:
            c["high_risk"] += 1
    category_breakdown = sorted(
        [{"category": k, "count": v["count"], "avg_risk_score": round(v["score_sum"] / v["count"], 1),
          "high_risk_count": v["high_risk"], "total_value": round(v["value"], 2)} for k, v in cat.items()],
        key=lambda x: x["avg_risk_score"], reverse=True,
    )

    pay = defaultdict(lambda: {"count": 0, "score_sum": 0.0})
    for r in rows:
        pay[r.payment_mode]["count"] += 1
        pay[r.payment_mode]["score_sum"] += r.risk_score
    payment_breakdown = [{"payment_mode": k, "count": v["count"], "avg_risk_score": round(v["score_sum"] / v["count"], 1)}
                         for k, v in sorted(pay.items())]

    case_status = Counter(s for (s,) in db.query(ReviewCase.status).all())

    top = (
        db.query(ReviewCase, ReturnRequest, RiskAssessment)
        .join(ReturnRequest, ReviewCase.return_id == ReturnRequest.return_id)
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .filter(ReviewCase.status != "RESOLVED")
        .order_by(RiskAssessment.risk_score.desc())
        .limit(5)
        .all()
    )
    top_open_cases = [{
        "case_id": c.case_id, "customer_id": rr.customer_id, "risk_score": a.risk_score, "decision": a.decision,
        "status": c.status, "order_value": rr.order_value, "product_category": rr.product_category,
        "assigned_reviewer": c.assigned_reviewer,
    } for c, rr, a in top]

    return {
        "window_days": days,
        "total_scored": len(rows),
        "decision_distribution": [{"decision": k, "count": v} for k, v in decision_distribution.items()],
        "risk_histogram": risk_histogram,
        "volume_by_day": volume_by_day,
        "category_breakdown": category_breakdown,
        "payment_breakdown": payment_breakdown,
        "case_status_counts": [{"status": k, "count": v} for k, v in case_status.items()],
        "top_open_cases": top_open_cases,
    }
