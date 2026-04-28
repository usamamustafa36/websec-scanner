"""
Configuration models for WordPress QA Scanner.

Uses Pydantic v2 for robust validation, serialization, and environment variable support.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator
from pydantic_settings import BaseSettings


class AuthConfig(BaseModel):
    """WordPress authentication configuration."""

    enabled: bool = False
    wp_admin_url: str = "/wp-admin"
    username: str = ""
    password: str = ""
    login_selectors: dict[str, str] = Field(
        default_factory=lambda: {
            "username_field": "#user_login",
            "password_field": "#user_pass",
            "submit_button": "#wp-submit",
            "login_success_indicator": "#wpadminbar",
        }
    )

    @model_validator(mode="after")
    def validate_credentials(self) -> "AuthConfig":
        """Validate that username and password are provided if auth is enabled."""
        if self.enabled and (not self.username or not self.password):
            raise ValueError("Username and password are required when auth is enabled")
        return self


class ViewportConfig(BaseModel):
    """Browser viewport configuration."""

    width: int = Field(default=1920, ge=320, le=3840)
    height: int = Field(default=1080, ge=480, le=2160)


class RulesConfig(BaseModel):
    """Rule engine configuration."""

    enabled: list[str] = Field(
        default_factory=lambda: ["*"],
        description="List of rule IDs to enable. Use '*' for all rules.",
    )
    disabled: list[str] = Field(
        default_factory=list,
        description="List of rule IDs to disable. Takes precedence over enabled.",
    )
    severity_threshold: str = Field(
        default="INFO",
        description="Minimum severity to report. One of: INFO, LOW, MEDIUM, HIGH, CRITICAL",
    )

    @field_validator("severity_threshold")
    @classmethod
    def validate_severity(cls, v: str) -> str:
        valid = {"INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"}
        if v.upper() not in valid:
            raise ValueError(f"severity_threshold must be one of {valid}")
        return v.upper()


class OutputConfig(BaseModel):
    """Output and reporting configuration."""

    directory: Path = Field(default=Path("./wp-qa-reports"))
    formats: list[str] = Field(
        default_factory=lambda: ["json", "html", "csv"],
        description="Output formats to generate",
    )
    include_evidence: bool = Field(
        default=True,
        description="Capture screenshots, DOM snapshots, console logs",
    )
    evidence_on_issue_only: bool = Field(
        default=False,
        description="Only capture evidence when issues are found",
    )
    max_highlight_elements: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum elements to highlight per screenshot",
    )

    @field_validator("formats")
    @classmethod
    def validate_formats(cls, v: list[str]) -> list[str]:
        valid = {"json", "html", "csv"}
        for fmt in v:
            if fmt.lower() not in valid:
                raise ValueError(f"Invalid format '{fmt}'. Must be one of {valid}")
        return [f.lower() for f in v]


class ScanConfig(BaseModel):
    """Main scan configuration model."""

    target_url: HttpUrl
    pages: list[str] = Field(
        default_factory=lambda: ["/"],
        description="List of paths to scan relative to target_url",
    )
    timeout_ms: int = Field(default=30000, ge=5000, le=120000)
    viewport: ViewportConfig = Field(default_factory=ViewportConfig)
    mobile_viewport: ViewportConfig = Field(
        default_factory=lambda: ViewportConfig(width=375, height=812)
    )
    check_mobile: bool = Field(
        default=True,
        description="Also test mobile viewport",
    )
    wait_for_idle_ms: int = Field(
        default=2000,
        ge=0,
        le=10000,
        description="Wait for network idle after page load",
    )
    user_agent: str | None = Field(
        default=None,
        description="Custom user agent string",
    )
    auth: AuthConfig = Field(default_factory=AuthConfig)
    rules: RulesConfig = Field(default_factory=RulesConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    headless: bool = Field(default=True, description="Run browser in headless mode")
    debug: bool = Field(default=False, description="Enable debug logging")

    @property
    def base_url(self) -> str:
        """Get base URL as string."""
        return str(self.target_url).rstrip("/")


class ScanConfigLoader:
    """Load and validate scan configuration from YAML/JSON files."""

    @staticmethod
    def load(config_path: str | Path) -> ScanConfig:
        """
        Load configuration from a YAML or JSON file.

        Args:
            config_path: Path to the configuration file

        Returns:
            Validated ScanConfig instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config is invalid
        """
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")

        with open(path) as f:
            if path.suffix in (".yaml", ".yml"):
                data = yaml.safe_load(f)
            else:
                import json
                data = json.load(f)

        # Apply environment variable overrides
        data = ScanConfigLoader._apply_env_overrides(data)

        return ScanConfig(**data)

    @staticmethod
    def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
        """Apply environment variable overrides to configuration."""
        env_mappings = {
            "WP_QA_TARGET_URL": "target_url",
            "WP_QA_USERNAME": ("auth", "username"),
            "WP_QA_PASSWORD": ("auth", "password"),
            "WP_QA_HEADLESS": "headless",
            "WP_QA_DEBUG": "debug",
        }

        for env_var, path in env_mappings.items():
            value = os.environ.get(env_var)
            if value is not None:
                if isinstance(path, tuple):
                    # Nested path
                    current = data
                    for key in path[:-1]:
                        current = current.setdefault(key, {})
                    current[path[-1]] = ScanConfigLoader._parse_env_value(value)
                else:
                    data[path] = ScanConfigLoader._parse_env_value(value)

        return data

    @staticmethod
    def _parse_env_value(value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        # Boolean
        if value.lower() in ("true", "1", "yes"):
            return True
        if value.lower() in ("false", "0", "no"):
            return False
        # Integer
        if value.isdigit():
            return int(value)
        return value

    @staticmethod
    def validate_file(config_path: str | Path) -> tuple[bool, list[str]]:
        """
        Validate a configuration file without loading it fully.

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors: list[str] = []
        try:
            ScanConfigLoader.load(config_path)
            return True, []
        except FileNotFoundError as e:
            errors.append(str(e))
        except ValueError as e:
            errors.append(f"Validation error: {e}")
        except yaml.YAMLError as e:
            errors.append(f"YAML parse error: {e}")
        except Exception as e:
            errors.append(f"Unexpected error: {e}")

        return False, errors
