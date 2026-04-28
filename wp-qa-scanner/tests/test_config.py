"""Tests for configuration parsing and validation."""

import pytest
import os
from pathlib import Path

from wp_qa_scanner.config import (
    ScanConfig,
    ScanConfigLoader,
    AuthConfig,
    ViewportConfig,
    RulesConfig,
    OutputConfig,
)


class TestScanConfig:
    """Tests for ScanConfig model."""

    def test_minimal_config(self):
        """Test creating config with minimal required fields."""
        config = ScanConfig(target_url="https://example.com")
        
        assert str(config.target_url) == "https://example.com/"
        assert config.pages == ["/"]
        assert config.timeout_ms == 30000
        assert config.headless is True

    def test_full_config(self, sample_config_dict):
        """Test creating config with all fields."""
        config = ScanConfig(**sample_config_dict)
        
        assert str(config.target_url) == "https://example.com/"
        assert config.pages == ["/", "/about/"]
        assert config.viewport.width == 1920
        assert config.mobile_viewport.width == 375

    def test_invalid_url(self):
        """Test that invalid URL raises validation error."""
        with pytest.raises(ValueError):
            ScanConfig(target_url="not-a-url")

    def test_timeout_bounds(self):
        """Test timeout validation bounds."""
        # Too low
        with pytest.raises(ValueError):
            ScanConfig(target_url="https://example.com", timeout_ms=1000)
        
        # Too high
        with pytest.raises(ValueError):
            ScanConfig(target_url="https://example.com", timeout_ms=200000)

    def test_base_url_property(self):
        """Test base_url property removes trailing slash."""
        config = ScanConfig(target_url="https://example.com/")
        assert config.base_url == "https://example.com"


class TestAuthConfig:
    """Tests for AuthConfig model."""

    def test_disabled_auth(self):
        """Test auth config when disabled."""
        auth = AuthConfig(enabled=False)
        assert auth.enabled is False
        assert auth.username == ""

    def test_enabled_requires_credentials(self):
        """Test that enabled auth requires username and password."""
        with pytest.raises(ValueError):
            AuthConfig(enabled=True, username="", password="")

    def test_valid_enabled_auth(self):
        """Test valid enabled auth config."""
        auth = AuthConfig(
            enabled=True,
            username="admin",
            password="secret",
        )
        assert auth.enabled is True
        assert auth.username == "admin"


class TestViewportConfig:
    """Tests for ViewportConfig model."""

    def test_default_viewport(self):
        """Test default viewport values."""
        viewport = ViewportConfig()
        assert viewport.width == 1920
        assert viewport.height == 1080

    def test_custom_viewport(self):
        """Test custom viewport values."""
        viewport = ViewportConfig(width=1440, height=900)
        assert viewport.width == 1440
        assert viewport.height == 900

    def test_viewport_bounds(self):
        """Test viewport dimension bounds."""
        with pytest.raises(ValueError):
            ViewportConfig(width=100)  # Too small


class TestRulesConfig:
    """Tests for RulesConfig model."""

    def test_default_all_enabled(self):
        """Test that all rules are enabled by default."""
        rules = RulesConfig()
        assert "*" in rules.enabled
        assert rules.disabled == []

    def test_severity_threshold_validation(self):
        """Test severity threshold validation."""
        rules = RulesConfig(severity_threshold="HIGH")
        assert rules.severity_threshold == "HIGH"
        
        with pytest.raises(ValueError):
            RulesConfig(severity_threshold="INVALID")


class TestOutputConfig:
    """Tests for OutputConfig model."""

    def test_default_formats(self):
        """Test default output formats."""
        output = OutputConfig()
        assert "json" in output.formats
        assert "html" in output.formats

    def test_format_validation(self):
        """Test format validation."""
        with pytest.raises(ValueError):
            OutputConfig(formats=["json", "invalid"])


class TestScanConfigLoader:
    """Tests for configuration loading."""

    def test_load_yaml(self, sample_config_yaml):
        """Test loading configuration from YAML file."""
        config = ScanConfigLoader.load(sample_config_yaml)
        
        assert str(config.target_url) == "https://example.com/"
        assert config.headless is True

    def test_load_nonexistent_file(self):
        """Test that loading nonexistent file raises error."""
        with pytest.raises(FileNotFoundError):
            ScanConfigLoader.load("nonexistent.yaml")

    def test_validate_valid_config(self, sample_config_yaml):
        """Test validating a valid configuration file."""
        is_valid, errors = ScanConfigLoader.validate_file(sample_config_yaml)
        
        assert is_valid is True
        assert errors == []

    def test_validate_invalid_config(self, tmp_path):
        """Test validating an invalid configuration file."""
        config_path = tmp_path / "invalid.yaml"
        config_path.write_text("target_url: not-a-url")
        
        is_valid, errors = ScanConfigLoader.validate_file(config_path)
        
        assert is_valid is False
        assert len(errors) > 0

    def test_env_override_target_url(self, sample_config_yaml, monkeypatch):
        """Test that environment variable overrides config value."""
        monkeypatch.setenv("WP_QA_TARGET_URL", "https://override.com")
        
        config = ScanConfigLoader.load(sample_config_yaml)
        
        assert "override.com" in str(config.target_url)
