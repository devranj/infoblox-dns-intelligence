# Terraform bootstrap

This module provisions a versioned, encrypted, public-access-blocked S3 data bucket and a GitHub Actions OIDC role. The GitHub role receives access to this bucket and permission to upsert/start SageMaker Pipelines under the configured name prefix; it can pass only the separately managed SageMaker execution role.

Prerequisites:
- AWS account and configured credentials for the initial Terraform apply.
- GitHub OIDC provider already registered in the account (issuer `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`).
- Existing SageMaker execution role with permissions to read training input, write model artifacts, train the configured job and register model packages.
- Globally unique bucket name.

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

Apply only after reviewing the plan. The OIDC trust is restricted to the repository's main branch and pull-request context. The module intentionally does not create a public endpoint or enable automatic model deployment. Do not commit tfstate or credentials.
