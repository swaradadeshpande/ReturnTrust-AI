"""
config.py
---------
Central configuration. Paths are resolved relative to this file so the app
works regardless of the working directory it's launched from.
"""

import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent  # .../backend

DATA_DIR = BACKEND_ROOT / "data"
MODEL_DIR = BACKEND_ROOT / "models_artifacts"
DB_PATH = BACKEND_ROOT / "storage" / "risk_platform.db"

MODEL_PATH = MODEL_DIR / "model.pkl"
FEATURE_COLUMNS_PATH = MODEL_DIR / "feature_columns.json"
MODEL_CONFIG_PATH = MODEL_DIR / "model_config.json"
METRICS_SUMMARY_PATH = MODEL_DIR / "metrics_summary.json"
TEST_PREDICTIONS_PATH = MODEL_DIR / "test_predictions.csv"
DATASET_PATH = DATA_DIR / "return_abuse_data.csv"

MODEL_VERSION = "xgb-return-abuse-v1"
TRAINING_DATASET_VERSION = "synthetic-v1-seed42"
FEATURE_SCHEMA_VERSION = "v1"

# Financial assumptions (defaults; overridable live via the Policy Simulator,
# which never mutates these -- only the request payload it sends).
CUSTOMER_LTV_LOSS_DEFAULT = 800
MANUAL_REVIEW_COST_DEFAULT = 40

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

DATABASE_URL = f"sqlite:///{DB_PATH}"
