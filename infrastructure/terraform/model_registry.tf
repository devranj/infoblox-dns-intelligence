resource "aws_sagemaker_model_package_group" "dns" {
  model_package_group_name        = var.model_package_group_name
  model_package_group_description = "Versioned DNS client behaviour anomaly models."
  tags                            = var.tags
}
