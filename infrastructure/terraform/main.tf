terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}
provider "aws" { region = var.aws_region }
data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "dns_data" {
  bucket        = var.dns_data_bucket_name
  force_destroy = false
  tags = merge(var.tags, {
    Name        = var.dns_data_bucket_name
    Environment = var.environment
  })
}
resource "aws_s3_bucket_versioning" "dns_data" {
  bucket = aws_s3_bucket.dns_data.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "dns_data" {
  bucket = aws_s3_bucket.dns_data.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
resource "aws_s3_bucket_public_access_block" "dns_data" {
  bucket                  = aws_s3_bucket.dns_data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_lifecycle_configuration" "dns_data" {
  bucket = aws_s3_bucket.dns_data.id
  rule {
    id     = "abort-incomplete-multipart"
    status = "Enabled"
    filter {}
    abort_incomplete_multipart_upload { days_after_initiation = 7 }
  }
}
data "aws_iam_policy_document" "github_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [var.github_oidc_provider_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringLike"
      variable = "token.actions.githubusercontent.com:sub"
      values = [
        "repo:${var.github_repository}:ref:refs/heads/main",
        "repo:${var.github_repository}:environment:aws-ml",
        "repo:${var.github_repository}:pull_request"
      ]
    }
  }
}
resource "aws_iam_role" "github_ci" {
  name               = "${var.name_prefix}-github-ci"
  assume_role_policy = data.aws_iam_policy_document.github_assume_role.json
  tags               = var.tags
}
data "aws_iam_policy_document" "github_ci" {
  statement {
    sid       = "DataBucketList"
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [aws_s3_bucket.dns_data.arn]
  }
  statement {
    sid       = "DataBucketObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload"]
    resources = ["${aws_s3_bucket.dns_data.arn}/*"]
  }
  statement {
    sid = "SageMakerPipelineOperations"
    actions = [
      "sagemaker:CreatePipeline", "sagemaker:UpdatePipeline",
      "sagemaker:DescribePipeline", "sagemaker:StartPipelineExecution",
      "sagemaker:DescribePipelineExecution", "sagemaker:ListPipelineExecutions"
    ]
    resources = ["arn:aws:sagemaker:${var.aws_region}:${data.aws_caller_identity.current.account_id}:pipeline/${var.name_prefix}-*"]
  }
  statement {
    sid       = "PassSageMakerExecutionRole"
    actions   = ["iam:PassRole"]
    resources = [var.sagemaker_execution_role_arn]
    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["sagemaker.amazonaws.com"]
    }
  }
}
resource "aws_iam_role_policy" "github_ci" {
  name   = "${var.name_prefix}-github-ci"
  role   = aws_iam_role.github_ci.id
  policy = data.aws_iam_policy_document.github_ci.json
}
