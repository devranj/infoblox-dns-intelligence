"""Build a SageMaker Pipeline for repeatable DNS model training and registration."""
from __future__ import annotations

from typing import Any


def build_training_pipeline(
    *,
    role_arn: str,
    training_data_uri: str,
    pipeline_name: str = "infoblox-dns-training",
    model_package_group: str = "infoblox-dns-models",
    region: str = "us-east-1",
    instance_type: str = "ml.m5.large",
    output_path: str | None = None,
    default_bucket: str | None = None,
) -> Any:
    """Create a training and manual-registration pipeline; does not deploy an endpoint."""
    try:
        import boto3
        from sagemaker.inputs import TrainingInput
        from sagemaker.sklearn.estimator import SKLearn
        from sagemaker.workflow.parameters import ParameterString
        from sagemaker.workflow.pipeline import Pipeline
        from sagemaker.workflow.pipeline_context import PipelineSession
        from sagemaker.workflow.step_collections import RegisterModel
        from sagemaker.workflow.steps import TrainingStep
    except ImportError as exc:
        raise RuntimeError("Install cloud dependencies: pip install -e '.[cloud]'.") from exc

    session = PipelineSession(
        boto_session=boto3.Session(region_name=region),
        default_bucket=default_bucket,
    )
    data_uri = ParameterString(name="TrainingDataUri", default_value=training_data_uri)
    estimator = SKLearn(
        entry_point="scripts/sagemaker_train.py",
        source_dir=".",
        role=role_arn,
        instance_type=instance_type,
        instance_count=1,
        framework_version="1.9-0",
        py_version="py3",
        hyperparameters={"contamination": 0.01, "n-estimators": 200, "random-state": 42},
        output_path=output_path,
        sagemaker_session=session,
        base_job_name="infoblox-dns-train",
    )
    train_step = TrainingStep(
        name="TrainDnsIsolationForest",
        estimator=estimator,
        inputs={"train": TrainingInput(s3_data=data_uri, content_type="application/x-parquet")},
    )
    register_step = RegisterModel(
        name="RegisterDnsModel",
        estimator=estimator,
        model_data=train_step.properties.ModelArtifacts.S3ModelArtifacts,
        content_types=["application/json"],
        response_types=["application/json"],
        inference_instances=["ml.m5.large", "ml.m5.xlarge"],
        transform_instances=["ml.m5.large"],
        model_package_group_name=model_package_group,
        approval_status="PendingManualApproval",
    )
    return Pipeline(
        name=pipeline_name,
        parameters=[data_uri],
        steps=[train_step, register_step],
        sagemaker_session=session,
    )
