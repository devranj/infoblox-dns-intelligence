"""Create/update and execute the SageMaker training pipeline."""
import argparse
import os
from infoblox_dns_intelligence.pipelines.sagemaker_pipeline import build_training_pipeline

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--training-data-uri",default=os.getenv("TRAINING_DATA_URI"),required=False)
    p.add_argument("--role-arn",default=os.getenv("SAGEMAKER_EXECUTION_ROLE_ARN"),required=False)
    p.add_argument("--region",default=os.getenv("AWS_REGION","us-east-1"))
    p.add_argument("--pipeline-name",default="infoblox-dns-training")
    a=p.parse_args()
    if not a.training_data_uri or not a.role_arn:
        p.error("--training-data-uri and --role-arn (or corresponding environment variables) are required")
    pipeline=build_training_pipeline(role_arn=a.role_arn,training_data_uri=a.training_data_uri,
        pipeline_name=a.pipeline_name,region=a.region)
    pipeline.upsert(role_arn=a.role_arn)
    execution=pipeline.start(execution_display_name="dns-training-manual")
    print(execution.arn)
if __name__=="__main__": main()
