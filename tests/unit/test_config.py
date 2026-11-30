
"""Unit tests for platform configuration management."""

from pathlib import Path

import pytest
import yaml

from infoblox_dns_intelligence.config import (
    ConfigurationError,
    _deep_merge,
    load_config,
)


@pytest.fixture
def config_directory(tmp_path: Path) -> Path:
    """Create temporary configuration files for testing."""

    common = {
        "project": {"name": "infoblox-dns-intelligence"},
        "logging": {"level": "INFO"},
        "data": {"source_type": "infoblox_nios"},
        "processing": {"batch_size": 1000},
        "features": {"schema_version": "1.0.0"},
        "model": {
            "algorithm": "isolation_forest",
            "parameters": {"n_estimators": 200},
        },
        "inference": {"online_enabled": False},
        "observability": {"metrics_enabled": True},
    }

    environment = {
        "environment": "dev",
        "aws": {"region": "us-east-1"},
        "storage": {"encryption_enabled": True},
        "sagemaker": {"training_instance_type": "ml.m5.large"},
        "monitoring": {"log_retention_days": 14},
        "security": {"secrets_manager_enabled": True},
    }

    (tmp_path / "common.yaml").write_text(
        yaml.safe_dump(common),
        encoding="utf-8",
    )

    (tmp_path / "dev.yaml").write_text(
        yaml.safe_dump(environment),
        encoding="utf-8",
    )

    return tmp_path


def test_deep_merge_preserves_common_values():
    base = {
        "logging": {"level": "INFO", "format": "json"},
    }
    override = {
        "logging": {"level": "DEBUG"},
    }

    result = _deep_merge(base, override)

    assert result["logging"]["level"] == "DEBUG"
    assert result["logging"]["format"] == "json"


def test_load_dev_configuration(config_directory: Path):
    config = load_config("dev", config_directory)

    assert config["environment"] == "dev"
    assert config["aws"]["region"] == "us-east-1"
    assert config["model"]["algorithm"] == "isolation_forest"
    assert config["logging"]["level"] == "INFO"


def test_environment_override(config_directory: Path):
    common_file = config_directory / "common.yaml"

    common = yaml.safe_load(common_file.read_text(encoding="utf-8"))
    common["logging"]["level"] = "WARNING"

    common_file.write_text(
        yaml.safe_dump(common),
        encoding="utf-8",
    )

    environment_file = config_directory / "dev.yaml"

    environment = yaml.safe_load(
        environment_file.read_text(encoding="utf-8")
    )
    environment["logging"] = {"level": "DEBUG"}

    environment_file.write_text(
        yaml.safe_dump(environment),
        encoding="utf-8",
    )

    config = load_config("dev", config_directory)

    assert config["logging"]["level"] == "DEBUG"


def test_reject_unsupported_environment(config_directory: Path):
    with pytest.raises(ConfigurationError):
        load_config("testing", config_directory)


def test_reject_missing_common_file(tmp_path: Path):
    with pytest.raises(ConfigurationError):
        load_config("dev", tmp_path)


def test_reject_environment_mismatch(config_directory: Path):
    environment_file = config_directory / "dev.yaml"

    environment_file.write_text(
        yaml.safe_dump({
            "environment": "staging",
            "aws": {"region": "us-east-1"},
        }),
        encoding="utf-8",
    )

    with pytest.raises(ConfigurationError):
        load_config("dev", config_directory)


def test_reject_missing_aws_region(config_directory: Path):
    environment_file = config_directory / "dev.yaml"

    environment = yaml.safe_load(
        environment_file.read_text(encoding="utf-8")
    )
    environment["aws"]["region"] = ""

    environment_file.write_text(
        yaml.safe_dump(environment),
        encoding="utf-8",
    )

    with pytest.raises(ConfigurationError):
        load_config("dev", config_directory)
