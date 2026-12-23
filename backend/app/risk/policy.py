"""
policy.py
---------
THE SAFETY-CRITICAL MODULE. Everything downstream (LLM explanation,
dashboard, API) reads the decision from here -- nothing upstream of this
module (SHAP, LLM) is allowed to determine it.

Two outputs, both deterministic and score-driven:
  1. `decision`      -- the original 4-value set from the v1 pipeline,
                         kept for backward compatibility.
  2. `intervention`   -- the richer 8-value Adaptive Intervention Engine
                         (Feature G), with reason, triggering signals,
                         estimated friction/protection, and whether human
                         approval is required.

No intervention here is a permanent account action (no bans, no
blacklisting). Every intervention is scoped to this single return request.
"""

# --- Legacy 4-value decision (kept for backward compatibility) -------------
LEGACY_BANDS = [
    # (upper_bound_exclusive, decision, requires_human_confirmation)
    (None, "APPROVE_RETURN", False),        # < flag_threshold, filled in at runtime
    (0.5, "REQUIRE_INSPECTION_PROOF", False),
    (0.75, "DISABLE_COD", True),
    (1.01, "REJECT_RETURN", True),
]

# --- Adaptive Intervention Engine (Feature G) -------------------------------
INTERVENTIONS = [
    "NORMAL_RETURN",
    "REQUEST_PHOTO_PROOF",
    "REQUEST_UNBOXING_VIDEO",
    "INSPECTION_REQUIRED",
    "DELAY_REFUND_PENDING_INSPECTION",
    "HUMAN_REVIEW",
    "PREPAID_ONLY_FOR_FUTURE_ORDER",
    "ESCALATE_CASE",
]

FRICTION_LEVEL = {
    "NORMAL_RETURN": "none",
    "REQUEST_PHOTO_PROOF": "low",
    "REQUEST_UNBOXING_VIDEO": "low",
    "INSPECTION_REQUIRED": "medium",
    "DELAY_REFUND_PENDING_INSPECTION": "medium",
    "HUMAN_REVIEW": "high",
    "PREPAID_ONLY_FOR_FUTURE_ORDER": "medium",
    "ESCALATE_CASE": "high",
}

PROTECTION_LEVEL = {
    "NORMAL_RETURN": "none",
    "REQUEST_PHOTO_PROOF": "low",
    "REQUEST_UNBOXING_VIDEO": "medium",
    "INSPECTION_REQUIRED": "medium",
    "DELAY_REFUND_PENDING_INSPECTION": "medium",
    "HUMAN_REVIEW": "high",
    "PREPAID_ONLY_FOR_FUTURE_ORDER": "medium",
    "ESCALATE_CASE": "high",
}

HIGH_VALUE_CATEGORIES = {"Electronics", "Jewelry"}


def get_legacy_bands(flag_threshold):
    bands = list(LEGACY_BANDS)
    bands[0] = (flag_threshold, "APPROVE_RETURN", False)
    return bands


def legacy_decision(score, flag_threshold):
    bands = get_legacy_bands(flag_threshold)
    for upper, decision, needs_confirm in bands:
        if score < upper:
            return decision, needs_confirm
    return "REJECT_RETURN", True


def adaptive_intervention(score, flag_threshold, record, drivers):
    """
    Maps score + context to one of the 8 interventions. Bands are anchored
    to the same validation-tuned flag_threshold used by the legacy decision,
    so the two stay consistent with each other.
    """
    category = record.get("product_category", "")
    is_high_value_category = category in HIGH_VALUE_CATEGORIES
    triggering_signals = [d["feature"] for d in drivers]

    if score < flag_threshold:
        intervention = "NORMAL_RETURN"
        reason = "Risk score below the validation-tuned threshold; no unusual signals detected."
    elif score < flag_threshold + 0.20:
        intervention = "REQUEST_UNBOXING_VIDEO" if is_high_value_category else "REQUEST_PHOTO_PROOF"
        reason = f"Mild risk signal ({', '.join(triggering_signals[:2])}); a low-friction proof step resolves most legitimate cases."
    elif score < 0.5:
        intervention = "INSPECTION_REQUIRED"
        reason = f"Moderate risk from {', '.join(triggering_signals[:2])}; physical inspection needed before refund."
    elif score < 0.65:
        intervention = "DELAY_REFUND_PENDING_INSPECTION"
        reason = f"Elevated risk ({', '.join(triggering_signals[:2])}); refund held until inspection clears."
    elif score < 0.8:
        intervention = "HUMAN_REVIEW"
        reason = f"High risk ({', '.join(triggering_signals[:2])}); a reviewer should confirm before any action."
    else:
        intervention = "ESCALATE_CASE"
        reason = f"Critical risk ({', '.join(triggering_signals[:2])}); escalate for full investigation."

    requires_human = intervention in {"HUMAN_REVIEW", "ESCALATE_CASE", "DELAY_REFUND_PENDING_INSPECTION"}

    secondary = None
    if intervention in {"HUMAN_REVIEW", "ESCALATE_CASE"} and record.get("payment_mode") == "COD":
        secondary = "PREPAID_ONLY_FOR_FUTURE_ORDER"

    return {
        "intervention": intervention,
        "secondary_recommendation": secondary,
        "reason": reason,
        "triggering_signals": triggering_signals,
        "estimated_customer_friction": FRICTION_LEVEL[intervention],
        "estimated_merchant_protection": PROTECTION_LEVEL[intervention],
        "requires_human_approval": requires_human,
    }
