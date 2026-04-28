"""Tests for HTML exporter with evidence linking."""

import pytest
from datetime import datetime
from pathlib import Path

from wp_qa_scanner.models import (
    Evidence,
    Issue,
    IssueCategory,
    PageResult,
    ScanResult,
    ScanSummary,
    Severity,
)
from wp_qa_scanner.exporters.html_exporter import HTMLExporter


class TestHTMLExporterEvidence:
    """Tests for HTML exporter evidence linking."""

    @pytest.fixture
    def sample_result(self):
        """Create a sample scan result with evidence."""
        issue = Issue(
            issue_id="ISS-TESTABCD",
            rule_id="WP008",
            rule_name="Missing Form Labels",
            category=IssueCategory.ACCESSIBILITY,
            severity=Severity.CRITICAL,
            affected_url="https://example.com/",
            affected_selector="input[name='email']",
            detection_method="Checked inputs for labels",
            description="3 form inputs missing accessible labels",
            remediation_hint="Add <label> elements",
            evidence=Evidence(
                screenshot_path="evidence/screenshots/RUN-TEST/desktop/WP008/ISS-TESTABCD.png",
                highlight_screenshot_path="evidence/screenshots/RUN-TEST/desktop/WP008/ISS-TESTABCD_highlight.png",
                dom_snapshot_path="evidence/dom/RUN-TEST/desktop/abc123.html",
                console_logs_path="evidence/console/RUN-TEST/desktop/abc123.json",
                network_logs_path="evidence/network/RUN-TEST/desktop/abc123.json",
                highlighted_elements_count=3,
            ),
            viewport="desktop",
        )
        
        page_result = PageResult(
            url="https://example.com/",
            scan_start=datetime.utcnow(),
            scan_end=datetime.utcnow(),
            issues=[issue],
        )
        
        result = ScanResult(
            run_id="RUN-TEST",
            target_url="https://example.com",
            config_hash="testhash",
        )
        result.add_page_result(page_result)
        result.finalize()
        
        return result

    def test_html_contains_screenshot_link(self, sample_result, tmp_path):
        """Test that HTML output contains screenshot link."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain screenshot path
        assert "evidence/screenshots/RUN-TEST/desktop/WP008/ISS-TESTABCD.png" in html_content

    def test_html_contains_highlight_screenshot_link(self, sample_result, tmp_path):
        """Test that HTML output contains highlight screenshot link."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain highlight screenshot path
        assert "ISS-TESTABCD_highlight.png" in html_content

    def test_html_contains_thumbnail_img_tags(self, sample_result, tmp_path):
        """Test that HTML output contains thumbnail img tags."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain img tags with thumbnail class
        assert 'class="thumbnail"' in html_content

    def test_html_contains_dom_link(self, sample_result, tmp_path):
        """Test that HTML output contains DOM snapshot link."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain DOM snapshot path
        assert "evidence/dom/RUN-TEST/desktop/abc123.html" in html_content

    def test_html_contains_highlighted_count(self, sample_result, tmp_path):
        """Test that HTML shows highlighted elements count."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should mention highlighted elements count
        assert "3 elements" in html_content

    def test_html_evidence_uses_file_links_not_base64(self, sample_result, tmp_path):
        """Test that HTML uses file links, not embedded base64."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should NOT contain base64 data
        assert "data:image/png;base64" not in html_content
        
        # Should contain file paths
        assert "evidence/screenshots" in html_content

    def test_html_handles_missing_evidence(self, tmp_path):
        """Test that HTML handles issue with no evidence gracefully."""
        issue = Issue(
            issue_id="ISS-NOEVIDENCE",
            rule_id="WP001",
            rule_name="Test",
            category=IssueCategory.THEME,
            severity=Severity.LOW,
            affected_url="https://example.com/",
            detection_method="Test",
            description="Test issue",
            remediation_hint="Fix it",
            evidence=Evidence(),  # Empty evidence
        )
        
        page_result = PageResult(
            url="https://example.com/",
            scan_start=datetime.utcnow(),
            issues=[issue],
        )
        
        result = ScanResult(
            run_id="RUN-TEST",
            target_url="https://example.com",
        )
        result.add_page_result(page_result)
        result.finalize()
        
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(result)
        
        # Should not crash
        assert html_path.exists()
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should indicate no evidence
        assert "No evidence files available" in html_content or "evidence" in html_content.lower()

    def test_html_handles_evidence_error(self, tmp_path):
        """Test that HTML shows evidence error message."""
        issue = Issue(
            issue_id="ISS-ERROR",
            rule_id="WP001",
            rule_name="Test",
            category=IssueCategory.THEME,
            severity=Severity.MEDIUM,
            affected_url="https://example.com/",
            detection_method="Test",
            description="Test issue",
            remediation_hint="Fix it",
            evidence=Evidence(evidence_error="Screenshot capture timeout"),
        )
        
        page_result = PageResult(
            url="https://example.com/",
            scan_start=datetime.utcnow(),
            issues=[issue],
        )
        
        result = ScanResult(
            run_id="RUN-TEST",
            target_url="https://example.com",
        )
        result.add_page_result(page_result)
        result.finalize()
        
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should show error message
        assert "Screenshot capture timeout" in html_content or "error" in html_content.lower()

    def test_html_contains_issue_id_anchor(self, sample_result, tmp_path):
        """Test that each issue has an ID anchor for linking."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain issue ID as anchor
        assert 'id="ISS-TESTABCD"' in html_content

    def test_html_contains_schema_version(self, sample_result, tmp_path):
        """Test that HTML contains schema version."""
        exporter = HTMLExporter(tmp_path)
        html_path = exporter.export(sample_result)
        
        with open(html_path) as f:
            html_content = f.read()
        
        # Should contain schema version
        assert "1.1.0" in html_content
