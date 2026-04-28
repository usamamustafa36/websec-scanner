"""Tests for data models."""

import pytest
from datetime import datetime

from wp_qa_scanner.models import (
    Severity,
    IssueCategory,
    Reproducibility,
    Evidence,
    Issue,
    PageResult,
    ScanSummary,
    ScanResult,
    RuleInfo,
)


class TestSeverity:
    """Tests for Severity enum."""

    def test_severity_comparison(self):
        """Test severity level comparisons."""
        assert Severity.CRITICAL > Severity.HIGH
        assert Severity.HIGH > Severity.MEDIUM
        assert Severity.MEDIUM > Severity.LOW
        assert Severity.LOW > Severity.INFO

    def test_severity_numeric_value(self):
        """Test severity numeric values."""
        assert Severity.INFO.numeric_value == 0
        assert Severity.CRITICAL.numeric_value == 4


class TestEvidence:
    """Tests for Evidence model."""

    def test_empty_evidence(self):
        """Test creating empty evidence."""
        evidence = Evidence()
        
        assert evidence.screenshot_path is None
        assert evidence.additional_data == {}

    def test_evidence_with_data(self):
        """Test creating evidence with data."""
        evidence = Evidence(
            screenshot_path="/tmp/screenshot.png",
            highlight_screenshot_path="/tmp/screenshot_highlight.png",
            affected_html="<div>test</div>",
            highlighted_elements_count=5,
            additional_data={"key": "value"},
        )
        
        assert evidence.screenshot_path == "/tmp/screenshot.png"
        assert evidence.highlight_screenshot_path == "/tmp/screenshot_highlight.png"
        assert evidence.highlighted_elements_count == 5
        assert evidence.affected_html == "<div>test</div>"


class TestIssue:
    """Tests for Issue model."""

    def test_create_issue(self):
        """Test creating an issue."""
        issue = Issue(
            rule_id="WP001",
            rule_name="Test Rule",
            category=IssueCategory.THEME,
            severity=Severity.HIGH,
            affected_url="https://example.com/",
            detection_method="Test detection",
            description="Test issue description",
            remediation_hint="Fix it",
        )
        
        assert issue.rule_id == "WP001"
        assert issue.severity == Severity.HIGH
        assert "ISS-" in issue.issue_id

    def test_issue_to_dict(self):
        """Test issue serialization."""
        issue = Issue(
            rule_id="WP001",
            rule_name="Test Rule",
            category=IssueCategory.THEME,
            severity=Severity.MEDIUM,
            affected_url="https://example.com/",
            detection_method="Test",
            description="Test",
            remediation_hint="Fix",
        )
        
        data = issue.to_dict()
        
        assert data["rule_id"] == "WP001"
        assert data["severity"] == "MEDIUM"
        assert "timestamp" in data


class TestPageResult:
    """Tests for PageResult model."""

    def test_page_result_duration(self):
        """Test page result duration calculation."""
        start = datetime(2024, 1, 1, 12, 0, 0)
        end = datetime(2024, 1, 1, 12, 0, 5)
        
        result = PageResult(url="https://example.com", scan_start=start, scan_end=end)
        
        assert result.duration_ms == 5000

    def test_page_result_issue_count(self):
        """Test page result issue counting."""
        result = PageResult(
            url="https://example.com",
            scan_start=datetime.utcnow(),
            issues=[
                Issue(
                    rule_id="WP001",
                    rule_name="Test",
                    category=IssueCategory.THEME,
                    severity=Severity.LOW,
                    affected_url="https://example.com",
                    detection_method="Test",
                    description="Test",
                    remediation_hint="Fix",
                ),
            ],
        )
        
        assert result.issue_count == 1


class TestScanSummary:
    """Tests for ScanSummary model."""

    def test_from_issues(self):
        """Test creating summary from issues."""
        issues = [
            Issue(
                rule_id="WP001",
                rule_name="Rule 1",
                category=IssueCategory.THEME,
                severity=Severity.HIGH,
                affected_url="https://example.com/",
                detection_method="Test",
                description="Issue 1",
                remediation_hint="Fix",
            ),
            Issue(
                rule_id="WP002",
                rule_name="Rule 2",
                category=IssueCategory.ACCESSIBILITY,
                severity=Severity.MEDIUM,
                affected_url="https://example.com/page/",
                detection_method="Test",
                description="Issue 2",
                remediation_hint="Fix",
            ),
        ]
        
        summary = ScanSummary.from_issues(issues, pages_scanned=2)
        
        assert summary.total_issues == 2
        assert summary.by_severity["HIGH"] == 1
        assert summary.by_severity["MEDIUM"] == 1
        assert summary.pages_scanned == 2
        assert summary.pages_with_issues == 2


class TestScanResult:
    """Tests for ScanResult model."""

    def test_create_scan_result(self):
        """Test creating a scan result."""
        result = ScanResult(target_url="https://example.com")
        
        assert "RUN-" in result.run_id
        assert result.schema_version == "1.2.0"
        assert result.issues == []

    def test_add_page_result(self):
        """Test adding page results."""
        result = ScanResult(target_url="https://example.com")
        
        page = PageResult(
            url="https://example.com/",
            scan_start=datetime.utcnow(),
            issues=[
                Issue(
                    rule_id="WP001",
                    rule_name="Test",
                    category=IssueCategory.THEME,
                    severity=Severity.LOW,
                    affected_url="https://example.com/",
                    detection_method="Test",
                    description="Test",
                    remediation_hint="Fix",
                ),
            ],
        )
        
        result.add_page_result(page)
        
        assert len(result.pages) == 1
        assert len(result.issues) == 1

    def test_finalize(self):
        """Test finalizing scan result."""
        result = ScanResult(target_url="https://example.com")
        page = PageResult(
            url="https://example.com/",
            scan_start=datetime.utcnow(),
            issues=[
                Issue(
                    rule_id="WP001",
                    rule_name="Test",
                    category=IssueCategory.THEME,
                    severity=Severity.HIGH,
                    affected_url="https://example.com/",
                    detection_method="Test",
                    description="Test",
                    remediation_hint="Fix",
                ),
            ],
        )
        result.add_page_result(page)
        result.finalize()
        
        assert result.summary.total_issues == 1
        assert result.summary.by_severity["HIGH"] == 1

    def test_to_json(self):
        """Test JSON serialization."""
        result = ScanResult(target_url="https://example.com")
        result.finalize()
        
        json_str = result.to_json()
        
        assert "schema_version" in json_str
        assert "1.2.0" in json_str


class TestRuleInfo:
    """Tests for RuleInfo model."""

    def test_create_rule_info(self):
        """Test creating rule info."""
        info = RuleInfo(
            rule_id="WP001",
            name="Test Rule",
            category=IssueCategory.THEME,
            default_severity=Severity.MEDIUM,
            description="A test rule",
        )
        
        assert info.rule_id == "WP001"
        assert info.enabled is True
