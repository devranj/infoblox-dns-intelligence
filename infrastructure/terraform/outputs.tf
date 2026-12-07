output "dns_data_bucket_name" { value = aws_s3_bucket.dns_data.bucket }
output "dns_data_bucket_arn" { value = aws_s3_bucket.dns_data.arn }
output "github_ci_role_arn" { value = aws_iam_role.github_ci.arn }
