"""Generate deterministic synthetic BIND query logs for development and tests."""
from __future__ import annotations
import argparse
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

def generate(path: str, events: int = 5000, seed: int = 42) -> None:
    if events <= 0:\n        raise ValueError("events must be positive")\n    rng = random.Random(seed); start = datetime.now(timezone.utc)-timedelta(seconds=events * 2 + 60)
    clients = [f"10.10.0.{i}" for i in range(10,30)]
    domains = ["example.com", "internal.corp", "office.example.com", "api.example.net", "cdn.example.org"]
    types = ["A","AAAA","MX","TXT","CNAME"]
    lines=[]
    for i in range(events):
        ts=start+timedelta(seconds=i*2)
        client=rng.choice(clients); domain=rng.choice(domains); qtype=rng.choices(types,weights=[50,20,5,5,20])[0]
        if i % 97 == 0:
            client="10.10.0.250"; domain="".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(35))+".suspicious.test"; qtype="TXT"
        line=f"{ts.strftime('%d-%b-%Y %H:%M:%S')}: client @0x1234 {client}#53000 (resolver): query: {domain} IN {qtype}"
        if i % 41 == 0: line += " status: SERVFAIL"
        elif i % 29 == 0: line += " status: NXDOMAIN"
        lines.append(line)
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text("\n".join(lines)+"\n", encoding="utf-8")
if __name__ == "__main__":
    p=argparse.ArgumentParser(); p.add_argument("--output",default="data/sample_dns.log"); p.add_argument("--events",type=int,default=5000); p.add_argument("--seed",type=int,default=42); a=p.parse_args()
    generate(a.output,a.events,a.seed); print(f"Wrote {a.events} events to {a.output}")
