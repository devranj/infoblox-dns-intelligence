from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from infoblox_dns_intelligence.feature_engineering.aggregator import build_client_features
from infoblox_dns_intelligence.ingestion.models import DNSQueryType, ParsedDNSEvent
from infoblox_dns_intelligence.ml.model import save_model, train_model
from infoblox_dns_intelligence.serving.api import create_app


def _feature_record():
    return {
        "client_ip": "10.0.0.1",
        "window_start": "2026-12-08T00:00:00+00:00",
        "query_count": 3,
        "unique_domains": 2,
        "unique_query_types": 1,
        "servfail_count": 0,
        "nxdomain_count": 0,
        "refused_count": 0,
        "failure_ratio": 0.0,
        "unique_domain_ratio": 0.67,
        "mean_domain_length": 12.0,
        "max_domain_length": 15.0,
        "mean_subdomain_depth": 1.0,
        "max_subdomain_depth": 1.0,
        "mean_label_length": 4.0,
        "max_label_length": 7.0,
        "mean_qname_entropy": 3.5,
        "max_qname_entropy": 3.9,
        "numeric_label_ratio": 0.0,
        "long_label_ratio": 0.0,
        "txt_query_ratio": 0.0,
        "aaaa_query_ratio": 0.0,
        "repeated_query_ratio": 0.33,
        "queries_per_second": 0.05,
    }


def test_health_and_predict_endpoint(tmp_path):
    events = [
        ParsedDNSEvent(
            event_id=f"evt-{index}",
            event_timestamp=datetime.now(timezone.utc) - timedelta(seconds=index),
            client_ip=f"10.20.0.{(index // 3) % 20 + 1}",
            query_name=f"node-{index % 8}.example.internal",
            query_type=DNSQueryType.TXT if index % 10 == 0 else DNSQueryType.A,
        )
        for index in range(600)
    ]
    features = build_client_features(events, 10)
    model, _ = train_model(features, contamination=0.05)
    model_path = save_model(model, tmp_path / "model.joblib")
    client = TestClient(create_app(model_path))

    assert client.get("/health").json()["status"] == "ready"
    response = client.post("/predict", json={"instances": [features.iloc[0].to_dict()]})

    assert response.status_code == 200
    prediction = response.json()["predictions"][0]
    assert prediction["client_ip"] == features.iloc[0]["client_ip"]
    assert prediction["prediction"] in {-1, 1}
    assert isinstance(prediction["is_anomaly"], bool)
    assert prediction["model_type"] == "isolation_forest"


def test_predict_returns_503_without_model(tmp_path):
    client = TestClient(create_app(tmp_path / "missing.joblib"))
    assert client.get("/health").json()["status"] == "not_ready"
    response = client.post("/predict", json={"instances": [_feature_record()]})
    assert response.status_code == 503
