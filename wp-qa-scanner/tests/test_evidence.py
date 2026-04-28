"""Tests for evidence path generation and evidence model serialization."""

import pytest
from pathlib import Path

from wp_qa_scanner.models import (
    Evidence,
    Issue,
    IssueCategory,
    Severity,
    generate_evidence_path,
    generate_page_evidence_path,
)
from wp_qa_scanner.exporters.json_exporter import serialize_evidence


class TestEvidencePathGeneration:
    """Tests for deterministic evidence path generation."""

    def test_generate_evidence_path_basic(self):
        """Test basic evidence path generation."""
        path = generate_evidence_path(
            run_id="RUN-ABC123",
            viewport="desktop",
            rule_id="WP001",
            issue_id="ISS-12345678",
        )
        
        assert path == "evidence/screenshots/RUN-ABC123/desktop/WP001/ISS-12345678.png"

    def test_generate_evidence_path_with_suffix(self):
        """Test evidence path generation with highlight suffix."""
        path = generate_evidence_path(
            run_id="RUN-ABC123",
            viewport="mobile",
            rule_id="WP008",
            issue_id="ISS-ABCD1234",
            suffix="_highlight",
        )
        
        assert path == "evidence/screenshots/RUN-ABC123/mobile/WP008/ISS-ABCD1234_highlight.png"

    def test_generate_evidence_path_custom_extension(self):
        """Test evidence path generation with custom extension."""
        path = generate_evidence_path(
            run_id="RUN-XYZ",
            viewport="desktop",
            rule_id="WP005",
            issue_id="ISS-TEST",
            extension="jpg",
        )
        
        assert path.endswith(".jpg")

    def test_generate_evidence_path_sanitizes_special_chars(self):
        """Test that special characters are sanitized."""
        path = generate_evidence_path(
            run_id="RUN-ABC/123",
            viewport="desk top",
            rule_id="WP:001",
            issue_id="ISS-12$34",
        )
        
        # Should not contain unsafe characters
        assert "/" not in path.split("/")[-1]  # Filename safe
        assert " " not in path
        assert "$" not in path
        assert ":" not in path

    def test_generate_evidence_path_deterministic(self):
        """Test that path generation is deterministic."""
        args = {
            "run_id": "RUN-CONSISTENT",
            "viewport": "desktop",
            "rule_id": "WP001",
            "issue_id": "ISS-SAME",
        }
        
        path1 = generate_evidence_path(**args)
        path2 = generate_evidence_path(**args)
        
        assert path1 == path2

    def test_generate_page_evidence_path(self):
        """Test page-level evidence path generation."""
        path = generate_page_evidence_path(
            run_id="RUN-ABC123",
            viewport="desktop",
            page_hash="abc123def456",
            evidence_type="dom",
            extension="html",
        )
        
        assert path == "evidence/dom/RUN-ABC123/desktop/abc123def456.html"

    def test_generate_page_evidence_path_console(self):
        """Test console logs path generation."""
        path = generate_page_evidence_path(
            run_id="RUN-XYZ",
            viewport="mobile",
            page_hash="xyz789",
            evidence_type="console",
            extension="json",
        )
        
        assert "console" in path
        assert path.endswith(".json")


class TestEvidenceModel:
    """Tests for Evidence model."""

    def test_evidence_defaults(self):
        """Test Evidence model with default values."""
        evidence = Evidence()
        
        assert evidence.screenshot_path is None
        assert evidence.highlight_screenshot_path is None
        assert evidence.highlighted_elements_count == 0
        assert evidence.evidence_error is None
        assert evidence.additional_data == {}

    def test_evidence_with_values(self):
        """Test Evidence model with all values set."""
        evidence = Evidence(
            screenshot_path="evidence/screenshots/RUN-123/desktop/WP001/ISS-ABC.png",
            highlight_screenshot_path="evidence/screenshots/RUN-123/desktop/WP001/ISS-ABC_highlight.png",
            dom_snapshot_path="evidence/dom/RUN-123/desktop/abc123.html",
            console_logs_path="evidence/console/RUN-123/desktop/abc123.json",
            network_logs_path="evidence/network/RUN-123/desktop/abc123.json",
            affected_html="<input type='text'>",
            highlighted_elements_count=5,
        )
        
        assert evidence.screenshot_path is not None
        assert evidence.highlight_screenshot_path is not None
        assert evidence.highlighted_elements_count == 5

    def test_evidence_to_dict(self):
        """Test Evidence serialization to dict."""
        evidence = Evidence(
            screenshot_path="path/to/screenshot.png",
            highlight_screenshot_path="path/to/highlight.png",
            highlighted_elements_count=3,
        )
        
        data = evidence.to_dict()
        
        assert data["screenshot_path"] == "path/to/screenshot.png"
        assert data["highlight_screenshot_path"] == "path/to/highlight.png"
        assert data["highlighted_elements_count"] == 3

    def test_evidence_error_handling(self):
        """Test Evidence with error field."""
        evidence = Evidence(
            evidence_error="Failed to capture screenshot: timeout",
        )
        
        assert evidence.evidence_error is not None
        assert "timeout" in evidence.evidence_error


class TestEvidenceSerialization:
    """Tests for evidence serialization in exporters."""

    def test_serialize_evidence_none(self):
        """Test serializing None evidence."""
        result = serialize_evidence(None)
        assert result is None

    def test_serialize_evidence_full(self):
        """Test serializing complete evidence."""
        evidence = Evidence(
            screenshot_path="evidence/screenshots/RUN-123/desktop/WP001/ISS-ABC.png",
            highlight_screenshot_path="evidence/screenshots/RUN-123/desktop/WP001/ISS-ABC_highlight.png",
            dom_snapshot_path="evidence/dom/RUN-123/desktop/abc123.html",
            console_logs_path="evidence/console/RUN-123/desktop/abc123.json",
            network_logs_path="evidence/network/RUN-123/desktop/abc123.json",
            affected_html="<div>test</div>",
            highlighted_elements_count=3,
            additional_data={"extra": "info"},
        )
        
        result = serialize_evidence(evidence)
        
        assert result is not None
        assert result["screenshot_path"] == evidence.screenshot_path
        assert result["highlight_screenshot_path"] == evidence.highlight_screenshot_path
        assert result["highlighted_elements_count"] == 3
        assert result["additional_data"] == {"extra": "info"}

    def test_serialize_evidence_preserves_all_fields(self):
        """Test that serialization preserves all expected fields."""
        evidence = Evidence(
            screenshot_path="test.png",
            evidence_error="test error",
        )
        
        result = serialize_evidence(evidence)
        
        # All fields should be present
        expected_fields = [
            "screenshot_path",
            "highlight_screenshot_path",
            "dom_snapshot_path",
            "console_logs_path",
            "network_logs_path",
            "affected_html",
            "computed_styles",
            "highlighted_elements_count",
            "evidence_error",
            "additional_data",
        ]
        
        for field in expected_fields:
            assert field in result


class TestIssueWithEvidence:
    """Tests for Issue model with embedded Evidence."""

    def test_issue_default_evidence(self):
        """Test Issue has default Evidence object."""
        issue = Issue(
            rule_id="WP001",
            rule_name="Test Rule",
            category=IssueCategory.THEME,
            severity=Severity.HIGH,
            affected_url="https://example.com/",
            detection_method="Test detection",
            description="Test issue",
            remediation_hint="Fix it",
        )
        
        # Issue should have default Evidence
        assert issue.evidence is not None
        assert isinstance(issue.evidence, Evidence)

    def test_issue_with_custom_evidence(self):
        """Test Issue with custom Evidence."""
        evidence = Evidence(
            screenshot_path="test/path.png",
            highlighted_elements_count=5,
        )
        
        issue = Issue(
            rule_id="WP008",
            rule_name="Missing Form Labels",
            category=IssueCategory.ACCESSIBILITY,
            severity=Severity.CRITICAL,
            affected_url="https://example.com/",
            detection_method="Checked inputs",
            description="5 inputs missing labels",
            remediation_hint="Add labels",
            evidence=evidence,
        )
        
        assert issue.evidence.screenshot_path == "test/path.png"
        assert issue.evidence.highlighted_elements_count == 5

    def test_issue_to_dict_includes_evidence(self):
        """Test Issue.to_dict includes evidence."""
        issue = Issue(
            rule_id="WP001",
            rule_name="Test",
            category=IssueCategory.THEME,
            severity=Severity.MEDIUM,
            affected_url="https://example.com/",
            detection_method="Test",
            description="Test",
            remediation_hint="Fix",
            evidence=Evidence(screenshot_path="test.png"),
        )
        
        data = issue.to_dict()
        
        assert "evidence" in data
        assert data["evidence"]["screenshot_path"] == "test.png"

    def test_issue_affected_selectors_list(self):
        """Test Issue with multiple affected selectors."""
        issue = Issue(
            rule_id="WP008",
            rule_name="Missing Form Labels",
            category=IssueCategory.ACCESSIBILITY,
            severity=Severity.CRITICAL,
            affected_url="https://example.com/",
            affected_selector="input[name='email']",
            affected_selectors=[
                "input[name='email']",
                "input[name='name']",
                "input[name='phone']",
            ],
            detection_method="Checked inputs",
            description="3 inputs missing labels",
            remediation_hint="Add labels",
        )
        
        assert len(issue.affected_selectors) == 3
        assert issue.affected_selector == "input[name='email']"
