"""
permissions.py
--------------
THE single source of truth for who can do what.

Roles map to permission strings; every protected API route declares the one
permission it needs (see `require_permission`). The frontend never encodes
role logic itself -- `GET /api/auth/me` returns the caller's permission list
and the UI only uses it to hide controls the backend would reject anyway.

Separation of duties is deliberate: risk analysts score returns, run
simulations and read monitoring/audit data, but only reviewers (and admins)
can record decisions on cases.
"""

from app.models.db_models import ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER

ALL_PERMISSIONS = frozenset({
    "returns:read",
    "returns:score",
    "customers:read",
    "cases:read",
    "cases:assign",
    "review:decide",
    "analytics:read",       # dashboard + overview KPIs
    "analytics:advanced",   # financial metrics, calibration, drift monitoring
    "intel:read",           # network intelligence + behavioural patterns
    "simulator:use",
    "audit:read",
    "model:read",
    "demo:use",             # synthetic sample loader / batch seeding
    "users:manage",
})

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    ROLE_ADMIN: ALL_PERMISSIONS,
    ROLE_ANALYST: frozenset({
        "returns:read", "returns:score", "customers:read", "cases:read",
        "analytics:read", "analytics:advanced", "intel:read", "simulator:use",
        "audit:read", "model:read", "demo:use",
    }),
    ROLE_REVIEWER: frozenset({
        "returns:read", "customers:read", "cases:read", "cases:assign",
        "review:decide", "analytics:read", "intel:read", "model:read",
    }),
}

ROLE_LABELS = {
    ROLE_ADMIN: "Administrator",
    ROLE_ANALYST: "Risk Analyst",
    ROLE_REVIEWER: "Reviewer",
}


def permissions_for(role: str) -> list[str]:
    return sorted(ROLE_PERMISSIONS.get(role, frozenset()))


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())
