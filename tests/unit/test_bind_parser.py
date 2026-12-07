
"""Unit tests for BIND DNS query log parsing."""

from datetime import timezone

import pytest
from pydantic import ValidationError

from infoblox_dns_intelligence.ingestion.bind_parser import (
    parse_bind_query_log,
)


VALID_BIND_LOG = (
    "29-Nov-2026 10:15:30.123 client @0x7f123456 "
    "192.168.1.10#54321 (example.com): "
    "query: example.com IN A +E(0)K (192.168.1.1)"
)


def test_parse_standard_bind_query():
    event = parse_bind_query_log(VALID_BIND_LOG)

    assert event.client_ip == "192.168.1.10"
    assert event.query_name == "example.com"
    assert event.query_type.value == "A"
    assert event.source_type == "infoblox_nios"
    assert event.source_format == "syslog"


def test_timestamp_is_normalized_to_utc():
    event = parse_bind_query_log(VALID_BIND_LOG)

    assert event.event_timestamp.tzinfo == timezone.utc


def test_query_name_is_normalized():
    log = VALID_BIND_LOG.replace(
        "example.com IN A",
        "EXAMPLE.COM. IN A",
    )

    event = parse_bind_query_log(log)

    assert event.query_name == "example.com"


def test_unknown_query_type_is_retained_as_other():
    log = VALID_BIND_LOG.replace("IN A", "IN TYPE999")

    event = parse_bind_query_log(log)

    assert event.query_type.value == "OTHER"


def test_ipv6_client_address():
    log = VALID_BIND_LOG.replace(
        "192.168.1.10#54321",
        "2001:db8::10#54321",
    )

    event = parse_bind_query_log(log)

    assert event.client_ip == "2001:db8::10"


def test_missing_resolver_information():
    log = VALID_BIND_LOG.replace(
        " (192.168.1.1)",
        "",
    )

    event = parse_bind_query_log(log)

    assert event.resolver_ip is None


def test_invalid_client_ip_is_rejected():
    log = VALID_BIND_LOG.replace(
        "192.168.1.10#54321",
        "999.999.999.999#54321",
    )

    with pytest.raises(ValidationError):
        parse_bind_query_log(log)


def test_missing_timestamp_is_rejected():
    log = VALID_BIND_LOG.replace(
        "29-Nov-2026 10:15:30.123 ",
        "",
    )

    with pytest.raises(ValueError, match="Timestamp not found"):
        parse_bind_query_log(log)


def test_malformed_query_is_rejected():
    log = "29-Nov-2026 10:15:30.123 invalid DNS event"

    with pytest.raises(ValueError, match="Unable to extract"):
        parse_bind_query_log(log)


def test_empty_message_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        parse_bind_query_log("")


def test_event_id_is_deterministic():
    first = parse_bind_query_log(VALID_BIND_LOG)
    second = parse_bind_query_log(VALID_BIND_LOG)

    assert first.event_id == second.event_id


def test_response_code_is_normalized_from_bind_status():
    from infoblox_dns_intelligence.ingestion.models import DNSResponseCode

    raw = (
        "08-Dec-2026 00:00:00: client @0x1234 10.1.2.3#53000 "
        "(resolver): query: suspicious.example.test IN TXT status: SERVFAIL"
    )
    event = parse_bind_query_log(raw)
    assert event.response_code == DNSResponseCode.SERVFAIL
    assert event.event_metadata["response_code_raw"] == "SERVFAIL"
