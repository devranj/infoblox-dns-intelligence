
"""
Central configuration management for Infoblox DNS Intelligence.

Loads common and environment-specific YAML configuration,
merges settings and validates the resulting configuration.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml


SUPPORTED_ENVIRONMENTS = {"dev", "staging", "production"}

REQUIRED_SECTIONS = {
    "project",
    "logging",
    "data",
    "processing",
    "features",
    "model",
    "inference",
    "observability",
    "environment",
    "aws",
    "storage",
    "sagemaker",
    "monitoring",
    "security",
}


class ConfigurationError(Exception):
    """Raised when platform configuration is missing or invalid."""


def _load_yaml_file(file_path: Path) -> dict[str, Any]:
    """Load a YAML file and validate its root structure."""

    if not file_path.is_file():
        raise ConfigurationError(
            f"Configuration file not found: {file_path}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            content = yaml.safe_load(file)
    except yaml.YAMLError as exc:
        raise ConfigurationError(
            f"Invalid YAML in {file_path}: {exc}"
        ) from exc
    except OSError as exc:
        raise ConfigurationError(
            f"Unable to read configuration file: {file_path}"
        ) from exc

    if not isinstance(content, dict):
        raise ConfigurationError(
            f"Configuration root must be a YAML mapping: {file_path}"
        )

    return content


def _deep_merge(
    base: dict[str, Any],
    override: dict[str, Any],
) -> dict[str, Any]:
    """
    Recursively merge environment configuration over common settings.

    Environment-specific scalar values and lists replace common values.
    Nested mappings are merged recursively.
    """

    result = deepcopy(base)

    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)

    return result


def _validate_config(
    config: dict[str, Any],
    environment: str,
) -> None:
    """Validate mandatory configuration sections and key settings."""

    missing_sections = REQUIRED_SECTIONS - config.keys()

    if missing_sections:
        missing = ", ".join(sorted(missing_sections))
        raise ConfigurationError(
            f"Missing required configuration sections: {missing}"
        )

    if config["environment"] != environment:
        raise ConfigurationError(
            f"Environment mismatch: expected '{environment}', "
            f"received '{config['environment']}'"
        )

    mapping_sections = (
        "project",
        "logging",
        "data",
        "processing",
        "features",
        "model",
        "inference",
        "observability",
        "aws",
        "storage",
        "sagemaker",
        "monitoring",
        "security",
    )

    for section in mapping_sections:
        if not isinstance(config.get(section), dict):
            raise ConfigurationError(
                f"Configuration section '{section}' must be a mapping."
            )

    if not config["aws"].get("region"):
        raise ConfigurationError("AWS region must be configured.")

    if not config["model"].get("algorithm"):
        raise ConfigurationError("Model algorithm must be configured.")

    if not isinstance(config["model"].get("parameters"), dict):
        raise ConfigurationError(
            "Model parameters must be a mapping."
        )


def load_config(
    environment: str,
    config_directory: str | Path | None = None,
) -> dict[str, Any]:
    """
    Load and validate the consolidated platform configuration.

    Args:
        environment: Target environment: dev, staging or production.
        config_directory: Optional path to the YAML configuration folder.

    Returns:
        Consolidated configuration dictionary.

    Raises:
        ConfigurationError: If the environment or configuration is invalid.
    """

    if not isinstance(environment, str) or not environment.strip():
        raise ConfigurationError("A valid environment must be provided.")

    environment = environment.strip().lower()

    if environment not in SUPPORTED_ENVIRONMENTS:
        raise ConfigurationError(
            f"Unsupported environment '{environment}'. "
            f"Supported environments: {sorted(SUPPORTED_ENVIRONMENTS)}"
        )

    if config_directory is None:
        repository_root = Path(__file__).resolve().parents[2]
        config_directory = repository_root / "config"

    config_path = Path(config_directory).resolve()

    common_config = _load_yaml_file(config_path / "common.yaml")

    environment_config = _load_yaml_file(
        config_path / f"{environment}.yaml"
    )

    merged_config = _deep_merge(
        common_config,
        environment_config,
    )

    _validate_config(merged_config, environment)

    return merged_config
