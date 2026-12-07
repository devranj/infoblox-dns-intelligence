"""Root-level SageMaker inference handlers."""
from scripts.sagemaker_inference import input_fn, model_fn, output_fn, predict_fn

__all__ = ["input_fn", "model_fn", "output_fn", "predict_fn"]
