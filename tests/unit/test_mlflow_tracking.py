import pytest


def test_mlflow_tracking_creates_a_run(tmp_path, monkeypatch):
    pytest.importorskip("mlflow")
    import mlflow
    import pandas as pd
    from datetime import datetime, timedelta, timezone

    from infoblox_dns_intelligence.feature_engineering.aggregator import build_client_features
    from infoblox_dns_intelligence.ingestion.models import DNSQueryType, ParsedDNSEvent
    from infoblox_dns_intelligence.ml.model import train_model
    from infoblox_dns_intelligence.ml.tracking import log_training_run

    tracking_uri = (tmp_path / "tracking").as_uri()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", tracking_uri)
    events = [
        ParsedDNSEvent(
            event_id=str(index),
            event_timestamp=datetime.now(timezone.utc) - timedelta(seconds=index),
            client_ip=f"10.0.0.{index % 15 + 1}",
            query_name=f"host{index % 9}.example.com",
            query_type=DNSQueryType.A,
        )
        for index in range(450)
    ]
    features = build_client_features(events, 10)
    model, metrics = train_model(features, contamination=0.05)
    run_id = log_training_run(
        model, features.iloc[:, 2:], metrics, "tracking-test"
    )
    assert run_id
    assert len(mlflow.search_runs(experiment_names=["tracking-test"])) == 1
