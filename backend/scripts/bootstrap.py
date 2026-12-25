"""
bootstrap.py -- one command to get a fresh install ready.

    cd backend
    python -m scripts.bootstrap                 # schema + reference data + users
    python -m scripts.bootstrap --demo-data 40  # ...and score 40 synthetic returns

What it does (all idempotent -- safe to re-run, never deletes or overwrites):
  1. Applies Alembic migrations (PostgreSQL) or creates tables (SQLite).
  2. Seeds the model-version + policy-config reference rows.
  3. Creates the three seed users (admin / analyst / reviewer) if missing.
  4. Optionally scores N synthetic returns so the dashboards have data.
"""

import argparse
import sys

from alembic import command
from alembic.config import Config

from app.config import (
    BACKEND_ROOT, DEMO_DEFAULT_PASSWORD, IS_PRODUCTION, IS_SQLITE,
    SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD, SEED_ANALYST_EMAIL, SEED_ANALYST_PASSWORD,
    SEED_REVIEWER_EMAIL, SEED_REVIEWER_PASSWORD,
)
from app.models.db_models import Base, ROLE_ADMIN, ROLE_ANALYST, ROLE_REVIEWER
from app.storage.db import SessionLocal, engine, seed_reference_data


def run_migrations() -> None:
    if IS_SQLITE:
        Base.metadata.create_all(bind=engine)
        print("[1/4] SQLite database: tables created (if missing).")
        return
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    command.upgrade(cfg, "head")
    print("[1/4] PostgreSQL schema is at the latest Alembic revision.")


def ensure_users() -> list[tuple[str, str, str, bool]]:
    from app.services import user_service

    seeds = [
        (SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD, "Admin User", ROLE_ADMIN),
        (SEED_ANALYST_EMAIL, SEED_ANALYST_PASSWORD, "Risk Analyst", ROLE_ANALYST),
        (SEED_REVIEWER_EMAIL, SEED_REVIEWER_PASSWORD, "Case Reviewer", ROLE_REVIEWER),
    ]
    if IS_PRODUCTION and any(pw == DEMO_DEFAULT_PASSWORD for _, pw, _, _ in seeds):
        sys.exit("Refusing to create users with the default demo password while APP_ENV=production. "
                 "Set SEED_*_PASSWORD in the environment.")

    created = []
    db = SessionLocal()
    try:
        for email, password, name, role in seeds:
            if user_service.get_by_email(db, email):
                created.append((email, role, "already exists", False))
                continue
            user_service.create_user(db, email, name, password, role, actor="bootstrap")
            created.append((email, role, "created", password == DEMO_DEFAULT_PASSWORD))
    finally:
        db.close()
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a ReturnTrust AI database.")
    parser.add_argument("--demo-data", type=int, default=0, metavar="N",
                        help="score N synthetic return requests after setup")
    args = parser.parse_args()

    run_migrations()

    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    print("[2/4] Reference data (model version, policy config) is present.")

    users = ensure_users()
    print("[3/4] Users:")
    uses_default = False
    for email, role, status, is_default in users:
        print(f"      - {email:<28} {role:<13} {status}")
        uses_default = uses_default or is_default
    if uses_default:
        print(f"      Demo password for newly created users: {DEMO_DEFAULT_PASSWORD}   <-- change it for anything shared!")

    if args.demo_data:
        from app.ml.model_loader import get_model
        from app.services import demo_service

        db = SessionLocal()
        try:
            result = demo_service.seed_batch(db, get_model(), args.demo_data, actor="bootstrap")
        finally:
            db.close()
        print(f"[4/4] Scored {result['scored']} synthetic return requests.")
    else:
        print("[4/4] No demo data requested (use --demo-data 40 to add some).")


if __name__ == "__main__":
    main()
