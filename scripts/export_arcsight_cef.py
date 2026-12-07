"""Export anomaly predictions as CEF and optionally send to an ArcSight syslog listener."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd

from infoblox_dns_intelligence.integrations.arcsight.cef import prediction_to_cef, send_cef


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Predictions CSV from the DNS pipeline")
    parser.add_argument("--output", default="artifacts/arcsight_anomalies.cef")
    parser.add_argument("--send", action="store_true", help="Send to an ArcSight TCP/TLS syslog listener")
    parser.add_argument("--host", default=os.getenv("ARCSIGHT_HOST"))
    parser.add_argument("--port", type=int, default=int(os.getenv("ARCSIGHT_PORT", "6514")))
    parser.add_argument("--no-tls", action="store_true", help="Use plain TCP only when explicitly required")
    parser.add_argument("--no-verify-tls", action="store_true", help="Disable certificate verification (not recommended)")
    args = parser.parse_args()

    predictions = pd.read_csv(args.input)
    if "is_anomaly" not in predictions.columns:
        parser.error("Input CSV must contain an is_anomaly column")
    anomalies = predictions[
        predictions["is_anomaly"].astype(str).str.lower().isin({"true", "1", "yes"})
    ]
    messages = [
        prediction_to_cef(row)
        for row in anomalies.to_dict(orient="records")
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(messages) + ("\n" if messages else ""), encoding="utf-8")
    print(f"Exported {len(messages)} anomaly events to {output}")

    if args.send:
        if not args.host:
            parser.error("--host or ARCSIGHT_HOST is required with --send")
        for message in messages:
            send_cef(
                message,
                args.host,
                args.port,
                use_tls=not args.no_tls,
                verify_tls=not args.no_verify_tls,
            )
        print(f"Sent {len(messages)} CEF events to {args.host}:{args.port}")


if __name__ == "__main__":
    main()
