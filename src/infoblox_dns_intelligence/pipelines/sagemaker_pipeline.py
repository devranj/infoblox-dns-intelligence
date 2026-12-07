"""Build a SageMaker Pipeline for repeatable DNS model training and registration."""
from __future__ import annotations
from typing import Any

def build_training_pipeline(*, role_arn: str, training_data_uri: str,
                            pipeline_name: str = "infoblox-dns-training",
                            model_package_group: str = "infoblox-dns-models",
                            region: str = "us-east-1",
                            instance_type: str = "ml.m5.large",
                            output_path: str | None = None) -> Any:
    """Create an SDK pipeline with a training step and manual-approval registration step.

    Requires the optional cloud dependencies and AWS credentials. This function does not
    start the pipeline or deploy an endpoint.
    """
    try:
        from sagemaker.inputs import TrainingInput
        from sagemaker.sklearn.estimator import SKLearn
        from sagemaker.workflow.pipeline import Pipeline
        from sagemaker.workflow.pipeline_context import PipelineSession
        from sagemaker.workflow.steps import TrainingStep
        from sagemaker.workflow.model_step import ModelStep
        from sagemaker.model import Model
        from sagemaker.workflow.model_step import ModelStep
        from sagemaker.workflow.functions import Join
        from sagemaker.workflow.parameters import ParameterString
        from sagemaker.workflow.step_collections import RegisterModel
    except ImportError as exc:
        raise RuntimeError("Install the cloud extra: pip install -e '.[cloud]'") from exc

    session = PipelineSession(region_name=region)
    data_uri = ParameterString(name="TrainingDataUri", default_value=training_data_uri)
    estimator = SKLearn(
        entry_point="scripts/sagemaker_train.py",
        source_dir=".",
        role=role_arn,
        instance_type=instance_type,
        instance_count=1,
        framework_version="1.2-1",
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
    return Pipeline(name=pipeline_name, parameters=[data_uri], steps=[train_step, register_step],
                    sagemaker_session=session)

def upsert_and_start(pipeline: Any, execution_display_name: str | None = None) -> str:
    """Upsert the pipeline definition and start an execution."""
    pipeline.upsert(role_arn=pipeline.sagemaker_session.boto_session.get_credentials().get_frozen_credentials().access_key if False else None)
    execution = pipeline.start(
        execution_display_name=execution_display_name or "dns-training-run"
    )
    return execution.arn
