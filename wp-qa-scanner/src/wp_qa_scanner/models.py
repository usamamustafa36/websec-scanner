"""
Data models for WordPress QA Scanner issues and findings.

Provides typed, serializable models for issues, evidence, and scan results.
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Issue severity levels."""

    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

    @property
    def numeric_value(self) -> int:
        """Get numeric value for sorting/comparison."""
        return {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}[self.value]

    def __ge__(self, other: "Severity") -> bool:
        return self.numeric_value >= other.numeric_value

    def __gt__(self, other: "Severity") -> bool:
        return self.numeric_value > other.numeric_value

    def __le__(self, other: "Severity") -> bool:
        return self.numeric_value <= other.numeric_value

    def __lt__(self, other: "Severity") -> bool:
        return self.numeric_value < other.numeric_value


class IssueCategory(str, Enum):
    """Categories of WordPress QA issues."""

    THEME = "Theme/Template"
    PLUGIN = "Plugin"
    ACCESSIBILITY = "Accessibility"
    PERFORMANCE = "Performance"
    UX = "User Experience"
    SEO = "SEO"


class Reproducibility(str, Enum):
    """How reliably an issue can be reproduced."""

    ALWAYS = "ALWAYS"
    SOMETIMES = "SOMETIMES"
    RARE = "RARE"


class Evidence(BaseModel):
    """
    Evidence captured for an issue.
    
    Every issue should have at least a screenshot_path.
    Element-specific issues may also have highlight_screenshot_path.
    """

    # Per-issue screenshots
    screenshot_path: str | None = Field(
        default=None,
        description="Path to screenshot captured for this issue (relative to output dir)",
    )
    highlight_screenshot_path: str | None = Field(
        default=None,
        description="Path to screenshot with highlighted elements (relative to output dir)",
    )
    
    # Page-level evidence (shared across issues on same page+viewport)
    dom_snapshot_path: str | None = Field(
        default=None,
        description="Path to DOM snapshot HTML file",
    )
    console_logs_path: str | None = Field(
        default=None,
        description="Path to console logs JSON file",
    )
    network_logs_path: str | None = Field(
        default=None,
        description="Path to network error logs JSON file",
    )
    
    # Element-specific data
    affected_html: str | None = Field(
        default=None,
        description="HTML snippet of the affected element(s)",
    )
    computed_styles: dict[str, str] | None = Field(
        default=None,
        description="Computed CSS styles of affected element",
    )
    highlighted_elements_count: int = Field(
        default=0,
        description="Number of elements highlighted in highlight_screenshot",
    )
    
    # Error handling
    evidence_error: str | None = Field(
        default=None,
        description="Error message if evidence capture failed",
    )
    
    additional_data: dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "screenshot_path": self.screenshot_path,
            "highlight_screenshot_path": self.highlight_screenshot_path,
            "dom_snapshot_path": self.dom_snapshot_path,
            "console_logs_path": self.console_logs_path,
            "network_logs_path": self.network_logs_path,
            "affected_html": self.affected_html,
            "computed_styles": self.computed_styles,
            "highlighted_elements_count": self.highlighted_elements_count,
            "evidence_error": self.evidence_error,
            "additional_data": self.additional_data,
        }


class Issue(BaseModel):
    """
    A single QA issue found during scanning.

    Contains all required fields for deterministic, evidence-based reporting.
    """

    issue_id: str = Field(
        default_factory=lambda: f"ISS-{uuid4().hex[:8].upper()}",
        description="Unique issue identifier",
    )
    rule_id: str = Field(description="The rule that detected this issue (e.g., WP001)")
    rule_name: str = Field(description="Human-readable rule name")
    category: IssueCategory = Field(description="Issue category")
    severity: Severity = Field(description="Issue severity")
    affected_url: str = Field(description="URL where the issue was found")
    affected_selector: str | None = Field(
        default=None,
        description="CSS selector of the affected element, if applicable",
    )
    affected_selectors: list[str] = Field(
        default_factory=list,
        description="List of CSS selectors for multiple affected elements",
    )
    detection_method: str = Field(
        description="Technical description of how the issue was detected"
    )
    reproducibility: Reproducibility = Field(
        default=Reproducibility.ALWAYS,
        description="How reliably the issue can be reproduced",
    )
    description: str = Field(description="User-facing description of the issue")
    technical_details: str = Field(
        default="",
        description="Technical details for developers",
    )
    remediation_hint: str = Field(
        description="WordPress-specific technical guidance to fix the issue"
    )
    evidence: Evidence = Field(
        default_factory=Evidence,
        description="Captured evidence for the issue",
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    viewport: str = Field(
        default="desktop",
        description="Viewport where issue was detected (desktop/mobile)",
    )

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = self.model_dump(mode="json")
        data["evidence"] = self.evidence.to_dict()
        return data


class PageEvidence(BaseModel):
    """
    Page-level evidence captured once per URL+viewport combination.
    
    This is shared across all issues found on the same page+viewport.
    """
    
    url: str
    viewport: str
    dom_snapshot_path: str | None = None
    console_logs_path: str | None = None
    network_logs_path: str | None = None
    capture_timestamp: datetime = Field(default_factory=datetime.utcnow)
    error: str | None = None


class PageResult(BaseModel):
    """Results from scanning a single page."""

    url: str
    scan_start: datetime
    scan_end: datetime | None = None
    issues: list[Issue] = Field(default_factory=list)
    page_evidence: PageEvidence | None = None
    error: str | None = None

    @property
    def duration_ms(self) -> int:
        """Scan duration in milliseconds."""
        if self.scan_end:
            return int((self.scan_end - self.scan_start).total_seconds() * 1000)
        return 0

    @property
    def issue_count(self) -> int:
        return len(self.issues)


class ScanSummary(BaseModel):
    """Summary statistics for a scan."""

    total_issues: int = 0
    by_severity: dict[str, int] = Field(default_factory=dict)
    by_category: dict[str, int] = Field(default_factory=dict)
    by_rule: dict[str, int] = Field(default_factory=dict)
    pages_scanned: int = 0
    pages_with_issues: int = 0

    @classmethod
    def from_issues(cls, issues: list[Issue], pages_scanned: int) -> "ScanSummary":
        """Generate summary from list of issues."""
        by_severity: dict[str, int] = {}
        by_category: dict[str, int] = {}
        by_rule: dict[str, int] = {}
        pages_with_issues: set[str] = set()

        for issue in issues:
            by_severity[issue.severity.value] = by_severity.get(issue.severity.value, 0) + 1
            by_category[issue.category.value] = by_category.get(issue.category.value, 0) + 1
            by_rule[issue.rule_id] = by_rule.get(issue.rule_id, 0) + 1
            pages_with_issues.add(issue.affected_url)

        return cls(
            total_issues=len(issues),
            by_severity=by_severity,
            by_category=by_category,
            by_rule=by_rule,
            pages_scanned=pages_scanned,
            pages_with_issues=len(pages_with_issues),
        )


class RuleResult(BaseModel):
    """
    Result of a single rule execution.
    
    Provides visibility into whether rules ran, found issues, or failed.
    """
    
    rule_id: str = Field(description="Rule identifier (e.g., WP008)")
    rule_name: str = Field(description="Human-readable rule name")
    status: str = Field(
        description="Execution status: ran, failed, no_findings, or findings"
    )
    duration_ms: int = Field(description="Execution time in milliseconds")
    findings_count: int = Field(default=0, description="Number of issues found")
    error: str | None = Field(
        default=None,
        description="Error message if rule execution failed",
    )


class ScanResult(BaseModel):
    """
    Complete scan result with versioned schema.

    This is the top-level model exported to JSON.
    """

    schema_version: str = "1.2.0"  # Updated for rule telemetry + de-duplication
    run_id: str = Field(
        default_factory=lambda: f"RUN-{uuid4().hex[:12].upper()}",
        description="Unique run identifier for traceability",
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    target_url: str
    config_hash: str = Field(
        default="",
        description="Hash of the configuration used for reproducibility",
    )
    duration_ms: int = 0
    summary: ScanSummary = Field(default_factory=ScanSummary)
    pages: list[PageResult] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    per_rule_results: list[RuleResult] = Field(
        default_factory=list,
        description="Per-rule execution results for visibility",
    )
    rules_executed: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

    def add_page_result(self, page_result: PageResult) -> None:
        """Add a page result and update summary."""
        self.pages.append(page_result)
        self.issues.extend(page_result.issues)

    def finalize(self) -> None:
        """Finalize the scan result and compute summary."""
        self.summary = ScanSummary.from_issues(self.issues, len(self.pages))

    def to_json(self) -> str:
        """Serialize to JSON string."""
        import json
        return json.dumps(self.model_dump(mode="json"), indent=2, default=str)


class RuleInfo(BaseModel):
    """Information about a registered rule."""

    rule_id: str
    name: str
    category: IssueCategory
    default_severity: Severity
    description: str
    enabled: bool = True


def generate_evidence_path(
    run_id: str,
    viewport: str,
    rule_id: str,
    issue_id: str,
    suffix: str = "",
    extension: str = "png",
) -> str:
    """
    Generate deterministic, filesystem-safe evidence path.
    
    Format: evidence/screenshots/{run_id}/{viewport}/{rule_id}/{issue_id}{suffix}.{extension}
    
    Args:
        run_id: Unique run identifier
        viewport: Viewport name (desktop/mobile)
        rule_id: Rule ID (e.g., WP001)
        issue_id: Issue ID (e.g., ISS-12345678)
        suffix: Optional suffix (e.g., "_highlight")
        extension: File extension (default: png)
    
    Returns:
        Filesystem-safe relative path string
    """
    # Sanitize components to be filesystem-safe
    def sanitize(s: str) -> str:
        # Replace any non-alphanumeric (except hyphen/underscore) with underscore
        return re.sub(r'[^a-zA-Z0-9\-_]', '_', s)
    
    safe_run_id = sanitize(run_id)
    safe_viewport = sanitize(viewport)
    safe_rule_id = sanitize(rule_id)
    safe_issue_id = sanitize(issue_id)
    safe_suffix = sanitize(suffix) if suffix else ""
    
    filename = f"{safe_issue_id}{safe_suffix}.{extension}"
    
    return f"evidence/screenshots/{safe_run_id}/{safe_viewport}/{safe_rule_id}/{filename}"


def generate_page_evidence_path(
    run_id: str,
    viewport: str,
    page_hash: str,
    evidence_type: str,
    extension: str = "html",
) -> str:
    """
    Generate deterministic path for page-level evidence.
    
    Args:
        run_id: Unique run identifier
        viewport: Viewport name
        page_hash: Hash of the page URL
        evidence_type: Type of evidence (dom, console, network)
        extension: File extension
    
    Returns:
        Filesystem-safe relative path string
    """
    def sanitize(s: str) -> str:
        return re.sub(r'[^a-zA-Z0-9\-_]', '_', s)
    
    safe_run_id = sanitize(run_id)
    safe_viewport = sanitize(viewport)
    safe_page_hash = sanitize(page_hash)
    
    return f"evidence/{evidence_type}/{safe_run_id}/{safe_viewport}/{safe_page_hash}.{extension}"
