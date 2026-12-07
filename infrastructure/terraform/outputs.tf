output "dns_data_bucket_name" {
  value = aws_s3_bucket.dns_data.bucket
}

output "dns_data_bucket_arn" {
  value = aws_s3_bucket.dns_data.arn
}

output "github_ci_role_arn" {
  value = aws_iam_role.github_ci.arn
}

output "model_package_group_name" {
  value = aws_sagemaker_model_package_group.dns.model_package_group_name
}
