"""Windowed DNS client behaviour feature engineering."""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import timezone
import math
import pandas as pd
from infoblox_dns_intelligence.ingestion.models import ParsedDNSEvent

FEATURE_COLUMNS = [
    "query_count", "unique_domains", "unique_query_types", "servfail_count",
    "nxdomain_count", "refused_count", "failure_ratio", "unique_domain_ratio",
    "mean_domain_length", "max_domain_length", "mean_subdomain_depth",
    "txt_query_ratio", "aaaa_query_ratio", "repeated_query_ratio",
    "queries_per_second",
]

def _domain_depth(name: str) -> int:
    return max(0, len([p for p in name.rstrip(".").split(".") if p]) - 2)

def build_client_features(events: list[ParsedDNSEvent], window_seconds: int = 60) -> pd.DataFrame:
    """Aggregate events by client IP and UTC time window."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")
    groups: dict[tuple[str, pd.Timestamp], list[ParsedDNSEvent]] = defaultdict(list)
    for event in events:
        if not event.client_ip:
            continue
        ts = pd.Timestamp(event.event_timestamp)
        if ts.tzinfo is None:
            raise ValueError("Event timestamps must be timezone-aware")
        ts = ts.tz_convert("UTC").floor(f"{window_seconds}s")
        groups[(event.client_ip, ts)].append(event)
    rows = []
    for (client_ip, window_start), batch in sorted(groups.items(), key=lambda x: (x[0][0], x[0][1])):
        names = [e.query_name.lower().rstrip(".") for e in batch]
        types = [e.query_type.value for e in batch]
        codes = [(e.response_code.value if e.response_code else "UNKNOWN") for e in batch]
        counts = Counter(names)
        n = len(batch)
        servfail, nxdomain, refused = (codes.count(x) for x in ("SERVFAIL", "NXDOMAIN", "REFUSED"))
        lengths = [len(x) for x in names]
        rows.append({
            "client_ip": client_ip, "window_start": window_start.isoformat(),
            "query_count": n, "unique_domains": len(counts),
            "unique_query_types": len(set(types)), "servfail_count": servfail,
            "nxdomain_count": nxdomain, "refused_count": refused,
            "failure_ratio": (servfail+nxdomain+refused)/n,
            "unique_domain_ratio": len(counts)/n,
            "mean_domain_length": sum(lengths)/n, "max_domain_length": max(lengths),
            "mean_subdomain_depth": sum(_domain_depth(x) for x in names)/n,
            "txt_query_ratio": types.count("TXT")/n, "aaaa_query_ratio": types.count("AAAA")/n,
            "repeated_query_ratio": (n-len(counts))/n,
            "queries_per_second": n/window_seconds,
        })
    return pd.DataFrame(rows, columns=["client_ip","window_start",*FEATURE_COLUMNS])

def feature_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a validated numeric model matrix in stable column order."""
    missing = sorted(set(FEATURE_COLUMNS)-set(frame.columns))
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    matrix = frame[FEATURE_COLUMNS].copy()
    matrix = matrix.replace([math.inf, -math.inf], float("nan")).fillna(0.0)
    return matrix.astype("float64")
