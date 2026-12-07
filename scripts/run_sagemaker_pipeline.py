"""Create/update and execute the SageMaker training pipeline."""
import argparse
import os

from infoblox_dns_intelligence.pipelines.sagemaker_pipeline import build_training_pipeline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--training-data-uri", default=os.getenv("TRAINING_DATA_URI"))
    parser.add_argument("--role-arn", default=os.getenv("SAGEMAKER_EXECUTION_ROLE_ARN"))
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "us-east-1"))
    parser.add_argument("--pipeline-name", default=os.getenv("PIPELINE_NAME", "infoblox-dns-training"))
    parser.add_argument("--default-bucket", default=os.getenv("SAGEMAKER_DEFAULT_BUCKET"))
    parser.add_argument("--mlflow-tracking-uri", default=os.getenv("MLFLOW_TRACKING_URI"))
    args = parser.parse_args()
    if not args.training_data_uri or not args.role_arn:
        parser.error(
            "--training-data-uri and --role-arn (or their environment variables) are required"
        )
    pipeline = build_training_pipeline(
        role_arn=args.role_arn,
        training_data_uri=args.training_data_uri,
        pipeline_name=args.pipeline_name,
        region=args.region,
        default_bucket=args.default_bucket,
        mlflow_tracking_uri=args.mlflow_tracking_uri,
    )
    pipeline.upsert(role_arn=args.role_arn)
    execution = pipeline.start(execution_display_name="dns-training-manual")
    print(execution.arn)


if __name__ == "__main__":
    main()
