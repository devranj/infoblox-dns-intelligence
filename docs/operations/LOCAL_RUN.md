# Local execution

```bash
python -m pip install -e ".[dev]"
python scripts/generate_sample_data.py --events 10000
python scripts/run_pipeline.py --input data/sample_dns.log --output artifacts
```

Outputs: `features.parquet`, `predictions.csv`, `model.joblib`, `quarantine.json`, and `report.json`.

For MLflow tracking install `pip install -e ".[mlops]"`, start a private MLflow tracking server (see [MLflow README](../../mlflow/README.md)), set `MLFLOW_TRACKING_URI`, then add `--mlflow`.

For AWS training, install `pip install -e ".[cloud]"`, upload a feature Parquet file to S3, and run `python scripts/run_sagemaker_pipeline.py --training-data-uri s3://BUCKET/path/features.parquet --role-arn arn:aws:iam::ACCOUNT:role/SageMakerExecutionRole`. The role needs SageMaker pipeline/training/model-package permissions and access to the input/output S3 locations. Registration is pending manual approval; no endpoint is deployed automatically.
