"""Isolation Forest training, persistence and inference helpers."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from infoblox_dns_intelligence.feature_engineering.aggregator import FEATURE_COLUMNS, feature_matrix

def train_model(features: pd.DataFrame, contamination: float = 0.01, n_estimators: int = 200,
                random_state: int = 42) -> tuple[Pipeline, dict[str, float]]:
    """Train an unsupervised Isolation Forest and return basic diagnostics."""
    if len(features) < 10:
        raise ValueError("At least 10 feature windows are required for training")
    if not 0.0 < contamination <= 0.5:
        raise ValueError("contamination must be in (0, 0.5]")
    X = feature_matrix(features)
    pipeline = Pipeline([("scaler", StandardScaler()),
                         ("model", IsolationForest(n_estimators=n_estimators,
                          contamination=contamination, random_state=random_state,
                          n_jobs=-1))])
    pipeline.fit(X)
    labels = pipeline.predict(X)
    scores = -pipeline.decision_function(X)
    diagnostics = {"training_rows": float(len(X)), "anomaly_count": float((labels == -1).sum()),
                   "anomaly_rate": float((labels == -1).mean()),
                   "mean_anomaly_score": float(np.mean(scores))}
    return pipeline, diagnostics

def predict(model: Pipeline, features: pd.DataFrame) -> pd.DataFrame:
    """Predict anomaly flags and continuous anomaly scores."""
    X = feature_matrix(features)
    result = features[["client_ip", "window_start"]].copy()
    result["prediction"] = model.predict(X)
    result["is_anomaly"] = result["prediction"].eq(-1)
    result["anomaly_score"] = -model.decision_function(X)
    result["model_type"] = "isolation_forest"
    return result

def save_model(model: Pipeline, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "feature_columns": FEATURE_COLUMNS}, target)
    return target

def load_model(path: str | Path) -> Pipeline:
    payload: dict[str, Any] = joblib.load(path)
    if payload.get("feature_columns") != FEATURE_COLUMNS:
        raise ValueError("Model feature schema does not match this application")
    return payload["model"]

def evaluate_supervised(y_true: list[int], y_pred: list[int]) -> dict[str, Any]:
    """Optional labelled-data evaluation; labels must use 1=normal, -1=anomaly."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must be non-empty and have equal lengths")
    return {"confusion_matrix": confusion_matrix(y_true, y_pred, labels=[1,-1]).tolist(),
            "classification_report": classification_report(y_true, y_pred, labels=[1,-1],
                target_names=["normal","anomaly"], zero_division=0, output_dict=True)}
