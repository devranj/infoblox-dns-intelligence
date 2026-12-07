"""Optional MLflow experiment tracking integration."""
from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd
    from sklearn.pipeline import Pipeline


def log_training_run(
    model: Pipeline,
    features: pd.DataFrame,
    metrics: dict[str, float],
    experiment_name: str,
    run_name: str | None = None,
) -> str:
    """Log model, parameters, metrics and feature schema to an MLflow run."""
    try:
        import mlflow
        import mlflow.sklearn
    except ImportError as exc:
        raise RuntimeError("MLflow is optional; install the mlops extra.") from exc

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)
    with mlflow.start_run(run_name=run_name) as run:
        estimator = model.named_steps["model"]
        mlflow.log_params(
            {
                "algorithm": "IsolationForest",
                "n_estimators": estimator.n_estimators,
                "contamination": estimator.contamination,
                "random_state": estimator.random_state,
                "feature_count": features.shape[1],
            }
        )
        mlflow.log_metrics(metrics)
        mlflow.log_dict({"feature_columns": list(features.columns)}, "feature_schema.json")
        mlflow.sklearn.log_model(
            model,
            artifact_path="model",
            serialization_format="cloudpickle",
        )
        return run.info.run_id
