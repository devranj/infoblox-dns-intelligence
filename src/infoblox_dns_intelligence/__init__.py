
"""
Infoblox DNS Intelligence Platform.

Enterprise DNS telemetry processing, behavioural analytics,
anomaly detection and security operations integration.
"""

__version__ = "0.1.0"

from infoblox_dns_intelligence.config import (
    ConfigurationError,
    load_config,
)

__all__ = [
    "__version__",
    "ConfigurationError",
    "load_config",
]
