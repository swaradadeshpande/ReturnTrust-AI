# ReturnTrust AI

**E-commerce return-abuse detection and risk-management platform** — built for the Razorpay AI Buildathon (Track 2: AI Risk Manager).

It scores every return request with an **XGBoost** model, explains the score with **SHAP**, recommends a *proportional* action from a deterministic policy engine, and keeps a **human reviewer** in charge of anything high-impact — with role-based access, a full audit trail, simulators and model monitoring.

> All data is **synthetic**. Every number in this repo is measured on synthetic data with injected abuse patterns, not on real merchants.

| | |
|---|---|
| **Frontend** | React 19 · TypeScript · Vite · Tailwind CSS 4 · React Router · Axios · Recharts · Lucide · React Hook Form · Zod |
| **Backend** | Python · FastAPI · SQLAlchemy 2 · Alembic |
| **Database** | PostgreSQL 16 |
| **Auth** | JWT · bcrypt · role-based access control enforced on the API |
| **ML** | XGBoost · SHAP · deterministic policy engine · optional LLM phrasing (never decides) |

## What's in the app (14 pages)

| # | Page | What it does |
|---|---|---|
| 1 | **Login** | Email/password sign-in, validation, lockout message, expired-session handling |
| 2 | **Dashboard** | KPIs, volume trend, decision mix, risk histogram, category chart, top open cases, held-out model metrics |
| 3 | **Return requests** | Searchable, filterable, paginated list of every scored return |
| 4 | **Risk assessment** | Validated form → live scoring → score, decision, SHAP drivers, intervention, explanation; opens a case. "Load sample" buttons |
| 5 | **Risk explanation** | Pick any case; see SHAP contributions, risk-by-group, intervention and plain-language reason |
| 6 | **Case investigation** | Case list with status tabs; case page with evidence, patterns, linked accounts, history, decision log |
| 7 | **Customer trust** | Customer list and profile: trust score, 7/30/90-day activity, confirmed abuse, patterns, linked accounts |
| 8 | **Human review** | Work queue (unassigned / mine / all / decided), claim a case, record a decision, record the real outcome |
| 9 | **Policy simulator** | Change the flag threshold and cost assumptions; see confusion matrix and ₹ impact; threshold sweep chart |
| 10 | **What-if simulator** | Edit one signal at a time; baseline vs current score and decision. Nothing is saved |
| 11 | **Network intelligence** | Accounts sharing a device, drawn as a graph; click through to profiles |
| 12 | **Model monitoring** | Deployed model, PSI drift, calibration curve, ML vs rule-baseline |
| 13 | **Audit logs** | Filter by event/actor/search, paginate, inspect metadata |
| 14 | **Users & roles** | Create users, change roles, disable/enable, reset passwords |

Plus 403 "Access denied", 404, loading skeletons, empty/error states, toasts, breadcrumbs, a responsive sidebar and a mobile layout.

### Roles

| | Admin | Risk Analyst | Reviewer |
|---|:-:|:-:|:-:|
| Dashboard, returns, cases, customers, network, model info | ✓ | ✓ | ✓ |
| Score returns, simulators, audit log, drift/calibration | ✓ | ✓ | – |
| Claim cases, record review decisions | ✓ | – | ✓ |
| User management | ✓ | – | – |

The full permission matrix and security design are in [docs/SECURITY.md](docs/SECURITY.md). The API checks permissions itself — hiding a menu item is never the only protection.

---

## Run it on Windows (VS Code + PowerShell)

Install once: **Python 3.11+** (tick *Add python.exe to PATH*), **Node.js 20+ LTS**, **PostgreSQL 16** (EnterpriseDB installer — remember the password you set for the `postgres` user; keep port `5432`), and **VS Code**. Then open the project folder in VS Code and use **Terminal → New Terminal** (PowerShell). You'll need **two terminals** (backend, frontend).

> If PowerShell refuses to activate the virtual environment, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 1. Create the database (once)

```powershell
# You will be asked for the postgres password you chose at install time.
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE USER returntrust WITH PASSWORD 'returntrust' CREATEDB;"
& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE returntrust OWNER returntrust;"
```
(Different version folder, e.g. `...\PostgreSQL\17\bin`? Adjust the path.) Prefer a different password? Use it here and in `DATABASE_URL` below.

### 2. Backend — terminal 1

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env          # edit .env if you changed the DB password

# Creates tables (Alembic), reference data, the 3 demo users, and 40 synthetic scored returns
python -m scripts.bootstrap --demo-data 40

uvicorn app.main:app --reload --port 8000
```
Check it: open <http://localhost:8000/docs> (Swagger) or <http://localhost:8000/api/health> → `{"status":"ok","database":"up",...}`.

### 3. Frontend — terminal 2

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
Open <http://localhost:5173>.

### 4. Sign in

| Role | Email | Password |
|---|---|---|
| Admin | `admin@returntrust.ai` | `ChangeMe!123` |
| Risk Analyst | `analyst@returntrust.ai` | `ChangeMe!123` |
| Reviewer | `reviewer@returntrust.ai` | `ChangeMe!123` |

These are **demo** accounts. Change the passwords (Users page, or the profile menu) before showing it anywhere public, and set `VITE_SHOW_DEMO_CREDENTIALS=false` to hide the hint chips on the login page.

### 5-minute demo flow
1. Sign in as **Analyst** → *Risk assessment* → **Sample: suspicious** → *Score this return*. Read the SHAP drivers; open the case.
2. Sign out, sign in as **Reviewer** → *Human review* → claim the case → open it → record a decision.
3. Back to the **Dashboard** (case no longer open) and as **Admin** → *Audit logs*: every step is there with the real actor.
4. *Policy simulator*: drag the threshold, run the sweep. *What-if*: change "accounts on this device" and watch the decision change.

### Troubleshooting
| Symptom | Fix |
|---|---|
| `psycopg.OperationalError: connection refused` | PostgreSQL isn't running — start the *postgresql-x64-16* service (Services app), check the port and the password in `backend\.env` |
| `password authentication failed` | The user/password in `DATABASE_URL` doesn't match what you created in step 1 |
| Login page says "Can't reach the server" | Backend isn't running, or `VITE_API_URL` in `frontend\.env` is wrong (restart `npm run dev` after editing `.env`) |
| Browser console CORS error | Add your frontend address to `CORS_ORIGINS` in `backend\.env` and restart uvicorn |
| `Database schema is missing` at startup | Run `python -m scripts.bootstrap` (or `alembic upgrade head`) |
| `429 Too many attempts` | Wait 15 minutes, or restart the backend (the throttle is in memory) |
| `XGBoostWarning ... older version` | Harmless; the model loads and scores correctly |

---

## Testing

| Layer | Command | What it covers |
|---|---|---|
| Backend | `cd backend; pytest` | Auth, RBAC matrix, user management, endpoints, scoring, policy, safety/prompt-injection, the 12-step workflow. Runs on a temporary SQLite file by default |
| Backend on PostgreSQL | `$env:TEST_DATABASE_URL="postgresql+psycopg://returntrust:returntrust@localhost:5432/returntrust_test"; pytest` | Same suite on real PostgreSQL, plus the SQLite→PostgreSQL migration test. Create the DB first: `& "C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "CREATE DATABASE returntrust_test OWNER returntrust;"` |
| Frontend unit/component | `cd frontend; npm test` | Validation, formatters, error mapping, badges/SHAP chart, login flow, route protection, `useAsync`, return form |
| Frontend ↔ backend integration | `cd frontend; $env:VITE_API_URL="http://localhost:8000"; npm run test:integration` | The real TypeScript service layer through the whole 12-step workflow against a **running** backend + PostgreSQL, plus permission checks. Creates a few real rows in the dev DB |
| Browser end-to-end | `pip install playwright` then `python frontend\e2e\ui_workflow.py` and `python frontend\e2e\ui_admin_tools.py` | Drives the real UI in Chrome. First script: login validation, route guards, scoring, claiming, deciding, audit, mobile layout. Second: user management, password change, both simulators, network graph, filters, disabled-user login. Needs the backend and `npm run dev` running. Set `CHROME_PATH` if Chrome isn't auto-detected |
| Type check / build | `cd frontend; npm run typecheck; npm run build` | |

### What was actually verified (and how)
Verified during development on **Linux** (Python 3.13, Node 22, PostgreSQL 16, headless Chrome):

- Backend: **107 tests pass on PostgreSQL**, and **106 pass + 1 skipped on SQLite** (the skipped one is the PostgreSQL-only migration test).
- Alembic: upgrade → downgrade → upgrade round trip, and `alembic check` reports the models and migration match.
- SQLite→PostgreSQL migration script: dry-run writes nothing, row counts verified, sequences advance, a second run is refused, and the source file is byte-identical afterwards.
- Frontend: **59 unit/component tests pass**; a mutation check confirmed that breaking a risk band or the route guard makes tests fail.
- **12 integration tests** pass through the real frontend service layer against the live backend, covering all 12 workflow steps.
- **51 browser checks pass** (26 + 25, two scripts) in headless Chrome, including role-restricted navigation, user management, both simulators, the network graph, and no horizontal overflow at 390 px width.
- Legacy Streamlit: all 10 pages render with a login (Streamlit's `AppTest`).

**Not verified:** I did not run any of this on Windows itself — the commands above are standard, but a Windows-specific hiccup is possible. The optional LLM-phrased explanation path was not exercised (no API key); the deterministic template path is what's tested.

---

## Moving existing SQLite data to PostgreSQL

If you ran the earlier version, your data is in `backend\storage\risk_platform.db`. Nothing deletes it. To copy it into PostgreSQL:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head                                   # create the empty PostgreSQL schema first
python -m scripts.migrate_sqlite_to_postgres --dry-run # shows what would be copied, writes nothing
python -m scripts.migrate_sqlite_to_postgres           # copies it (one transaction)
python -m scripts.bootstrap                            # then add the users
```
The script opens SQLite read-only, refuses to write into tables that already contain rows, preserves IDs, resets PostgreSQL sequences, and verifies row counts. Use `--sqlite-path` / `--target-url` for non-default locations.

## Configuration

`backend/.env` (see [`backend/.env.example`](backend/.env.example)): `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, token lifetime, login-throttle limits, seed account emails/passwords, optional `ANTHROPIC_API_KEY`/`ANTHROPIC_MODEL`.
`frontend/.env` (see [`frontend/.env.example`](frontend/.env.example)): `VITE_API_URL`, `VITE_SHOW_DEMO_CREDENTIALS`.

For anything beyond your laptop set `APP_ENV=production`: the server then refuses to start without a strong `SECRET_KEY`, and the bootstrap script refuses the default password.

## Project structure

```
backend/
  app/
    api/         thin FastAPI routers, each route guarded by require_permission(...)
    auth/        JWT, bcrypt, permission matrix, login throttle
    services/    business logic: cases, trust, network, patterns, analytics, users, audit, demo
    ml/ risk/    XGBoost loading, SHAP, LLM phrasing | deterministic policy engine
    models/ schemas/ storage/ monitoring/   SQLAlchemy models | Pydantic | DB session | drift
  alembic/       migrations (baseline schema)
  scripts/       bootstrap.py, migrate_sqlite_to_postgres.py
  ml_pipeline/ models_artifacts/ data/   data generation, training, saved model, dataset
  tests/
frontend/
  src/
    api/ types/ lib/        service files (one per area), API types, helpers
    context/ hooks/         auth + toasts, useAsync/useDebounce
    routes/ layouts/        route guards + nav config, app shell
    components/ui|domain    design system, risk badges/SHAP chart/etc.
    charts/ forms/ pages/   Recharts wrappers, validated forms, the 14 pages
  e2e/                      browser workflow test
legacy-streamlit/           original dashboard (kept, now with login)
docs/                       API, ARCHITECTURE, SECURITY, PRIVACY, ML_AND_SAFETY
```

## Safety design in one paragraph

The **decision is computed by a deterministic policy engine from the numeric score only**. The LLM (when configured) can only phrase an explanation for a decision it is handed, and tests prove injected text in `return_reason` can never make the outcome *less* strict. High-impact actions need human confirmation; every score, assignment and decision is audited. Details: [docs/ML_AND_SAFETY.md](docs/ML_AND_SAFETY.md).

## Model results (synthetic held-out test set, 400 returns)

Precision 0.471 · Recall 0.717 · ROC-AUC 0.832 · net margin saved **₹2,900** vs. **−₹10,844** for a naive rule baseline (threshold 0.12, chosen on validation data only). The cost model charges ₹800 customer-lifetime-value loss plus ₹40 review cost per false alarm, and the average abused item value per missed case; the policy simulator uses the same convention, so it reproduces these numbers exactly at the default settings (covered by a test).

## Limitations (please read)

- **Synthetic data only.** Metrics demonstrate the method, not real-world performance. With ~11.5% injected abuse and 400 test rows, the figures have wide uncertainty.
- **Auth is demo-grade for a portfolio, not production-hardened.** The JWT is stored in `localStorage` (XSS-readable); there are no refresh tokens or server-side revocation; the login throttle is in-memory; no MFA, HTTPS, CSP or email password reset. See [docs/SECURITY.md](docs/SECURITY.md).
- **The cost convention is a modelling choice.** Review cost is charged on false alarms only (matching the training report); charging it on every flagged case would lower the ML margin by about ₹1,300 at the default threshold.
- **Drift monitoring and network intelligence need volume.** With a handful of scored returns PSI is noisy (the page says so) and there may be no linked accounts. "Load demo data" / `--demo-data` creates one synthetic shared-device ring so the graph has something to show.
- **Trust profiles only reflect returns this platform has scored**, not a merchant's whole order history.
- **LLM explanations are untested here** (no API key was available); the deterministic fallback is what runs and is tested.
- **Single-process, single-database design** — no queue, cache, or multi-instance support.
- **No CI pipeline or Docker setup is included.**

## Future work
Real order-history integration · probability calibration · HttpOnly-cookie sessions with refresh/rotation and server-side revocation · Docker Compose · CI · retraining gated on reviewer feedback with human sign-off.
