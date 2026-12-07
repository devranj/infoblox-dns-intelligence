import json
from pathlib import Path

from infoblox_dns_intelligence.feature_engineering.aggregator import FEATURE_COLUMNS
from infoblox_dns_intelligence.serving.api import DNSFeatureRecord


ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "contracts"


def _load(name: str):
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def test_feature_contract_matches_feature_engineering_columns():
    schema = _load("dns_feature_record.schema.json")
    assert set(FEATURE_COLUMNS).issubset(schema["properties"])
    assert "client_ip" in schema["required"]
    assert "window_start" in schema["required"]
    assert set(FEATURE_COLUMNS).issubset(DNSFeatureRecord.model_fields)


def test_prediction_contract_matches_serving_response_shape():
    schema = _load("prediction_response.schema.json")
    assert set(schema["required"]) == {
        "client_ip", "window_start", "prediction",
        "is_anomaly", "anomaly_score", "model_type",
    }
    assert schema["properties"]["prediction"]["enum"] == [-1, 1]


def test_parsed_event_contract_matches_event_model():
    schema = _load("parsed_dns_event.schema.json")
    assert set(schema["required"]) == {"event_id", "event_timestamp", "query_name"}
    assert "response_code" in schema["properties"]
