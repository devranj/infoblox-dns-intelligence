# MLflow Tracking

For local development:

```bash
pip install -e ".[dev]" "mlflow>=2.17,<4.0"
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

Set `MLFLOW_TRACKING_URI=http://127.0.0.1:5000` and run `python scripts/run_pipeline.py --input data/sample_dns.log --mlflow`.

For shared AWS deployment, use a private network endpoint, an encrypted S3 bucket for artifacts, and a managed relational backend store. Do not expose the tracking server publicly. Do not use the permissive Docker default in a production deployment; configure host allow-lists, authentication via a trusted reverse proxy, TLS, IAM/network controls and a persistent backend.
