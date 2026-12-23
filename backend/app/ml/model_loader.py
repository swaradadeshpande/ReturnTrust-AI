"""
model_loader.py
----------------
Loads the trained XGBoost model + its schema/config once. Also exposes
model metadata for the /api/model/info endpoint and audit records.
"""

import json
import pickle

import shap

from app.config import (
    MODEL_PATH, FEATURE_COLUMNS_PATH, MODEL_CONFIG_PATH,
    MODEL_VERSION, TRAINING_DATASET_VERSION, FEATURE_SCHEMA_VERSION,
)


class LoadedModel:
    def __init__(self):
        with open(MODEL_PATH, "rb") as f:
            self.model = pickle.load(f)
        with open(FEATURE_COLUMNS_PATH) as f:
            self.feature_columns = json.load(f)
        with open(MODEL_CONFIG_PATH) as f:
            self.config = json.load(f)
        self.explainer = shap.TreeExplainer(self.model)
        self.flag_threshold = self.config["flag_threshold"]
        self.avg_return_item_value = self.config["avg_return_item_value"]
        self.version = MODEL_VERSION
        self.dataset_version = TRAINING_DATASET_VERSION
        self.feature_schema_version = FEATURE_SCHEMA_VERSION


_loaded = None


def get_model():
    global _loaded
    if _loaded is None:
        _loaded = LoadedModel()
    return _loaded
