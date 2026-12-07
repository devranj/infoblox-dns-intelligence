"""End-to-end local DNS intelligence pipeline."""
from __future__ import annotations
from pathlib import Path
import json
import pandas as pd
from infoblox_dns_intelligence.data_engineering.event_validator import validate_event_batch
from infoblox_dns_intelligence.feature_engineering.aggregator import build_client_features
from infoblox_dns_intelligence.ingestion.raw_reader import ingest_bind_file
from infoblox_dns_intelligence.ml.model import train_model, predict, save_model
from infoblox_dns_intelligence.ml.tracking import log_training_run

def run_pipeline(input_file: str | Path, output_dir: str | Path, window_seconds: int = 60,
                 contamination: float = 0.01, use_mlflow: bool = False,
                 experiment_name: str = "infoblox-dns-intelligence") -> dict:
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    batch = ingest_bind_file(input_file)
    validation = validate_event_batch(batch.events)
    features = build_client_features(validation.validated_events, window_seconds)
    if len(features) < 10:
        raise ValueError(f"Only {len(features)} feature windows produced; need at least 10. Supply more diverse DNS events.")
    model, metrics = train_model(features, contamination=contamination)
    predictions = predict(model, features)
    save_model(model, out / "model.joblib")
    features.to_parquet(out / "features.parquet", index=False)
    predictions.to_csv(out / "predictions.csv", index=False)
    pd.DataFrame([vars(x) for x in batch.quarantined_events]).to_json(out / "quarantine.json", orient="records", indent=2)\n    pd.DataFrame([vars(x) for x in validation.issues]).to_json(\n        out / "validation_issues.json", orient="records", indent=2\n    )
    run_id = log_training_run(model, features.iloc[:, 2:], metrics, experiment_name) if use_mlflow else None
    report = {"source_file": str(input_file), "total_lines": batch.total_lines,
        "parsed_events": batch.successful_events, "parse_failures": batch.failed_events,
        "validated_events": validation.valid_events, "validation_failures": validation.invalid_events,
        "feature_windows": len(features), "model_metrics": metrics, "mlflow_run_id": run_id}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
