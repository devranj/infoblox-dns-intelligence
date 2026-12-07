"""CLI entry point for the local DNS intelligence workflow."""
from __future__ import annotations
import argparse
import json
from infoblox_dns_intelligence.pipelines.local_pipeline import run_pipeline

def main() -> None:
    parser = argparse.ArgumentParser(description="Run DNS ingestion, feature engineering and anomaly detection")
    parser.add_argument("--input", required=True, help="Path to BIND DNS query log")
    parser.add_argument("--output", default="artifacts", help="Output directory")
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--contamination", type=float, default=0.01)
    parser.add_argument("--mlflow", action="store_true", help="Enable MLflow tracking")
    parser.add_argument("--experiment", default="infoblox-dns-intelligence")
    args = parser.parse_args()
    result = run_pipeline(args.input, args.output, args.window_seconds, args.contamination, args.mlflow, args.experiment)
    print(json.dumps(result, indent=2))
if __name__ == "__main__":
    main()
