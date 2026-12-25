# Security model

Authentication and authorization are enforced **on the backend**. The React app hides pages and buttons a role can't use, but that is convenience only — every endpoint independently checks the caller's token and permission.

## Authentication
- `POST /api/auth/login` (OAuth2 password flow, form-encoded). Returns a signed JWT (HS256) with `sub` (user id), `exp`, and `type=access`.
- Passwords are hashed with **bcrypt** (SHA-256 pre-hash so long passphrases aren't silently truncated at bcrypt's 72-byte limit). Policy: 8–128 chars, upper + lower case, a digit.
- The user row is re-read from the database **on every request**, so disabling an account or changing a role takes effect immediately, even for tokens already issued.
- Login throttle: 5 failures per (IP, email) in 15 minutes → HTTP 429 with `Retry-After`. Unknown emails take the same time as wrong passwords (dummy hash) to avoid user enumeration.
- Tokens are rejected when expired, malformed, unsigned (`alg=none`), signed with another key, or not of type `access`.
- `SECRET_KEY` comes from the environment. With `APP_ENV=production` the server refuses to start without a 32+ character key, and `scripts.bootstrap` refuses the default demo password.

## Authorization (RBAC)
Roles map to permission strings in one place: `backend/app/auth/permissions.py`. Routes declare `Depends(require_permission("..."))`. `GET /api/auth/me` returns the caller's permission list and the frontend uses it, so role logic is never duplicated in the UI.

| Permission | Admin | Risk Analyst | Reviewer |
|---|:-:|:-:|:-:|
| `returns:read` – list/view returns | ✓ | ✓ | ✓ |
| `returns:score` – submit a return for scoring | ✓ | ✓ | |
| `customers:read` – trust profiles | ✓ | ✓ | ✓ |
| `cases:read` – cases and explanations | ✓ | ✓ | ✓ |
| `cases:assign` – claim a case | ✓ | | ✓ |
| `review:decide` – record a review decision | ✓ | | ✓ |
| `analytics:read` – dashboard | ✓ | ✓ | ✓ |
| `analytics:advanced` – financials, calibration, drift | ✓ | ✓ | |
| `intel:read` – network and pattern intelligence | ✓ | ✓ | ✓ |
| `simulator:use` – policy and what-if simulators | ✓ | ✓ | |
| `audit:read` – audit log | ✓ | ✓ | |
| `model:read` – deployed model info | ✓ | ✓ | ✓ |
| `demo:use` – sample returns, demo seeding | ✓ | ✓ | |
| `users:manage` – create/disable users, roles, resets | ✓ | | |

Design rules enforced by tests (`backend/tests/test_permissions.py`, `test_auth.py`, `test_users.py`):
- **No route is public by accident.** A test walks the OpenAPI schema; only `GET /`, `GET /api/health` and `POST /api/auth/login` may be unauthenticated.
- **Reviewer identity comes from the token**, never from the request body — a reviewer can't record a decision under someone else's name.
- **Separation of duties:** analysts can score but not decide; reviewers can decide but not score or read the audit log.
- Only an admin can assign a case to someone else; the assignee must be an active user who can review.
- The last active admin can't be disabled or demoted, and you can't deactivate or demote yourself.
- Role changes apply on the user's next request.

## Data handling
- Customer **names are never returned** by any API (IDs only).
- Every score, case creation, assignment, review decision, outcome, login-related change and user-management action is written to the audit log with the real actor.
- CORS allows only the origins in `CORS_ORIGINS`, no credentials/cookies, and only the methods and headers the app uses.
- Request bodies are validated (types, ranges, lengths) by Pydantic before any logic runs.

## Known limitations (read before any real deployment)
- **The JWT is kept in `localStorage`.** That survives page refresh but is readable by any injected script (XSS). A production system would use an `HttpOnly; Secure; SameSite` cookie plus CSRF protection, and short-lived tokens with refresh/rotation. React escapes output by default and the app renders no raw HTML, but there is no Content-Security-Policy configured.
- **No refresh tokens or server-side revocation list.** `POST /api/auth/logout` is acknowledged and audited, but a stolen token stays valid until it expires (default 8 h) or the user is disabled.
- **The login throttle is in-memory** — it resets on restart and isn't shared across multiple server processes. Use a shared store (e.g. Redis) or a gateway rate limiter in production.
- No HTTPS termination, MFA, password-reset-by-email, or account-lockout notifications are included.
- The audit log is append-only by convention in application code; it is not cryptographically tamper-evident.
- All data is synthetic. Do not load real customer data without a privacy review (see `PRIVACY.md`).
