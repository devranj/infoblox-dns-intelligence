from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from infoblox_dns_intelligence.feature_engineering.aggregator import build_client_features
from infoblox_dns_intelligence.ingestion.models import DNSQueryType, ParsedDNSEvent
from infoblox_dns_intelligence.ml.model import save_model, train_model
from infoblox_dns_intelligence.serving.api import create_app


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
    feature = features.iloc[0].to_dict()
    response = client.post("/predict", json={"instances": [feature]})

    assert response.status_code == 200
    prediction = response.json()["predictions"][0]
    assert prediction["client_ip"] == feature["client_ip"]
    assert prediction["prediction"] in {-1, 1}
    assert isinstance(prediction["is_anomaly"], bool)
    assert prediction["model_type"] == "isolation_forest"


def test_predict_returns_503_without_model(tmp_path):
    client = TestClient(create_app(tmp_path / "missing.joblib"))
    assert client.get("/health").json()["status"] == "not_ready"
    assert client.post("/predict", json={"instances": []}).status_code == 422
