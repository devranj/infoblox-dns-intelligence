
"""
BIND DNS query log parser.

Extracts structured DNS events from BIND-style query log messages.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

from infoblox_dns_intelligence.ingestion.models import (
    DNSQueryType,
    ParsedDNSEvent,
)


TIMESTAMP_PATTERN = re.compile(
    r"(?P<timestamp>\d{1,2}-[A-Za-z]{3}-\d{4}\s+"
    r"\d{2}:\d{2}:\d{2}(?:\.\d+)?)"
)

QUERY_PATTERN = re.compile(
    r"client\s+@?\S+\s+"
    r"(?P<client_ip>\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]+)"
    r"(?:#\d+)?"
    r"\s+\([^)]+\):\s+"
    r"(?P<operation>query|response):\s+"
    r"(?P<query_name>\S+)\s+"
    r"(?P<query_class>IN|CH|HS)\s+"
    r"(?P<query_type>[A-Za-z0-9]+)",
    re.IGNORECASE,
)


RESOLVER_PATTERN = re.compile(
    r"resolver\s+(?P<resolver_ip>\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]+)",
    re.IGNORECASE,
)

RESPONSE_CODE_PATTERN = re.compile(
    r"\b(rcode|response code|status):\s*(?P<rcode>[A-Za-z]+)",
    re.IGNORECASE,
)

RESPONSE_IP_PATTERN = re.compile(
    r"\b(?:address|answer):\s*(?P<response_ip>"
    r"\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]+)",
    re.IGNORECASE,
)


def _event_id(raw_message: str) -> str:
    """Generate a deterministic identifier from the raw event."""

    return hashlib.sha256(
        raw_message.encode("utf-8")
    ).hexdigest()


def _parse_timestamp(raw_message: str) -> datetime:
    """Extract and normalize a BIND timestamp to UTC."""

    match = TIMESTAMP_PATTERN.search(raw_message)

    if not match:
        raise ValueError("Timestamp not found in BIND log message")

    timestamp_text = match.group("timestamp")

    formats = (
        "%d-%b-%Y %H:%M:%S.%f",
        "%d-%b-%Y %H:%M:%S",
    )

    for timestamp_format in formats:
        try:
            parsed = datetime.strptime(
                timestamp_text,
                timestamp_format,
            )

            # BIND timestamps without an offset are treated as UTC
            # only when the source timezone has been configured as UTC.
            return parsed.replace(tzinfo=timezone.utc)

        except ValueError:
            continue

    raise ValueError(f"Unsupported timestamp: {timestamp_text}")


def _normalize_query_type(value: str) -> DNSQueryType:
    """Normalize DNS query types."""

    try:
        return DNSQueryType(value.upper())
    except ValueError:
        return DNSQueryType.OTHER


def parse_bind_query_log(
    raw_message: str,
    source_type: str = "infoblox_nios",
) -> ParsedDNSEvent:
    """
    Parse a BIND-style DNS query log message.

    Args:
        raw_message: Raw BIND query log message.
        source_type: Originating DNS platform.

    Returns:
        Validated ParsedDNSEvent.

    Raises:
        ValueError: If required event information cannot be extracted.
    """

    if not isinstance(raw_message, str) or not raw_message.strip():
        raise ValueError("Raw DNS log message cannot be empty")

    timestamp = _parse_timestamp(raw_message)

    query_match = QUERY_PATTERN.search(raw_message)

    if not query_match:
        raise ValueError(
            "Unable to extract client IP and DNS query information"
        )

    resolver_match = RESOLVER_PATTERN.search(raw_message)
    response_code_match = RESPONSE_CODE_PATTERN.search(raw_message)
    response_ip_match = RESPONSE_IP_PATTERN.search(raw_message)

    query_type = _normalize_query_type(
        query_match.group("query_type")
    )

    metadata: dict[str, Any] = {
        "operation": query_match.group("operation").lower(),
        "query_class": query_match.group("query_class").upper(),
    }

    response_code = None

    if response_code_match:
        metadata["response_code_raw"] = response_code_match.group("rcode")

    response_ip = None

    if response_ip_match:
        response_ip = response_ip_match.group("response_ip")

    return ParsedDNSEvent(
        event_id=_event_id(raw_message),
        event_timestamp=timestamp,
        client_ip=query_match.group("client_ip"),
        resolver_ip=(
            resolver_match.group("resolver_ip")
            if resolver_match
            else None
        ),
        query_name=query_match.group("query_name"),
        query_type=query_type,
        response_code=response_code,
        response_ip=response_ip,
        source_type=source_type,
        source_format="syslog",
        raw_message=raw_message,
        event_metadata=metadata,
    )
