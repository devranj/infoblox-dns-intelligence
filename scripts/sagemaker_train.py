"""SageMaker training entry point for the DNS Isolation Forest model."""
from __future__ import annotations

import argparse
import glob
import json
import os
from pathlib import Path
import sys

import pandas as pd

SOURCE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE_ROOT / "src"))

from infoblox_dns_intelligence.ml.model import save_model, train_model  # noqa: E402
from infoblox_dns_intelligence.ml.tracking import log_training_run  # noqa: E402


def _load_training_data(channel_dir: str) -> pd.DataFrame:
    candidates = sorted(glob.glob(str(Path(channel_dir) / "*")))
    candidates = [path for path in candidates if Path(path).suffix.lower() in {".parquet", ".csv"}]
    if not candidates:
        raise FileNotFoundError(f"No .parquet or .csv training file found in {channel_dir}")
    frames = [
        pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)
        for path in candidates
    ]
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contamination", type=float, default=0.01)
    parser.add_argument("--n-estimators", type=int, default=200)
    parser.add_argument("--random-state", type=int, default=42)
    args, _ = parser.parse_known_args()
    channel = os.environ.get("SM_CHANNEL_TRAIN", "/opt/ml/input/data/train")
    model_dir = Path(os.environ.get("SM_MODEL_DIR", "/opt/ml/model"))
    model_dir.mkdir(parents=True, exist_ok=True)
    data = _load_training_data(channel)
    model, metrics = train_model(
        data,
        contamination=args.contamination,
        n_estimators=args.n_estimators,
        random_state=args.random_state,
    )
    save_model(model, model_dir / "model.joblib")
    (model_dir / "training_metrics.json").write_text(
        json.dumps(metrics, indent=2),
        encoding="utf-8",
    )
    if os.getenv("MLFLOW_TRACKING_URI"):
        run_id = log_training_run(
            model,
            data.iloc[:, 2:],
            metrics,
            os.getenv("MLFLOW_EXPERIMENT_NAME", "infoblox-dns-sagemaker"),
        )
        print(f"MLflow run: {run_id}")
    print(json.dumps({"status": "completed", "metrics": metrics}))


if __name__ == "__main__":
    main()
