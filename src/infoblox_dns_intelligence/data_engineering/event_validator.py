
"""
DNS event validation and data quality management.

Validates canonical DNS events before they enter downstream
data engineering and feature engineering pipelines.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from infoblox_dns_intelligence.ingestion.models import ParsedDNSEvent


@dataclass
class EventValidationIssue:
    """Describes a validation issue associated with an event."""

    event_id: str | None
    issue_code: str
    issue_message: str
    severity: str = "ERROR"


@dataclass
class EventValidationResult:
    """Contains the outcome of DNS event validation."""

    total_events: int = 0
    valid_events: int = 0
    invalid_events: int = 0
    validated_events: list[ParsedDNSEvent] = field(default_factory=list)
    issues: list[EventValidationIssue] = field(default_factory=list)


def validate_dns_event(
    event: ParsedDNSEvent | dict[str, Any],
) -> ParsedDNSEvent:
    """
    Validate one DNS event against the canonical Pydantic model.

    Args:
        event: Parsed DNS event or dictionary representation.

    Returns:
        Validated ParsedDNSEvent.

    Raises:
        ValidationError: If the event violates the canonical model.
    """

    if isinstance(event, ParsedDNSEvent):
        return ParsedDNSEvent.model_validate(event.model_dump())

    if not isinstance(event, dict):
        raise TypeError("DNS event must be a ParsedDNSEvent or dictionary")

    return ParsedDNSEvent.model_validate(event)


def validate_event_batch(
    events: list[ParsedDNSEvent | dict[str, Any]],
) -> EventValidationResult:
    """
    Validate a collection of DNS events.

    Checks:
    - Canonical model compliance.
    - Duplicate event identifiers.
    - Future timestamps.
    - Missing or invalid core event fields.

    Invalid events are excluded from the validated collection.
    """

    result = EventValidationResult(
        total_events=len(events)
    )

    seen_event_ids: set[str] = set()

    for index, event in enumerate(events):

        event_id = (
            event.event_id
            if isinstance(event, ParsedDNSEvent)
            else event.get("event_id")
            if isinstance(event, dict)
            else None
        )

        try:
            validated_event = validate_dns_event(event)

            if validated_event.event_id in seen_event_ids:
                result.invalid_events += 1
                result.issues.append(
                    EventValidationIssue(
                        event_id=validated_event.event_id,
                        issue_code="DUPLICATE_EVENT_ID",
                        issue_message=(
                            "Duplicate event identifier found "
                            f"at batch position {index}."
                        ),
                    )
                )
                continue

            seen_event_ids.add(validated_event.event_id)

            now = datetime.now(timezone.utc)

            if validated_event.event_timestamp > now:
                result.invalid_events += 1
                result.issues.append(
                    EventValidationIssue(
                        event_id=validated_event.event_id,
                        issue_code="FUTURE_EVENT_TIMESTAMP",
                        issue_message=(
                            "Event timestamp is later than the "
                            "current UTC time."
                        ),
                    )
                )
                continue

            result.validated_events.append(validated_event)
            result.valid_events += 1

        except ValidationError as exc:
            result.invalid_events += 1

            result.issues.append(
                EventValidationIssue(
                    event_id=event_id,
                    issue_code="SCHEMA_VALIDATION_FAILED",
                    issue_message=str(exc),
                )
            )

        except (TypeError, ValueError, AttributeError) as exc:
            result.invalid_events += 1

            result.issues.append(
                EventValidationIssue(
                    event_id=event_id,
                    issue_code="INVALID_EVENT",
                    issue_message=str(exc),
                )
            )

    return result
