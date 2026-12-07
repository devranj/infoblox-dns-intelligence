"""Generate deterministic synthetic BIND query logs for local development."""
from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


def generate(path: str | Path, events: int = 5000, seed: int = 42) -> None:
    """Generate historical sample logs with a small, synthetic anomaly population."""
    if events <= 0:
        raise ValueError("events must be positive")

    rng = random.Random(seed)
    start = datetime.now(timezone.utc) - timedelta(seconds=events * 2 + 60)
    clients = [f"10.10.0.{index}" for index in range(10, 30)]
    domains = [
        "example.com",
        "internal.corp",
        "office.example.com",
        "api.example.net",
        "cdn.example.org",
    ]
    query_types = ["A", "AAAA", "MX", "TXT", "CNAME"]
    lines: list[str] = []

    for index in range(events):
        timestamp = start + timedelta(seconds=index * 2)
        client = rng.choice(clients)
        domain = rng.choice(domains)
        query_type = rng.choices(query_types, weights=[50, 20, 5, 5, 20])[0]

        if index % 97 == 0:
            client = "10.10.0.250"
            noisy_label = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(55))
            domain = f"{noisy_label}.suspicious.test"
            query_type = "TXT"

        line = (
            f"{timestamp.strftime('%d-%b-%Y %H:%M:%S')}: client @0x1234 "
            f"{client}#53000 (resolver): query: {domain} IN {query_type}"
        )
        if index % 41 == 0:
            line += " status: SERVFAIL"
        elif index % 29 == 0:
            line += " status: NXDOMAIN"
        lines.append(line)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/sample_dns.log")
    parser.add_argument("--events", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.output, args.events, args.seed)
    print(f"Wrote {args.events} events to {args.output}")


if __name__ == "__main__":
    main()
