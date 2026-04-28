"""Pytest configuration and fixtures."""

import pytest
from pathlib import Path


@pytest.fixture
def sample_config_dict():
    """Sample configuration dictionary for testing."""
    return {
        "target_url": "https://example.com",
        "pages": ["/", "/about/"],
        "timeout_ms": 30000,
        "viewport": {"width": 1920, "height": 1080},
        "mobile_viewport": {"width": 375, "height": 812},
        "headless": True,
        "auth": {
            "enabled": False,
        },
        "rules": {
            "enabled": ["*"],
            "disabled": [],
            "severity_threshold": "INFO",
        },
        "output": {
            "directory": "./test-output",
            "formats": ["json"],
        },
    }


@pytest.fixture
def sample_config_yaml(tmp_path, sample_config_dict):
    """Create a sample YAML config file."""
    import yaml
    
    config_path = tmp_path / "config.yaml"
    with open(config_path, "w") as f:
        yaml.dump(sample_config_dict, f)
    
    return config_path


@pytest.fixture
def output_dir(tmp_path):
    """Temporary output directory for tests."""
    output = tmp_path / "output"
    output.mkdir()
    return output
