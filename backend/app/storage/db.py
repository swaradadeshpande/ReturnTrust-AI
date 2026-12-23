"""
db.py
-----
SQLite engine + session management. `init_db()` creates tables if they
don't exist and seeds the initial model version + policy config rows --
called once at API startup (see app/main.py).
"""

import json

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import DATABASE_URL, DB_PATH
from app.models.db_models import Base, ModelVersionRecord, PolicyConfig

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        import datetime as dt
        from app.config import (
            MODEL_VERSION, TRAINING_DATASET_VERSION, FEATURE_SCHEMA_VERSION,
            METRICS_SUMMARY_PATH, CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT,
        )

        if not db.query(ModelVersionRecord).filter_by(version=MODEL_VERSION).first():
            metrics = {}
            if METRICS_SUMMARY_PATH.exists():
                metrics = json.loads(METRICS_SUMMARY_PATH.read_text())
            db.add(ModelVersionRecord(
                version=MODEL_VERSION,
                training_date=dt.date.today().isoformat(),
                dataset_version=TRAINING_DATASET_VERSION,
                feature_schema_version=FEATURE_SCHEMA_VERSION,
                threshold=metrics.get("flag_threshold", 0.5),
                metrics_json=json.dumps(metrics),
            ))

        if not db.query(PolicyConfig).first():
            metrics = {}
            if METRICS_SUMMARY_PATH.exists():
                metrics = json.loads(METRICS_SUMMARY_PATH.read_text())
            db.add(PolicyConfig(
                threshold=metrics.get("flag_threshold", 0.5),
                customer_ltv_loss=CUSTOMER_LTV_LOSS_DEFAULT,
                manual_review_cost=MANUAL_REVIEW_COST_DEFAULT,
                updated_by="system_init",
            ))

        db.commit()
    finally:
        db.close()
