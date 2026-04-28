"""
Base rule class for WordPress QA Scanner.

All rules must inherit from BaseRule and implement the check() method.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.evidence.collector import EvidenceCollector
from wp_qa_scanner.models import Issue, IssueCategory, Severity, Reproducibility, Evidence


@dataclass
class ScanContext:
    """
    Context passed to rules during scanning.

    Contains all information needed for rule execution.
    """

    url: str
    base_url: str
    page_path: str
    viewport: str  # 'desktop' or 'mobile'
    viewport_width: int
    viewport_height: int
    evidence_collector: EvidenceCollector
    is_authenticated: bool = False
    is_admin: bool = False
    extra_data: dict = field(default_factory=dict)


class BaseRule(ABC):
    """
    Abstract base class for all WordPress QA rules.

    Subclasses must define class attributes and implement check().

    Example:
        class MyRule(BaseRule):
            rule_id = "WP001"
            name = "My Rule"
            category = IssueCategory.THEME
            default_severity = Severity.MEDIUM
            description = "Checks for something"
            remediation_template = "Fix by doing X"

            async def check(self, page, context):
                # Implementation
                return []
    """

    # Required class attributes - must be overridden
    rule_id: str
    name: str
    category: IssueCategory
    default_severity: Severity
    description: str
    remediation_template: str

    # Optional attributes
    tags: list[str] = []
    requires_auth: bool = False
    requires_admin: bool = False

    def __init__(self, severity_override: Severity | None = None):
        """
        Initialize rule with optional severity override.

        Args:
            severity_override: Override the default severity for this rule
        """
        self.severity = severity_override or self.default_severity

    @abstractmethod
    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """
        Execute the rule check.

        Args:
            page: Playwright page object for DOM inspection
            context: Scan context with URL, viewport, and evidence collector

        Returns:
            List of Issue objects for any problems found
        """
        pass

    def create_issue(
        self,
        url: str,
        description: str,
        detection_method: str,
        remediation_hint: str | None = None,
        selector: str | None = None,
        selectors: list[str] | None = None,
        severity: Severity | None = None,
        technical_details: str = "",
        reproducibility: Reproducibility = Reproducibility.ALWAYS,
        evidence: Evidence | None = None,
        viewport: str = "desktop",
    ) -> Issue:
        """
        Create an Issue object with rule metadata pre-filled.

        Args:
            url: URL where issue was found
            description: User-facing description
            detection_method: How the issue was detected
            remediation_hint: Fix guidance (uses template if not provided)
            selector: CSS selector of affected element
            selectors: List of CSS selectors for multiple affected elements
            severity: Override severity for this specific issue
            technical_details: Additional technical info
            reproducibility: How reliably the issue reproduces
            evidence: Captured evidence (defaults to empty Evidence)
            viewport: Viewport where detected

        Returns:
            Configured Issue object
        """
        return Issue(
            rule_id=self.rule_id,
            rule_name=self.name,
            category=self.category,
            severity=severity or self.severity,
            affected_url=url,
            affected_selector=selector,
            affected_selectors=selectors or [],
            detection_method=detection_method,
            reproducibility=reproducibility,
            description=description,
            technical_details=technical_details,
            remediation_hint=remediation_hint or self.remediation_template,
            evidence=evidence or Evidence(),
            viewport=viewport,
        )

    async def should_run(self, page: "Page", context: ScanContext) -> bool:
        """
        Check if this rule should run in the current context.

        Override this method to add custom preconditions.

        Args:
            page: Playwright page
            context: Scan context

        Returns:
            True if rule should execute, False to skip
        """
        # Check authentication requirements
        if self.requires_auth and not context.is_authenticated:
            return False
        if self.requires_admin and not context.is_admin:
            return False
        return True

    @classmethod
    def get_info(cls) -> dict:
        """Get rule metadata as dictionary."""
        return {
            "rule_id": cls.rule_id,
            "name": cls.name,
            "category": cls.category.value,
            "default_severity": cls.default_severity.value,
            "description": cls.description,
            "tags": cls.tags,
            "requires_auth": cls.requires_auth,
            "requires_admin": cls.requires_admin,
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.rule_id}: {self.name}>"
