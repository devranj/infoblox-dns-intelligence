
"""DNS telemetry ingestion package."""

from infoblox_dns_intelligence.ingestion.raw_reader import (
    IngestionBatch,
    QuarantinedEvent,
    RawDNSIngestionError,
    ingest_bind_file,
)

__all__ = [
    "IngestionBatch",
    "QuarantinedEvent",
    "RawDNSIngestionError",
    "ingest_bind_file",
]

