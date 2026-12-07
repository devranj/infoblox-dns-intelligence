"""Windowed DNS client behaviour feature engineering."""
from __future__ import annotations

from collections import Counter, defaultdict
import math

import pandas as pd

from infoblox_dns_intelligence.ingestion.models import ParsedDNSEvent

FEATURE_COLUMNS = [
    "query_count",
    "unique_domains",
    "unique_query_types",
    "servfail_count",
    "nxdomain_count",
    "refused_count",
    "failure_ratio",
    "unique_domain_ratio",
    "mean_domain_length",
    "max_domain_length",
    "mean_subdomain_depth",
    "max_subdomain_depth",
    "mean_label_length",
    "max_label_length",
    "mean_qname_entropy",
    "max_qname_entropy",
    "numeric_label_ratio",
    "long_label_ratio",
    "txt_query_ratio",
    "aaaa_query_ratio",
    "repeated_query_ratio",
    "queries_per_second",
]


def _domain_depth(name: str) -> int:
    return max(0, len([part for part in name.rstrip(".").split(".") if part]) - 2)


def _entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = Counter(value.lower())
    size = len(value)
    return -sum((count / size) * math.log2(count / size) for count in counts.values())


def build_client_features(events: list[ParsedDNSEvent], window_seconds: int = 60) -> pd.DataFrame:
    """Aggregate DNS events by client and UTC time window.

    Includes traffic-volume, failure, qname shape, label entropy and tunnelling-oriented
    indicators. These are behavioural features, not verdicts that a query is malicious.
    """
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")
    groups: dict[tuple[str, pd.Timestamp], list[ParsedDNSEvent]] = defaultdict(list)
    for event in events:
        if not event.client_ip:
            continue
        timestamp = pd.Timestamp(event.event_timestamp)
        if timestamp.tzinfo is None:
            raise ValueError("Event timestamps must be timezone-aware")
        timestamp = timestamp.tz_convert("UTC").floor(f"{window_seconds}s")
        groups[(event.client_ip, timestamp)].append(event)

    rows = []
    for (client_ip, window_start), batch in sorted(
        groups.items(), key=lambda item: (item[0][0], item[0][1])
    ):
        names = [event.query_name.lower().rstrip(".") for event in batch]
        query_types = [event.query_type.value for event in batch]
        response_codes = [
            event.response_code.value if event.response_code else "UNKNOWN"
            for event in batch
        ]
        domain_counts = Counter(names)
        total = len(batch)
        servfail, nxdomain, refused = (
            response_codes.count(code) for code in ("SERVFAIL", "NXDOMAIN", "REFUSED")
        )
        domain_lengths = [len(name) for name in names]
        labels = [label for name in names for label in name.split(".") if label]
        label_lengths = [len(label) for label in labels] or [0]
        depths = [_domain_depth(name) for name in names]
        entropies = [_entropy(name) for name in names]
        rows.append(
            {
                "client_ip": client_ip,
                "window_start": window_start.isoformat(),
                "query_count": total,
                "unique_domains": len(domain_counts),
                "unique_query_types": len(set(query_types)),
                "servfail_count": servfail,
                "nxdomain_count": nxdomain,
                "refused_count": refused,
                "failure_ratio": (servfail + nxdomain + refused) / total,
                "unique_domain_ratio": len(domain_counts) / total,
                "mean_domain_length": sum(domain_lengths) / total,
                "max_domain_length": max(domain_lengths),
                "mean_subdomain_depth": sum(depths) / total,
                "max_subdomain_depth": max(depths),
                "mean_label_length": sum(label_lengths) / len(label_lengths),
                "max_label_length": max(label_lengths),
                "mean_qname_entropy": sum(entropies) / total,
                "max_qname_entropy": max(entropies),
                "numeric_label_ratio": sum(label.isdigit() for label in labels)
                / max(1, len(labels)),
                "long_label_ratio": sum(
                    any(len(label) >= 40 for label in name.split(".")) for name in names
                )
                / total,
                "txt_query_ratio": query_types.count("TXT") / total,
                "aaaa_query_ratio": query_types.count("AAAA") / total,
                "repeated_query_ratio": (total - len(domain_counts)) / total,
                "queries_per_second": total / window_seconds,
            }
        )
    return pd.DataFrame(rows, columns=["client_ip", "window_start", *FEATURE_COLUMNS])


def feature_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a validated numeric model matrix in stable column order."""
    missing = sorted(set(FEATURE_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    matrix = frame[FEATURE_COLUMNS].copy()
    matrix = matrix.replace([math.inf, -math.inf], float("nan")).fillna(0.0)
    return matrix.astype("float64")
