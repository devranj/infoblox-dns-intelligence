variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "dev"
  validation {
    condition     = contains(["dev", "staging", "production"], var.environment)
    error_message = "environment must be dev, staging or production."
  }
}

variable "name_prefix" {
  type    = string
  default = "infoblox-dns"
}

variable "dns_data_bucket_name" {
  type        = string
  description = "Globally unique S3 bucket name for DNS telemetry and model artifacts."
}

variable "github_repository" {
  type        = string
  description = "Repository in owner/name format."
}

variable "github_oidc_provider_arn" {
  type        = string
  description = "ARN of the existing GitHub Actions OIDC provider in this AWS account."
}

variable "sagemaker_execution_role_arn" {
  type        = string
  description = "Existing SageMaker execution role passed to training pipelines."
}

variable "tags" {
  type    = map(string)
  default = { Project = "infoblox-dns-intelligence", ManagedBy = "Terraform" }
}

variable "model_package_group_name" {
  type    = string
  default = "infoblox-dns-models"
}
