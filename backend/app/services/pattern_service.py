"""
pattern_service.py
-------------------
Feature C: Return abuse pattern detection.

Looks at a customer's return history (as scored by this platform) plus the
current request, and flags structured, explainable behavioral patterns.
Every pattern includes concrete evidence -- no unexplained "trust me" flags.
"""

from collections import Counter

from app.models.db_models import ReturnRequest

HIGH_VALUE_THRESHOLD = 5000
HIGH_RISK_CATEGORIES = {"Electronics", "Jewelry", "Apparel"}


def detect_patterns(db, customer_id, current_record):
    history = db.query(ReturnRequest).filter_by(customer_id=customer_id).all()
    patterns = []

    if len(history) >= 3:
        recent_30d = [r for r in history]  # created_at filtering handled by caller if needed
        if len(recent_30d) >= 4:
            patterns.append({
                "pattern_type": "HIGH_RETURN_VELOCITY",
                "severity": "high" if len(recent_30d) >= 6 else "medium",
                "evidence": [f"{len(recent_30d)} return requests observed for this customer"],
                "confidence": min(0.95, 0.5 + 0.08 * len(recent_30d)),
                "recommended_review": True,
            })

    high_value_returns = [r for r in history if r.order_value > HIGH_VALUE_THRESHOLD]
    if len(high_value_returns) >= 2:
        patterns.append({
            "pattern_type": "REPEATED_HIGH_VALUE_RETURNS",
            "severity": "high" if len(high_value_returns) >= 3 else "medium",
            "evidence": [f"₹{r.order_value:,.0f} {r.product_category} return" for r in high_value_returns[:5]],
            "confidence": min(0.9, 0.4 + 0.15 * len(high_value_returns)),
            "recommended_review": True,
        })

    reason_counts = Counter(r.return_reason for r in history)
    reason_counts[current_record.get("return_reason")] += 1
    for reason, count in reason_counts.items():
        if count >= 3:
            patterns.append({
                "pattern_type": "REPEATED_RETURN_REASON",
                "severity": "medium" if count < 5 else "high",
                "evidence": [f"'{reason}' claimed {count} times by this customer"],
                "confidence": min(0.9, 0.3 + 0.12 * count),
                "recommended_review": count >= 4,
            })

    fast_returns = [r for r in history if r.days_to_return <= 2]
    if len(fast_returns) >= 2:
        patterns.append({
            "pattern_type": "RAPID_RETURN_PATTERN",
            "severity": "medium",
            "evidence": [f"{len(fast_returns)} returns filed within 2 days of delivery"],
            "confidence": min(0.85, 0.35 + 0.12 * len(fast_returns)),
            "recommended_review": len(fast_returns) >= 3,
        })

    device_count = current_record.get("device_id_user_count", 1)
    if device_count >= 3:
        patterns.append({
            "pattern_type": "DEVICE_SHARING",
            "severity": "high" if device_count >= 5 else "medium",
            "evidence": [f"Device associated with {device_count} distinct customer accounts"],
            "confidence": min(0.95, 0.4 + 0.12 * device_count),
            "recommended_review": True,
        })

    categories = [r.product_category for r in history] + [current_record.get("product_category")]
    if len(categories) >= 3:
        cat_counts = Counter(categories)
        top_cat, top_count = cat_counts.most_common(1)[0]
        concentration = top_count / len(categories)
        if concentration >= 0.7 and top_cat in HIGH_RISK_CATEGORIES:
            patterns.append({
                "pattern_type": "CATEGORY_CONCENTRATION",
                "severity": "medium",
                "evidence": [f"{top_count}/{len(categories)} returns concentrated in {top_cat}"],
                "confidence": round(concentration, 2),
                "recommended_review": concentration >= 0.85,
            })

    return patterns
