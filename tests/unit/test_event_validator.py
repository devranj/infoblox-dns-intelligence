
"""Unit tests for DNS event validation."""

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from infoblox_dns_intelligence.data_engineering.event_validator import (
    validate_dns_event,
    validate_event_batch,
)
from infoblox_dns_intelligence.ingestion.models import ParsedDNSEvent

@pytest.fixture
def valid_event() -> dict:
    """Return a valid canonical DNS event."""

    return {
        "event_id": "dns-event-001",
        "event_timestamp": datetime.now(timezone.utc).isoformat(),
        "client_ip": "192.168.1.10",
        "resolver_ip": "192.168.1.1",
        "query_name": "example.com",
        "query_type": "A",
        "response_code": None,
        "response_ip": None,
        "source_type": "infoblox_nios",
        "source_format": "syslog",
        "raw_message": "Sample BIND DNS query",
        "event_metadata": {},
    }

def test_validate_valid_dns_event(valid_event: dict):
    event = validate_dns_event(valid_event)

    assert isinstance(event, ParsedDNSEvent)
    assert event.event_id == "dns-event-001"
    assert event.query_name == "example.com"

def test_reject_invalid_client_ip(valid_event: dict):
    valid_event["client_ip"] = "999.999.999.999"

    with pytest.raises(ValidationError):
        validate_dns_event(valid_event)

def test_reject_missing_event_id(valid_event: dict):
    valid_event.pop("event_id")

    with pytest.raises(ValidationError):
        validate_dns_event(valid_event)

def test_reject_naive_timestamp(valid_event: dict):
    valid_event["event_timestamp"] = "2026-11-29T10:15:30"

    with pytest.raises(ValidationError):
        validate_dns_event(valid_event)

def test_reject_unknown_query_type(valid_event: dict):
    valid_event["query_type"] = "INVALID_TYPE"

    with pytest.raises(ValidationError):
        validate_dns_event(valid_event)

def test_validate_ipv6_address(valid_event: dict):
    valid_event["client_ip"] = "2001:db8::10"

    event = validate_dns_event(valid_event)

    assert event.client_ip == "2001:db8::10"

def test_batch_validation_accepts_valid_events(valid_event: dict):
    result = validate_event_batch([valid_event])

    assert result.total_events == 1
    assert result.valid_events == 1
    assert result.invalid_events == 0

def test_batch_validation_rejects_duplicate_event_ids(
    valid_event: dict,
):
    duplicate = valid_event.copy()

    result = validate_event_batch([valid_event, duplicate])

    assert result.total_events == 2
    assert result.valid_events == 1
    assert result.invalid_events == 1
    assert result.issues[0].issue_code == "DUPLICATE_EVENT_ID"

def test_batch_validation_rejects_future_timestamp(
    valid_event: dict,
):
    valid_event["event_timestamp"] = (
        datetime.now(timezone.utc) + timedelta(days=1)
    ).isoformat()

    result = validate_event_batch([valid_event])

    assert result.valid_events == 0
    assert result.invalid_events == 1
    assert result.issues[0].issue_code == "FUTURE_EVENT_TIMESTAMP"

def test_batch_validation_handles_invalid_event():
    result = validate_event_batch(
        [{"event_id": "invalid-event"}]
    )

    assert result.total_events == 1
    assert result.valid_events == 0
    assert result.invalid_events == 1
    assert result.issues[0].issue_code == "SCHEMA_VALIDATION_FAILED"

def test_batch_validation_handles_non_dictionary_input():
    result = validate_event_batch([None])

    assert result.total_events == 1
    assert result.invalid_events == 1
    assert result.issues[0].issue_code == "INVALID_EVENT"
