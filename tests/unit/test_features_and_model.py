from datetime import datetime, timedelta, timezone

from infoblox_dns_intelligence.feature_engineering.aggregator import (
    FEATURE_COLUMNS,
    build_client_features,
)
from infoblox_dns_intelligence.ingestion.models import (
    DNSQueryType,
    DNSResponseCode,
    ParsedDNSEvent,
)
from infoblox_dns_intelligence.ml.model import load_model, predict, save_model, train_model


def _event(index: int, client_ip: str) -> ParsedDNSEvent:
    codes = [DNSResponseCode.NOERROR, DNSResponseCode.NXDOMAIN, DNSResponseCode.SERVFAIL]
    return ParsedDNSEvent(
        event_id=f"event-{index}",
        event_timestamp=datetime.now(timezone.utc) - timedelta(seconds=index),
        client_ip=client_ip,
        query_name=f"node-{index % 7}.sub.example.com",
        query_type=DNSQueryType.TXT if index % 9 == 0 else DNSQueryType.A,
        response_code=codes[index % len(codes)],
    )


def test_feature_aggregation_model_train_save_load_predict(tmp_path):
    events = [
        _event(index, f"10.0.0.{(index // 3) % 20 + 1}")
        for index in range(600)
    ]
    features = build_client_features(events, window_seconds=10)
    assert set(FEATURE_COLUMNS).issubset(features.columns)
    assert features["servfail_count"].sum() > 0
    assert features["nxdomain_count"].sum() > 0

    model, metrics = train_model(features, contamination=0.05)
    assert metrics["training_rows"] == float(len(features))
    model_path = save_model(model, tmp_path / "model.joblib")
    restored = load_model(model_path)
    scored = predict(restored, features)

    assert len(scored) == len(features)
    assert scored["is_anomaly"].dtype == bool
    assert scored["anomaly_score"].notna().all()
