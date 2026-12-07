# Terraform bootstrap

This module provisions:
- A versioned, encrypted, public-access-blocked S3 bucket for DNS data and model artifacts.
- A GitHub Actions OIDC role with access to that bucket, SageMaker pipeline operations under the project prefix, and PassRole permission limited to the supplied SageMaker execution role.
- A SageMaker Model Registry package group named by model_package_group_name (defaults to infoblox-dns-models).

Prerequisites:
- AWS account and configured credentials for the initial Terraform apply.
- GitHub OIDC provider registered in the account (issuer https://token.actions.githubusercontent.com, audience sts.amazonaws.com).
- Existing SageMaker execution role with permissions to read training input, write model artifacts, run SageMaker training jobs, write CloudWatch training logs, pull the SageMaker Scikit-learn container from ECR, and register model packages (`sagemaker:CreateModelPackage` and `sagemaker:DescribeModelPackageGroup`).
- Globally unique S3 bucket name.

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan \
  -var='dns_data_bucket_name=YOUR-UNIQUE-BUCKET' \
  -var='github_repository=devranj/infoblox-dns-intelligence' \
  -var='github_oidc_provider_arn=arn:aws:iam::ACCOUNT:oidc-provider/token.actions.githubusercontent.com' \
  -var='sagemaker_execution_role_arn=arn:aws:iam::ACCOUNT:role/YOUR-SAGEMAKER-EXECUTION-ROLE'
```

Apply only after reviewing the plan. The OIDC trust is restricted to the repository main branch, pull-request context, and the GitHub Actions environment named `aws-ml`. The SageMaker workflow uses that environment, so create it in GitHub and add deployment protection rules before use. Configure these environment variables: `AWS_GITHUB_ACTIONS_ROLE_ARN`, `AWS_REGION`, `SAGEMAKER_EXECUTION_ROLE_ARN`, `SAGEMAKER_DEFAULT_BUCKET`, and optionally `MLFLOW_TRACKING_URI`. The workflow uses GitHub OIDC short-lived credentials; do not store long-lived AWS access keys in GitHub secrets. The Terraform module intentionally does not create a public endpoint or enable automatic model deployment. Do not commit tfstate, credentials or production DNS logs.
