
"""Unit tests for raw DNS file ingestion."""

from pathlib import Path

import pytest

from infoblox_dns_intelligence.ingestion.raw_reader import (
    RawDNSIngestionError,
    ingest_bind_file,
)


VALID_LOG = (
    "29-Nov-2026 10:15:30.123 client @0x7f123456 "
    "192.168.1.10#54321 (example.com): "
    "query: example.com IN A +E(0)K (192.168.1.1)"
)

VALID_IPV6_LOG = (
    "29-Nov-2026 10:15:31.123 client @0x7f123456 "
    "2001:db8::10#54321 (example.org): "
    "query: example.org IN AAAA +E(0)K (192.168.1.1)"
)


def create_log_file(
    tmp_path: Path,
    content: str,
    filename: str = "dns.log",
) -> Path:
    """Create a temporary DNS log file."""

    file_path = tmp_path / filename
    file_path.write_text(content, encoding="utf-8")
    return file_path


def test_ingest_valid_bind_file(tmp_path: Path):
    file_path = create_log_file(tmp_path, VALID_LOG)

    batch = ingest_bind_file(file_path)

    assert batch.total_lines == 1
    assert batch.successful_events == 1
    assert batch.failed_events == 0
    assert len(batch.events) == 1
    assert batch.events[0].query_name == "example.com"


def test_ingest_multiple_valid_events(tmp_path: Path):
    content = f"{VALID_LOG}\n{VALID_IPV6_LOG}\n"
    file_path = create_log_file(tmp_path, content)

    batch = ingest_bind_file(file_path)

    assert batch.total_lines == 2
    assert batch.successful_events == 2
    assert batch.failed_events == 0
    assert batch.events[0].client_ip == "192.168.1.10"
    assert batch.events[1].client_ip == "2001:db8::10"


def test_quarantine_malformed_event(tmp_path: Path):
    malformed = "This is not a valid BIND DNS event"
    file_path = create_log_file(
        tmp_path,
        f"{VALID_LOG}\n{malformed}\n",
    )

    batch = ingest_bind_file(file_path)

    assert batch.successful_events == 1
    assert batch.failed_events == 1
    assert len(batch.quarantined_events) == 1
    assert batch.quarantined_events[0].raw_message == malformed
    assert batch.quarantined_events[0].line_number == 2


def test_skip_blank_lines(tmp_path: Path):
    content = f"{VALID_LOG}\n\n   \n{VALID_IPV6_LOG}\n"
    file_path = create_log_file(tmp_path, content)

    batch = ingest_bind_file(file_path)

    assert batch.total_lines == 4
    assert batch.blank_lines == 2
    assert batch.successful_events == 2
    assert batch.failed_events == 0


def test_invalid_ip_is_quarantined(tmp_path: Path):
    invalid_log = VALID_LOG.replace(
        "192.168.1.10#54321",
        "999.999.999.999#54321",
    )
    file_path = create_log_file(tmp_path, invalid_log)

    batch = ingest_bind_file(file_path)

    assert batch.successful_events == 0
    assert batch.failed_events == 1
    assert batch.quarantined_events[0].error_type == "ValidationError"


def test_missing_source_file_raises_error(tmp_path: Path):
    missing_file = tmp_path / "missing.log"

    with pytest.raises(RawDNSIngestionError):
        ingest_bind_file(missing_file)


def test_source_file_is_not_modified(tmp_path: Path):
    file_path = create_log_file(tmp_path, VALID_LOG)
    original_content = file_path.read_text(encoding="utf-8")

    ingest_bind_file(file_path)

    assert file_path.read_text(encoding="utf-8") == original_content


def test_ingestion_preserves_source_filename(tmp_path: Path):
    file_path = create_log_file(
        tmp_path,
        VALID_LOG,
        filename="infoblox-source.log",
    )

    batch = ingest_bind_file(file_path)

    assert batch.source_file == "infoblox-source.log"
