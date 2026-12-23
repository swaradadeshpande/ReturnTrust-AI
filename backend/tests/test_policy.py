"""
Unit tests for app/risk/policy.py -- the safety-critical deterministic
decision module. These tests don't touch the model or the DB at all.
"""

from app.risk.policy import legacy_decision, adaptive_intervention


def test_legacy_decision_bands_are_monotonic():
    threshold = 0.12
    low, low_confirm = legacy_decision(0.05, threshold)
    mid, mid_confirm = legacy_decision(0.4, threshold)
    high, high_confirm = legacy_decision(0.6, threshold)
    crit, crit_confirm = legacy_decision(0.9, threshold)

    assert low == "APPROVE_RETURN" and not low_confirm
    assert mid == "REQUIRE_INSPECTION_PROOF" and not mid_confirm
    assert high == "DISABLE_COD" and high_confirm
    assert crit == "REJECT_RETURN" and crit_confirm


def test_legacy_decision_at_threshold_boundary():
    threshold = 0.12
    decision, _ = legacy_decision(threshold, threshold)  # exactly at threshold -> not < threshold
    assert decision != "APPROVE_RETURN"

    decision2, _ = legacy_decision(threshold - 0.001, threshold)
    assert decision2 == "APPROVE_RETURN"


def test_adaptive_intervention_low_score_is_normal():
    record = {"product_category": "Home", "payment_mode": "UPI"}
    drivers = [{"feature": "return ratio", "value": 0.1}]
    result = adaptive_intervention(0.02, 0.12, record, drivers)
    assert result["intervention"] == "NORMAL_RETURN"
    assert result["requires_human_approval"] is False
    assert result["estimated_customer_friction"] == "none"


def test_adaptive_intervention_critical_score_escalates_and_requires_human():
    record = {"product_category": "Electronics", "payment_mode": "COD"}
    drivers = [{"feature": "device sharing", "value": 5}]
    result = adaptive_intervention(0.9, 0.12, record, drivers)
    assert result["intervention"] == "ESCALATE_CASE"
    assert result["requires_human_approval"] is True
    # COD + escalation should suggest prepaid-only for future orders
    assert result["secondary_recommendation"] == "PREPAID_ONLY_FOR_FUTURE_ORDER"


def test_adaptive_intervention_never_produces_permanent_ban():
    from app.risk.policy import INTERVENTIONS
    banned_words = {"ban", "blacklist", "permanent", "delete", "terminate"}
    for intervention in INTERVENTIONS:
        lowered = intervention.lower()
        assert not any(w in lowered for w in banned_words), f"{intervention} looks like a permanent action"


def test_high_value_category_gets_unboxing_video_not_generic_photo():
    record = {"product_category": "Electronics", "payment_mode": "UPI"}
    drivers = [{"feature": "return ratio", "value": 0.3}]
    result = adaptive_intervention(0.15, 0.12, record, drivers)
    assert result["intervention"] == "REQUEST_UNBOXING_VIDEO"
