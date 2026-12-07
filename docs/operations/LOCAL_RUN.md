# Local execution

## Build and score a sample DNS dataset

```bash
python -m pip install -e ".[dev]"
python scripts/generate_sample_data.py --events 10000
python scripts/run_pipeline.py --input data/sample_dns.log --output artifacts
```

The pipeline produces:
- `features.parquet`
- `predictions.csv`
- `model.joblib`
- `quarantine.json`
- `validation_issues.json`
- `report.json`

Synthetic data is for pipeline verification only. It does not establish detection accuracy on production Infoblox telemetry.

## Run model inference over HTTP

```bash
MODEL_PATH=artifacts/model.joblib uvicorn infoblox_dns_intelligence.serving.api:app --host 127.0.0.1 --port 8080
```

Use GET /health for readiness and POST /predict with JSON shaped as `{"instances": [feature_record, ...]}`. Each feature record must match `contracts/dns_feature_record.schema.json`.

## MLflow

Start a private local tracking server:

```bash
pip install -e ".[mlops,dev]"
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

Set MLFLOW_TRACKING_URI and run `python scripts/run_pipeline.py --input data/sample_dns.log --mlflow`.

## ArcSight CEF export

Create a CEF file from anomalous predictions:

```bash
python scripts/export_arcsight_cef.py --input artifacts/predictions.csv --output artifacts/arcsight_anomalies.cef
```

To send, set ARCSIGHT_HOST and optionally ARCSIGHT_PORT, then add `--send`. TLS and certificate verification are enabled by default. Verify the receiver's framing and CEF parser using a non-production listener first.

## AWS SageMaker

Install the cloud extra, upload a feature Parquet file to S3, and launch the manual SageMaker DNS Model Training workflow. The GitHub OIDC role, SageMaker execution role, default S3 bucket and region must be configured as repository/environment variables. Model packages are registered pending manual approval; no endpoint deployment is triggered automatically.
