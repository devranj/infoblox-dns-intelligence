# Local execution

```bash
python -m pip install -e ".[dev]"
python scripts/generate_sample_data.py --events 10000
python scripts/run_pipeline.py --input data/sample_dns.log --output artifacts
```

Outputs: features.parquet, predictions.csv, model.joblib, quarantine.json, and report.json.

For MLflow tracking install the mlops extra, start a private MLflow tracking server (see mlflow/README.md), set MLFLOW_TRACKING_URI, then add --mlflow.

For AWS training:
1. Install the cloud extra.
2. Upload a feature Parquet file to S3.
3. Set the GitHub environment variables AWS_GITHUB_ACTIONS_ROLE_ARN, AWS_REGION, SAGEMAKER_EXECUTION_ROLE_ARN and SAGEMAKER_DEFAULT_BUCKET.
4. Run the SageMaker DNS Model Training workflow from the main branch with the S3 feature URI.

The SageMaker role needs permissions to read training input, write model artifacts, run training jobs and register model packages. Model packages are registered as PendingManualApproval; no endpoint is deployed automatically.
