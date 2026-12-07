"""CEF event serialization and secure ArcSight syslog transport."""
from __future__ import annotations
import socket
import ssl
from typing import Any
from infoblox_dns_intelligence.ml.model import predict

def _escape(value: Any) -> str:
    return str(value).replace("\\", "\\\\").replace("=", "\\=").replace("|", "\\|").replace("\n", " ").replace("\r", " ")

def prediction_to_cef(record: dict[str, Any], severity: int = 5) -> str:
    """Convert one anomaly result into a CEF event; only call for detections."""
    score = float(record.get("anomaly_score", 0.0))
    client = _escape(record.get("client_ip", "unknown"))
    window = _escape(record.get("window_start", "unknown"))
    event_id = _escape(record.get("event_id", f"{client}-{window}"))
    name = "DNS behavioural anomaly"
    ext = (f"src={client} cs1={score:.6f} cs1Label=anomalyScore "
           f"cs2={window} cs2Label=windowStart externalId={event_id} "
           f"deviceVendor=Infoblox deviceProduct=DNS-Intelligence")
    return f"CEF:0|Kodestree|Infoblox DNS Intelligence|0.1.0|DNS-ANOMALY|{name}|{max(0,min(10,severity))}|{ext}"

def send_cef(event: str, host: str, port: int = 6514, use_tls: bool = True,
             timeout: float = 5.0, verify_tls: bool = True) -> None:
    """Send a CEF record to a TCP/TLS syslog listener (RFC 6587 framing)."""
    context = ssl.create_default_context() if verify_tls else ssl._create_unverified_context()
    raw = socket.create_connection((host, port), timeout=timeout)
    try:
        conn = context.wrap_socket(raw, server_hostname=host) if use_tls else raw
        payload = event.encode("utf-8")
        conn.sendall(str(len(payload)).encode("ascii") + b" " + payload)
        conn.close()
    finally:
        try:
            raw.close()
        except OSError:
            pass
