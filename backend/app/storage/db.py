"""
db.py
-----
SQLAlchemy engine + session management.

* PostgreSQL (default): schema is owned by Alembic -- run
  `alembic upgrade head` (or `python -m scripts.bootstrap`).
* SQLite (`DATABASE_URL=sqlite:///...`): tables are auto-created on startup,
  which keeps quick local runs and the test-suite dependency-free.

`init_db()` is called once at API startup (see app/main.py). It never drops
or alters data; it only creates missing tables (SQLite mode) and seeds the
two reference rows (model version + policy config) if absent.
"""

import json
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import AUTO_CREATE_TABLES, DATABASE_URL, DB_PATH, IS_SQLITE
from app.models.db_models import Base, ModelVersionRecord, PolicyConfig

logger = logging.getLogger("returntrust.db")


def make_engine(url: str = DATABASE_URL):
    if url.startswith("sqlite"):
        if url.startswith("sqlite:///") and ":memory:" not in url:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        return create_engine(url, connect_args={"check_same_thread": False})
    # pool_pre_ping transparently recovers from connections dropped by the
    # server (e.g. after a Postgres restart).
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=10)


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_reference_data(db):
    """Idempotently insert the current model version + default policy config."""
    import datetime as dt
    from app.config import (
        MODEL_VERSION, TRAINING_DATASET_VERSION, FEATURE_SCHEMA_VERSION,
        METRICS_SUMMARY_PATH, CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT,
    )

    metrics = {}
    if METRICS_SUMMARY_PATH.exists():
        metrics = json.loads(METRICS_SUMMARY_PATH.read_text())

    if not db.query(ModelVersionRecord).filter_by(version=MODEL_VERSION).first():
        db.add(ModelVersionRecord(
            version=MODEL_VERSION,
            training_date=dt.date.today().isoformat(),
            dataset_version=TRAINING_DATASET_VERSION,
            feature_schema_version=FEATURE_SCHEMA_VERSION,
            threshold=metrics.get("flag_threshold", 0.5),
            metrics_json=json.dumps(metrics),
        ))

    if not db.query(PolicyConfig).first():
        db.add(PolicyConfig(
            threshold=metrics.get("flag_threshold", 0.5),
            customer_ltv_loss=CUSTOMER_LTV_LOSS_DEFAULT,
            manual_review_cost=MANUAL_REVIEW_COST_DEFAULT,
            updated_by="system_init",
        ))

    db.commit()


def init_db():
    if AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
    else:
        logger.info("AUTO_CREATE_TABLES is off -- schema is managed by Alembic "
                    "(run `alembic upgrade head`).")

    db = SessionLocal()
    try:
        seed_reference_data(db)
    except Exception as exc:  # most likely: migrations haven't been applied yet
        db.rollback()
        raise RuntimeError(
            "Could not seed reference data. If you are using PostgreSQL, make sure the "
            "database exists and migrations are applied: `cd backend && alembic upgrade head`. "
            f"Underlying error: {exc}"
        ) from exc
    finally:
        db.close()
