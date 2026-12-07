# Terraform bootstrap

This module provisions a versioned, encrypted, public-access-blocked S3 data bucket and a GitHub Actions OIDC role with data-bucket access.

Prerequisites:
- AWS account and configured credentials for the initial Terraform apply.
- GitHub OIDC provider already registered in the account (issuer `https://token.actions.githubusercontent.com`, audience `sts.amazonaws.com`).
- Globally unique bucket name.

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan -var='dns_data_bucket_name=YOUR-UNIQUE-BUCKET' -var='github_repository=devranj/infoblox-dns-intelligence' -var='github_oidc_provider_arn=arn:aws:iam::ACCOUNT:oidc-provider/token.actions.githubusercontent.com'
```

Apply only after reviewing the plan. The GitHub role is deliberately scoped to the data bucket; it does not grant SageMaker deployment permissions. Add a separate, environment-protected deployment role and narrowly scoped policies before enabling cloud deployment workflows. Do not commit tfstate or credentials.
