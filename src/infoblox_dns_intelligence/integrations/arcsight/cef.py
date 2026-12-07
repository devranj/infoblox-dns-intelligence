"""CEF event serialization and secure ArcSight syslog transport."""
from __future__ import annotations

import socket
import ssl
from typing import Any


def _escape(value: Any) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("=", "\\=")
        .replace("|", "\\|")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def prediction_to_cef(record: dict[str, Any], severity: int = 5) -> str:
    """Convert one anomaly result into a CEF event; publish only investigated detections."""
    score = float(record.get("anomaly_score", 0.0))
    client = _escape(record.get("client_ip", "unknown"))
    window = _escape(record.get("window_start", "unknown"))
    event_id = _escape(record.get("event_id", f"{client}-{window}"))
    extension = (
        f"src={client} cs1={score:.6f} cs1Label=anomalyScore "
        f"cs2={window} cs2Label=windowStart externalId={event_id} "
        "deviceVendor=Infoblox deviceProduct=DNS-Intelligence"
    )
    return (
        "CEF:0|Kodestree|Infoblox DNS Intelligence|0.1.0|DNS-ANOMALY|"
        f"DNS behavioural anomaly|{max(0, min(10, severity))}|{extension}"
    )


def send_cef(
    event: str,
    host: str,
    port: int = 6514,
    use_tls: bool = True,
    timeout: float = 5.0,
    verify_tls: bool = True,
) -> None:
    """Send a CEF record to a TCP/TLS syslog listener using octet-counting framing."""
    raw_socket = socket.create_connection((host, port), timeout=timeout)
    connection = raw_socket
    try:
        if use_tls:
            context = ssl.create_default_context() if verify_tls else ssl._create_unverified_context()
            connection = context.wrap_socket(raw_socket, server_hostname=host)
        payload = event.encode("utf-8")
        connection.sendall(str(len(payload)).encode("ascii") + b" " + payload)
    finally:
        connection.close()
