# API reference

Base URL `http://localhost:8000`. Interactive docs (Swagger UI) at `/docs` while the server runs — use the **Authorize** button with a token from `/api/auth/login`.

Every endpoint except `GET /`, `GET /api/health` and `POST /api/auth/login` needs `Authorization: Bearer <token>` and the permission shown below (see [SECURITY.md](SECURITY.md) for which role has which permission). Missing/invalid token → `401`; valid token without the permission → `403`.

| Endpoint | Method | Permission | Purpose |
|---|---|---|---|
| `/api/analytics/dashboard` | GET | `analytics:read` | Chart data for the dashboard: decision mix, risk histogram, daily volume, category/payment breakdown, case counts, top open cases (`?days=`) |
| `/api/analytics/financial` | GET | `analytics:advanced` | Official held-out metrics (ML vs rule baseline), or threshold sensitivity with `?threshold=` |
| `/api/analytics/model` | GET | `analytics:advanced` | Calibration report (Brier score, curve) and model-vs-human comparison |
| `/api/analytics/monitoring` | GET | `analytics:advanced` | PSI drift report: live vs reference score distribution |
| `/api/analytics/overview` | GET | `analytics:read` | Headline KPIs plus the official held-out metrics |
| `/api/audit` | GET | `audit:read` | Audit log, newest first. Filters: `event_type`, `actor`, `case_id`, `search`, `limit`, `offset`. Returns `{events,total,available_event_types,available_actors}` |
| `/api/auth/change-password` | POST | any signed-in user | Change your own password (needs the current one) |
| `/api/auth/login` | POST | public | OAuth2 password flow (form fields `username` = email, `password`). Returns the JWT and the user |
| `/api/auth/logout` | POST | any signed-in user | Acknowledge sign-out and write an audit event (token is dropped client-side) |
| `/api/auth/me` | GET | any signed-in user | Current user and their permission list |
| `/api/cases` | GET | `cases:read` | Case queue. Filters: `status`, `limit` |
| `/api/cases/{case_id}` | GET | `cases:read` | Full investigation bundle: risk, SHAP drivers, intervention, timeline, related accounts, patterns, human decisions, feedback |
| `/api/cases/{case_id}/assign` | POST | `cases:assign` | Assign a case. Body `{assignee_email}` (omit to assign to yourself); only admins may assign to others |
| `/api/customers` | GET | `customers:read` | Customers with scored returns (`search`, `limit`, `offset`). Names are never returned |
| `/api/customers/{customer_id}` | GET | `customers:read` | Trust profile and trust score |
| `/api/customers/{customer_id}/timeline` | GET | `customers:read` | Chronological returns for a customer |
| `/api/demo/sample-return` | GET | `demo:use` | A synthetic return to prefill the form (`?kind=random|abuse|legit`) |
| `/api/demo/seed` | POST | `demo:use` | Score `?n=` synthetic returns through the normal pipeline |
| `/api/health` | GET | public | Liveness: API, database connectivity and dialect, model version |
| `/api/model/info` | GET | `model:read` | Deployed model version, threshold, registered versions |
| `/api/network` | GET | `intel:read` | Device-sharing clusters with customer↔device links |
| `/api/network/{customer_id}` | GET | `intel:read` | Accounts sharing a device with one customer |
| `/api/patterns/{customer_id}` | GET | `intel:read` | Rule-based abuse pattern findings for a customer |
| `/api/returns` | GET | `returns:read` | List scored returns. Filters: `decision`, `customer_id`, `min_score`, `max_score`, `search`, `limit`, `offset`. Total in the `X-Total-Count` header |
| `/api/returns/score` | POST | `returns:score` | Score a return: XGBoost + SHAP + policy; persists the return and opens a case |
| `/api/returns/{return_id}` | GET | `returns:read` | One return and its latest assessment |
| `/api/review/{case_id}` | POST | `review:decide` | Record a reviewer decision; the reviewer is taken from the token |
| `/api/review/{case_id}/feedback` | POST | `review:decide` | Record the real-world outcome (`LEGITIMATE`, `CONFIRMED_ABUSE`, `UNCERTAIN`) |
| `/api/simulator/policy` | GET | `simulator:use` | Re-evaluate the held-out test set at a threshold and cost assumptions (`threshold`, `customer_ltv_loss`, `manual_review_cost`) |
| `/api/simulator/whatif` | POST | `simulator:use` | Score a hypothetical return without saving anything |
| `/api/users` | GET | `users:manage` | GET lists users; POST creates one (`email, full_name, password, role`) |
| `/api/users` | POST | `users:manage` | GET lists users; POST creates one (`email, full_name, password, role`) |
| `/api/users/roles` | GET | `users:manage` | Roles and their permissions |
| `/api/users/{user_id}` | PATCH | `users:manage` | Update `full_name`, `role` or `is_active` |
| `/api/users/{user_id}/reset-password` | POST | `users:manage` | Admin sets a new password |

## Examples

### Login
```bash
curl -X POST http://localhost:8000/api/auth/login -d "username=analyst@returntrust.ai&password=ChangeMe!123"
```
```json
{"access_token": "eyJ...", "token_type": "bearer", "expires_in": 28800,
 "user": {"email": "analyst@returntrust.ai", "role": "RISK_ANALYST", "permissions": ["returns:score", "..."]}}
```

### POST /api/returns/score
```json
{
  "customer_id": "CUST-DEMO-001", "device_id": "DEV-0042",
  "account_age_days": 12, "city_tier": "Tier-1", "city": "Mumbai", "pincode": "411001",
  "payment_mode": "COD", "product_category": "Electronics", "order_value": 18500.0,
  "days_to_return": 1, "return_reason": "Wrong Item Received",
  "return_ratio_30d": 0.71, "cod_to_prepaid_ratio": 0.88, "device_id_user_count": 4,
  "category_risk_score": 0.8, "zip_code_fraud_rate": 0.41
}
```
`customer_id` and `device_id` are optional. Categorical fields must use the values from the training data (`Tier-1/2/3`; payment `COD, UPI, Credit Card, Debit Card, NetBanking`; categories `Apparel, Beauty, Electronics, Footwear, Home, Jewelry`) — the model one-hot encodes them.

Response (abbreviated). `risk_score` is **0–100**; `decision` is one of `APPROVE_RETURN`, `REQUIRE_INSPECTION_PROOF`, `DISABLE_COD`, `REJECT_RETURN`:
```json
{
  "risk_score": 79.7, "decision": "REJECT_RETURN", "requires_human_confirmation": true,
  "intervention": {"intervention": "HUMAN_REVIEW", "secondary_recommendation": "PREPAID_ONLY_FOR_FUTURE_ORDER",
                   "requires_human_approval": true, "...": "..."},
  "risk_decomposition": {"behavioral": 9.6, "transaction": 54.6, "network": 13.5, "product": 2.0},
  "top_risk_drivers": [{"feature": "COD usage ratio", "value": 0.99, "shap_contribution": 1.9, "category": "transaction"}],
  "human_readable_reason": "...", "suggested_merchant_action": "...", "explanation_source": "fallback_template",
  "model_version": "xgb-return-abuse-v1", "threshold_used": 0.12,
  "case_id": "CASE-565c082c7c", "customer_id": "CUST-...", "return_id": "RET-..."
}
```

### POST /api/review/{case_id}
```json
{"reviewer_decision": "MARK_CONFIRMED_ABUSE", "reviewer_notes": "Same device on 4 accounts"}
```
Valid decisions: `APPROVE`, `APPROVE_WITH_INSPECTION`, `REQUEST_MORE_EVIDENCE`, `REJECT`, `MARK_LEGITIMATE`, `MARK_CONFIRMED_ABUSE`. Any `reviewer` field in the body is ignored — the actor is the signed-in user. A resolved case rejects further decisions.

## Errors
- `401` no/invalid/expired token or bad credentials · `403` missing permission · `404` unknown id · `422` validation (body names the field) · `429` login throttled (`Retry-After` header) · `400` rule violation (e.g. assigning a resolved case, demoting the last admin).
- `500` on a scoring failure includes `safe_default_decision: "REQUIRE_INSPECTION_PROOF"` so a client always has a safe fallback.
