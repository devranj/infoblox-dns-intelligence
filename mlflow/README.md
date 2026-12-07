# MLflow Tracking

For local development:

```bash
pip install -e ".[mlops,dev]"
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

Set MLFLOW_TRACKING_URI=http://127.0.0.1:5000 and run:

```bash
python scripts/generate_sample_data.py --events 10000
python scripts/run_pipeline.py --input data/sample_dns.log --mlflow
```

For SageMaker training, set MLFLOW_TRACKING_URI in the training job environment. The training image installs the dependencies in the repository requirements.txt. Use a private MLflow endpoint reachable from the training VPC. For shared deployment, use an encrypted S3 artifact bucket and a managed relational backend store. Do not expose the tracking server publicly; configure TLS, authentication, private networking and host restrictions.
