# API Reference

Base URL: `http://localhost:8000`. Interactive docs at `/docs` (Swagger UI) once the server is running.

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Liveness check, current model version + threshold |
| `/api/returns/score` | POST | Score one return request; persists Customer, ReturnRequest, RiskAssessment, RiskDriver rows and creates a ReviewCase |
| `/api/returns` | GET | List recently scored returns |
| `/api/returns/{return_id}` | GET | Get one return request + its latest assessment |
| `/api/customers/{customer_id}` | GET | Aggregated trust profile (Feature A) |
| `/api/customers/{customer_id}/timeline` | GET | Return risk timeline (Feature B) |
| `/api/cases` | GET | Return Operations Queue; filter with `?status=NEW\|HIGH_RISK\|HUMAN_REVIEW\|RESOLVED` |
| `/api/cases/{case_id}` | GET | Full case investigation bundle (Feature P): risk decomposition, SHAP drivers, customer timeline, related accounts, patterns, human decisions |
| `/api/review/{case_id}` | POST | Submit a reviewer decision (Feature K) |
| `/api/review/{case_id}/feedback` | POST | Record the actual outcome for continuous-learning analytics (Feature L) |
| `/api/analytics/overview` | GET | Executive dashboard metrics, live session + official held-out numbers |
| `/api/analytics/financial` | GET | Official reported metrics (no params) or threshold-sensitivity on the same held-out test set (`?threshold=0.3`) |
| `/api/analytics/model` | GET | Calibration report (Brier score, calibration curve) + model-vs-human-outcome comparison |
| `/api/analytics/monitoring` | GET | PSI-based drift report, live vs. training distribution |
| `/api/patterns/{customer_id}` | GET | Behavioral pattern detection (Feature C) |
| `/api/network` | GET | All coordinated-return clusters detected so far (Feature D) |
| `/api/network/{customer_id}` | GET | Related accounts for one customer |
| `/api/simulator/policy` | GET | Financial policy simulator (Feature H); query params `threshold`, `customer_ltv_loss`, `manual_review_cost` |
| `/api/simulator/whatif` | POST | Score a hypothetical return without persisting anything (Feature I) |
| `/api/model/info` | GET | Model version metadata (Feature R) |
| `/api/audit` | GET | Audit log, most recent first; `?limit=N` |

## Request/response examples

### POST /api/returns/score

```json
{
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
  "zip_code_fraud_rate": 0.41
}
```

Response (abbreviated):

```json
{
  "risk_score": 78.3,
  "decision": "DISABLE_COD",
  "requires_human_confirmation": true,
  "intervention": {
    "intervention": "HUMAN_REVIEW",
    "secondary_recommendation": "PREPAID_ONLY_FOR_FUTURE_ORDER",
    "reason": "High risk (device sharing, return ratio); a reviewer should confirm before any action.",
    "estimated_customer_friction": "high",
    "estimated_merchant_protection": "high",
    "requires_human_approval": true
  },
  "risk_decomposition": {"behavioral": 24.1, "transaction": 18.3, "network": 27.6, "product": 8.3},
  "top_risk_drivers": ["..."],
  "human_readable_reason": "...",
  "case_id": "CASE-...",
  "case_status": "HUMAN_REVIEW"
}
```

### Error handling

- Invalid/missing fields → `422` (Pydantic validation), body describes exactly which field failed.
- Unknown case/customer ID → `404`.
- Invalid reviewer decision or feedback outcome → `400` with a safe, non-leaking message.
- Unexpected scoring failure → `500` with a `safe_default_decision: "REQUIRE_INSPECTION_PROOF"` in the body, so a client integration always has a safe fallback rather than an opaque failure.
