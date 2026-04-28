"""
JSON exporter with versioned schema.

Exports scan results to JSON with full evidence paths.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from wp_qa_scanner.models import ScanResult, Evidence


# Current schema version
SCHEMA_VERSION = "1.2.0"


class JSONExporter:
    """
    Export scan results to JSON with a versioned, stable schema.

    The JSON schema is designed for CI integration and programmatic consumption.
    Includes full evidence paths for every issue.
    """

    def __init__(self, output_dir: Path):
        """
        Initialize JSON exporter.

        Args:
            output_dir: Directory to write JSON files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(self, result: ScanResult, filename: str | None = None) -> Path:
        """
        Export scan result to JSON file.

        Args:
            result: ScanResult to export
            filename: Optional custom filename (without extension)

        Returns:
            Path to the exported JSON file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wp-qa-scan_{result.run_id}_{timestamp}"

        filepath = self.output_dir / f"{filename}.json"

        # Build export data with stable schema
        export_data = self._build_export_data(result)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, default=str)

        return filepath

    def _build_export_data(self, result: ScanResult) -> dict[str, Any]:
        """Build the export data structure."""
        return {
            "report_schema_version": SCHEMA_VERSION,
            "schema_version": SCHEMA_VERSION,  # Keep for backward compatibility
            "run_id": result.run_id,
            "timestamp": result.timestamp.isoformat(),
            "target_url": result.target_url,
            "config_hash": result.config_hash,
            "duration_ms": result.duration_ms,
            "summary": {
                "total_issues": result.summary.total_issues,
                "by_severity": result.summary.by_severity,
                "by_category": result.summary.by_category,
                "by_rule": result.summary.by_rule,
                "pages_scanned": result.summary.pages_scanned,
                "pages_with_issues": result.summary.pages_with_issues,
            },
            "rules_executed": result.rules_executed,
            "per_rule_results": [
                {
                    "rule_id": rr.rule_id,
                    "rule_name": rr.rule_name,
                    "status": rr.status,
                    "duration_ms": rr.duration_ms,
                    "findings_count": rr.findings_count,
                    "error": rr.error,
                }
                for rr in result.per_rule_results
            ],
            "issues": [
                self._serialize_issue(issue) for issue in result.issues
            ],
            "pages": [
                {
                    "url": page.url,
                    "scan_start": page.scan_start.isoformat(),
                    "scan_end": page.scan_end.isoformat() if page.scan_end else None,
                    "duration_ms": page.duration_ms,
                    "issue_count": page.issue_count,
                    "error": page.error,
                    "page_evidence": self._serialize_page_evidence(page.page_evidence) if page.page_evidence else None,
                }
                for page in result.pages
            ],
            "errors": result.errors,
        }

    def _serialize_issue(self, issue) -> dict[str, Any]:
        """Serialize a single issue with evidence."""
        return {
            "issue_id": issue.issue_id,
            "rule_id": issue.rule_id,
            "rule_name": issue.rule_name,
            "category": issue.category.value,
            "severity": issue.severity.value,
            "affected_url": issue.affected_url,
            "affected_selector": issue.affected_selector,
            "affected_selectors": issue.affected_selectors,
            "viewport": issue.viewport,
            "description": issue.description,
            "technical_details": issue.technical_details,
            "detection_method": issue.detection_method,
            "reproducibility": issue.reproducibility.value,
            "remediation_hint": issue.remediation_hint,
            "timestamp": issue.timestamp.isoformat(),
            "evidence": serialize_evidence(issue.evidence) if issue.evidence else None,
        }

    def _serialize_page_evidence(self, page_evidence) -> dict[str, Any]:
        """Serialize page-level evidence."""
        return {
            "url": page_evidence.url,
            "viewport": page_evidence.viewport,
            "dom_snapshot_path": page_evidence.dom_snapshot_path,
            "console_logs_path": page_evidence.console_logs_path,
            "network_logs_path": page_evidence.network_logs_path,
            "capture_timestamp": page_evidence.capture_timestamp.isoformat(),
            "error": page_evidence.error,
        }


def serialize_evidence(evidence: Evidence | None) -> dict[str, Any] | None:
    """
    Serialize evidence object to dictionary.
    
    This function is shared across exporters to ensure consistent serialization.
    """
    if evidence is None:
        return None
    
    return {
        "screenshot_path": evidence.screenshot_path,
        "highlight_screenshot_path": evidence.highlight_screenshot_path,
        "dom_snapshot_path": evidence.dom_snapshot_path,
        "console_logs_path": evidence.console_logs_path,
        "network_logs_path": evidence.network_logs_path,
        "affected_html": evidence.affected_html,
        "computed_styles": evidence.computed_styles,
        "highlighted_elements_count": evidence.highlighted_elements_count,
        "evidence_error": evidence.evidence_error,
        "additional_data": evidence.additional_data,
    }


def export_json(result: ScanResult, output_dir: Path) -> Path:
    """Convenience function to export JSON."""
    exporter = JSONExporter(output_dir)
    return exporter.export(result)
