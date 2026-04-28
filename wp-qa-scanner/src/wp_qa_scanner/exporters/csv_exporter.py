"""
CSV exporter for scan results.

Includes screenshot_path and highlight_screenshot_path columns.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from wp_qa_scanner.models import ScanResult


class CSVExporter:
    """
    Export scan results to CSV format.

    Creates a flat CSV with one row per issue, suitable for spreadsheet analysis.
    Includes evidence paths for easy reference.
    """

    # CSV column headers - includes evidence paths
    HEADERS = [
        "issue_id",
        "rule_id",
        "rule_name",
        "category",
        "severity",
        "affected_url",
        "affected_selector",
        "viewport",
        "description",
        "detection_method",
        "reproducibility",
        "remediation_hint",
        "screenshot_path",
        "highlight_screenshot_path",
        "dom_snapshot_path",
        "evidence_error",
        "timestamp",
    ]

    def __init__(self, output_dir: Path):
        """
        Initialize CSV exporter.

        Args:
            output_dir: Directory to write CSV files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(self, result: ScanResult, filename: str | None = None) -> Path:
        """
        Export scan result to CSV file.

        Args:
            result: ScanResult to export
            filename: Optional custom filename (without extension)

        Returns:
            Path to the exported CSV file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wp-qa-scan_{result.run_id}_{timestamp}"

        filepath = self.output_dir / f"{filename}.csv"

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.HEADERS)
            writer.writeheader()

            for issue in result.issues:
                evidence = issue.evidence
                writer.writerow({
                    "issue_id": issue.issue_id,
                    "rule_id": issue.rule_id,
                    "rule_name": issue.rule_name,
                    "category": issue.category.value,
                    "severity": issue.severity.value,
                    "affected_url": issue.affected_url,
                    "affected_selector": issue.affected_selector or "",
                    "viewport": issue.viewport,
                    "description": issue.description,
                    "detection_method": issue.detection_method,
                    "reproducibility": issue.reproducibility.value,
                    "remediation_hint": issue.remediation_hint,
                    "screenshot_path": evidence.screenshot_path if evidence else "",
                    "highlight_screenshot_path": evidence.highlight_screenshot_path if evidence else "",
                    "dom_snapshot_path": evidence.dom_snapshot_path if evidence else "",
                    "evidence_error": evidence.evidence_error if evidence else "",
                    "timestamp": issue.timestamp.isoformat(),
                })

        return filepath


def export_csv(result: ScanResult, output_dir: Path) -> Path:
    """Convenience function to export CSV."""
    exporter = CSVExporter(output_dir)
    return exporter.export(result)
