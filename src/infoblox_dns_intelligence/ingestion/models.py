
"""
Canonical data models for DNS ingestion.

These models represent normalized DNS events before
feature engineering and machine learning processing.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from ipaddress import ip_address
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DNSQueryType(str, Enum):
    A = "A"
    AAAA = "AAAA"
    PTR = "PTR"
    MX = "MX"
    NS = "NS"
    SOA = "SOA"
    SRV = "SRV"
    TXT = "TXT"
    CNAME = "CNAME"
    OTHER = "OTHER"


class DNSResponseCode(str, Enum):
    NOERROR = "NOERROR"
    NXDOMAIN = "NXDOMAIN"
    SERVFAIL = "SERVFAIL"
    REFUSED = "REFUSED"
    FORMERR = "FORMERR"
    NOTIMP = "NOTIMP"
    OTHER = "OTHER"


class ParsedDNSEvent(BaseModel):
    """Normalized DNS event representation."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )

    event_id: str = Field(min_length=1)
    event_timestamp: datetime

    client_ip: str | None = None
    resolver_ip: str | None = None

    query_name: str = Field(min_length=1)
    query_type: DNSQueryType = DNSQueryType.OTHER

    response_code: DNSResponseCode | None = None
    response_ip: str | None = None

    source_type: str = "infoblox_nios"
    source_format: str = "syslog"

    raw_message: str | None = None
    event_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_timestamp")
    @classmethod
    def normalize_timestamp(cls, value: datetime) -> datetime:
        """Ensure timestamps are timezone-aware and normalized to UTC."""

        if value.tzinfo is None:
            raise ValueError("Event timestamp must include timezone information")

        return value.astimezone(timezone.utc)

    @field_validator("client_ip", "resolver_ip", "response_ip")
    @classmethod
    def validate_ip_address(cls, value: str | None) -> str | None:
        """Validate IPv4 and IPv6 addresses."""

        if value is None:
            return None

        return str(ip_address(value))

    @field_validator("query_name")
    @classmethod
    def normalize_query_name(cls, value: str) -> str:
        """Normalize DNS query names."""

        return value.strip().rstrip(".").lower()
