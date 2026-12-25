# Architecture

## System overview (full-stack)

```
 React + TS + Vite + Tailwind  (frontend/)
   pages → hooks (useAsync) → api/*.ts services → axios (Bearer JWT, 401 → sign-out)
        │  HTTPS/JSON, CORS-restricted
        ▼
 FastAPI (backend/app)
   api/  ── require_permission("…") on every route ──►  auth/ (JWT, bcrypt, RBAC matrix, login throttle)
   services/ (cases, trust, network, patterns, analytics, users, audit)  ─►  ml/ + risk/  (XGBoost, SHAP, policy)
   storage/ (SQLAlchemy 2)  ─►  PostgreSQL 16   (schema owned by Alembic migrations)
 legacy-streamlit/  — the original dashboard, still works (now with a login screen)
```

Frontend rules: no business logic or model inference in the browser; all API calls live in `src/api/`; what a user may see comes from `/api/auth/me` permissions (the server still re-checks everything). Backend rules: routes are thin, logic lives in `services/`, decisions come from the deterministic policy engine.


## End-to-end pipeline

```
User Data
  |
  v
Feature Engineering (app/ml/feature_prep.py)
  |
  v
XGBoost Model (app/ml/model_loader.py) --> Risk Score (0-100)
  |
  v
SHAP Explainer (app/ml/explainability.py) --> Top-5 drivers + 4-bucket decomposition
  |
  v
Deterministic Policy Engine (app/risk/policy.py)
  |-- legacy_decision()        4-value decision (APPROVE/INSPECT/DISABLE_COD/REJECT)
  |-- adaptive_intervention()  8-value intervention with friction/protection estimates
  |
  v
LLM Explanation (app/ml/explainability.py::llm_explain)
  |   Phrases the reason. CANNOT change the decision above -- see "Safety" below.
  |   Falls back to a deterministic template if no API key or the call fails.
  v
Persistence (app/models/db_models.py via app/services/scoring_service.py)
  |   Customer, ReturnRequest, RiskAssessment, RiskDriver, ReviewCase, AuditLog
  v
Human Review (app/services/case_service.py) -- required for high-impact actions
```

## Why this structure

- **`app/ml/`** never imports from `app/services/` or `app/api/` -- it's a
  pure prediction + explanation layer, testable in isolation (see
  `tests/test_scoring.py`).
- **`app/risk/policy.py`** is the one file every safety claim in this
  project rests on. It has no dependency on the LLM, the database, or
  free-text fields -- see `tests/test_safety_prompt_injection.py`, which
  asserts this structurally (via function signature inspection) and
  behaviorally (via injected-text scoring).
- **`app/services/`** is where business logic lives (trust profiles,
  pattern detection, network analysis, case management). Both the API and,
  indirectly, the dashboard go through these -- there is exactly one
  scoring code path, not one for the API and a different one for the
  dashboard.
- **`app/storage/`** isolates SQLAlchemy session management so tests can
  swap in an in-memory or temp-file database without touching business logic.

## Database schema (PostgreSQL via Alembic; 11 tables + `alembic_version`)

```
customers ----------< return_requests ----------< risk_assessments ----------< risk_drivers
                              |                          
                              v                          
                       review_cases ----------< review_decisions
                              |
                              v
                          feedback

users             (accounts: bcrypt hash, role, is_active; referenced by email in audit/decisions)
audit_logs        (append-only, references case_id loosely, not FK-enforced)
model_versions    (one row per registered model version)
policy_configs    (current threshold + cost assumptions)
```

`return_requests.actual_label` is nullable and only populated when scoring
rows from the synthetic dataset (which carries ground truth) -- live
API-submitted returns have no ground truth until a reviewer records
`feedback.actual_outcome`.

## Network intelligence implementation

`app/services/network_service.py` builds a `networkx.Graph` on demand from
the `customers` table (device-sharing edges), rather than maintaining a
separate graph database. This is intentional: at hackathon/demo scale
(hundreds to low thousands of customers), rebuilding the graph per request
is fast and avoids the operational overhead of running Neo4j or similar for
a prototype. If this needed to scale to millions of customers, the natural
next step would be a dedicated graph store -- but that would be premature
here.

## What is NOT in this architecture, and why

- **No message queue / async task runner.** Scoring is fast enough
  (single XGBoost inference + SHAP on one row) to run synchronously inside
  the request.
- **No separate anomaly-detection model.** Evaluated and deliberately cut
  -- see README "Features considered and cut".
- **No microservices.** One FastAPI process, one PostgreSQL database. This is a
  hackathon-scale system; splitting it into services would add operational
  complexity with no corresponding benefit at this scale.
