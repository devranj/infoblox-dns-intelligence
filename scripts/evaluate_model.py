"""Evaluate model predictions against a labelled, held-out DNS dataset."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from infoblox_dns_intelligence.ml.model import evaluate_supervised


LABEL_MAP = {
    "1": 1,
    "normal": 1,
    "benign": 1,
    "-1": -1,
    "anomaly": -1,
    "anomalous": -1,
    "malicious": -1,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", required=True, help="Predictions CSV from score_features")
    parser.add_argument("--labels", required=True, help="CSV with client_ip, window_start, label")
    parser.add_argument("--output", default="artifacts/evaluation.json")
    args = parser.parse_args()

    predictions = pd.read_csv(args.predictions)
    labels = pd.read_csv(args.labels)
    keys = ["client_ip", "window_start"]
    required_predictions = {*keys, "prediction"}
    required_labels = {*keys, "label"}
    if not required_predictions.issubset(predictions.columns):
        parser.error(f"Predictions CSV must contain: {sorted(required_predictions)}")
    if not required_labels.issubset(labels.columns):
        parser.error(f"Labels CSV must contain: {sorted(required_labels)}")
    if labels.duplicated(keys).any():
        parser.error("Labels CSV contains duplicate client_ip/window_start rows")

    joined = predictions.merge(labels, on=keys, how="inner", validate="one_to_one")
    if joined.empty:
        parser.error("No matching client_ip/window_start rows found between predictions and labels")
    y_true = joined["label"].astype(str).str.strip().str.lower().map(LABEL_MAP)
    if y_true.isna().any():
        invalid = sorted(joined.loc[y_true.isna(), "label"].astype(str).unique())
        parser.error(f"Unsupported labels: {invalid}; use normal/benign/1 or anomaly/malicious/-1")

    y_pred = joined["prediction"].astype(int)
    report = evaluate_supervised(y_true.astype(int).tolist(), y_pred.tolist())
    report["matched_rows"] = int(len(joined))
    report["unmatched_prediction_rows"] = int(len(predictions) - len(joined))
    report["unmatched_label_rows"] = int(len(labels) - len(joined))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
