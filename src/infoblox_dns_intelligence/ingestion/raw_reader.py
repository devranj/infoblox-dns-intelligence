
"""
Raw DNS event ingestion service.

Reads BIND log files, parses individual records and separates
valid DNS events from records that require quarantine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from infoblox_dns_intelligence.ingestion.bind_parser import (
    parse_bind_query_log,
)
from infoblox_dns_intelligence.ingestion.models import ParsedDNSEvent


@dataclass
class QuarantinedEvent:
    """Represents a raw event that could not be parsed."""

    line_number: int
    raw_message: str
    error_type: str
    error_message: str


@dataclass
class IngestionBatch:
    """Contains the outcome of processing one raw DNS log file."""

    source_file: str
    total_lines: int = 0
    blank_lines: int = 0
    successful_events: int = 0
    failed_events: int = 0
    events: list[ParsedDNSEvent] = field(default_factory=list)
    quarantined_events: list[QuarantinedEvent] = field(
        default_factory=list
    )


class RawDNSIngestionError(Exception):
    """Raised when a raw DNS source cannot be read."""


def ingest_bind_file(
    file_path: str | Path,
    source_type: str = "infoblox_nios",
    encoding: str = "utf-8",
) -> IngestionBatch:
    """
    Read and process a BIND DNS log file line by line.

    Valid events are returned as ParsedDNSEvent objects.
    Invalid records are retained in the quarantine collection.

    The original source file is never modified.

    Args:
        file_path: Path to the raw BIND log file.
        source_type: Originating DNS platform.
        encoding: Source file encoding.

    Returns:
        IngestionBatch containing parsed and quarantined records.

    Raises:
        RawDNSIngestionError: If the source file cannot be read.
    """

    source_path = Path(file_path)

    if not source_path.is_file():
        raise RawDNSIngestionError(
            f"DNS source file does not exist: {source_path}"
        )

    batch = IngestionBatch(source_file=source_path.name)

    try:
        with source_path.open(
            "r",
            encoding=encoding,
            errors="strict",
        ) as source_file:

            for line_number, raw_line in enumerate(source_file, start=1):
                batch.total_lines += 1

                raw_message = raw_line.strip()

                if not raw_message:
                    batch.blank_lines += 1
                    continue

                try:
                    event = parse_bind_query_log(
                        raw_message=raw_message,
                        source_type=source_type,
                    )

                    batch.events.append(event)
                    batch.successful_events += 1

                except (ValueError, ValidationError) as exc:
                    batch.quarantined_events.append(
                        QuarantinedEvent(
                            line_number=line_number,
                            raw_message=raw_message,
                            error_type=type(exc).__name__,
                            error_message=str(exc),
                        )
                    )

                    batch.failed_events += 1

    except (OSError, UnicodeError) as exc:
        raise RawDNSIngestionError(
            f"Unable to read DNS source file {source_path}: {exc}"
        ) from exc

    return batch
