"""SageMaker sklearn inference handlers."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

SOURCE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE_ROOT / "src"))

from infoblox_dns_intelligence.ml.model import load_model, predict  # noqa: E402


def model_fn(model_dir: str):
    return load_model(Path(model_dir) / "model.joblib")


def input_fn(request_body: str, content_type: str = "application/json") -> pd.DataFrame:
    if content_type not in {"application/json", "application/jsonlines"}:
        raise ValueError(f"Unsupported content type: {content_type}")
    payload = json.loads(request_body)
    records = payload.get("instances", payload) if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("Request must be a JSON list or an object containing instances")
    return pd.DataFrame.from_records(records)


def predict_fn(input_data: pd.DataFrame, model):
    return predict(model, input_data)


def output_fn(prediction, accept: str = "application/json") -> str:
    if accept != "application/json":
        raise ValueError(f"Unsupported accept type: {accept}")
    return prediction.to_json(orient="records")
