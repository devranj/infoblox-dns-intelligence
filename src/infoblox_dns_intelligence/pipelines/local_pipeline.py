"""End-to-end local DNS intelligence pipeline."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from infoblox_dns_intelligence.data_engineering.event_validator import validate_event_batch
from infoblox_dns_intelligence.feature_engineering.aggregator import build_client_features
from infoblox_dns_intelligence.ingestion.raw_reader import ingest_bind_file
from infoblox_dns_intelligence.ml.model import predict, save_model, train_model
from infoblox_dns_intelligence.ml.tracking import log_training_run


def run_pipeline(
    input_file: str | Path,
    output_dir: str | Path,
    window_seconds: int = 60,
    contamination: float = 0.01,
    use_mlflow: bool = False,
    experiment_name: str = "infoblox-dns-intelligence",
) -> dict[str, Any]:
    """Run file ingestion, validation, feature engineering, training and scoring."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    batch = ingest_bind_file(input_file)
    validation = validate_event_batch(batch.events)
    features = build_client_features(validation.validated_events, window_seconds)
    if len(features) < 10:
        raise ValueError(
            f"Only {len(features)} feature windows produced; need at least 10. "
            "Supply more diverse DNS events or reduce the window size."
        )

    model, metrics = train_model(features, contamination=contamination)
    predictions = predict(model, features)
    save_model(model, output / "model.joblib")
    features.to_parquet(output / "features.parquet", index=False)
    predictions.to_csv(output / "predictions.csv", index=False)

    pd.DataFrame([vars(item) for item in batch.quarantined_events]).to_json(
        output / "quarantine.json", orient="records", indent=2
    )
    pd.DataFrame([vars(issue) for issue in validation.issues]).to_json(
        output / "validation_issues.json", orient="records", indent=2
    )
    run_id = (
        log_training_run(model, features.iloc[:, 2:], metrics, experiment_name)
        if use_mlflow
        else None
    )
    report = {
        "source_file": str(input_file),
        "total_lines": batch.total_lines,
        "parsed_events": batch.successful_events,
        "parse_failures": batch.failed_events,
        "validated_events": validation.valid_events,
        "validation_failures": validation.invalid_events,
        "feature_windows": len(features),
        "model_metrics": metrics,
        "mlflow_run_id": run_id,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
