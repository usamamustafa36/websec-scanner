"""
Integration test stub for Playwright-based scanning.

This test demonstrates how to run the scanner against a live WordPress site.
Skipped by default as it requires network access and a running WordPress instance.
"""

import pytest
from pathlib import Path


@pytest.mark.integration
@pytest.mark.skip(reason="Requires live WordPress site. Set WP_TEST_URL env var to run.")
class TestPlaywrightIntegration:
    """
    Integration tests for full scanner workflow.

    To run these tests:
    1. Set WP_TEST_URL environment variable to a WordPress site URL
    2. Run: pytest tests/integration/ -v --run-integration
    """

    @pytest.fixture
    def test_config(self, tmp_path):
        """Create a test configuration."""
        import os
        from wp_qa_scanner.config import ScanConfig

        target_url = os.environ.get("WP_TEST_URL", "https://wordpress.org")

        return ScanConfig(
            target_url=target_url,
            pages=["/"],
            timeout_ms=30000,
            headless=True,
            output={"directory": str(tmp_path / "output")},
        )

    @pytest.mark.asyncio
    async def test_full_scan_workflow(self, test_config, tmp_path):
        """
        Test complete scan workflow against a real WordPress site.

        This test:
        1. Initializes the scanner
        2. Runs all enabled rules
        3. Exports results in all formats
        4. Verifies output files exist
        """
        from wp_qa_scanner.engine import Scanner
        from wp_qa_scanner.exporters import JSONExporter, HTMLExporter, CSVExporter

        # Initialize scanner
        scanner = Scanner(test_config)

        # Run scan
        result = await scanner.run()

        # Verify result structure
        assert result.run_id is not None
        assert result.target_url == str(test_config.target_url)
        assert len(result.pages) == 1

        # Export results
        output_dir = tmp_path / "output"

        json_path = JSONExporter(output_dir).export(result)
        assert json_path.exists()

        html_path = HTMLExporter(output_dir).export(result)
        assert html_path.exists()

        csv_path = CSVExporter(output_dir).export(result)
        assert csv_path.exists()

    @pytest.mark.asyncio
    async def test_single_rule_execution(self, test_config):
        """Test running a single rule for debugging."""
        import os
        from wp_qa_scanner.engine import run_single_rule

        target_url = os.environ.get("WP_TEST_URL", "https://wordpress.org")

        # Run WP007 (horizontal overflow) as it doesn't require auth
        issues = await run_single_rule(
            rule_id="WP007",
            url=target_url,
            headless=True,
        )

        # Issues may or may not be found - just verify it runs
        assert isinstance(issues, list)

    @pytest.mark.asyncio
    async def test_mobile_viewport_scan(self, test_config):
        """Test scanning at mobile viewport."""
        from wp_qa_scanner.engine import Scanner

        test_config.check_mobile = True
        test_config.pages = ["/"]

        scanner = Scanner(test_config)
        result = await scanner.run()

        # Should have scanned with both viewports
        # Check for mobile-tagged issues if any
        mobile_issues = [i for i in result.issues if i.viewport == "mobile"]
        # May have 0 or more issues - just verify it ran
        assert isinstance(mobile_issues, list)


class TestMockedIntegration:
    """
    Integration tests using mocked browser for faster execution.

    These tests verify the integration between components without
    requiring a live browser or network access.
    """

    def test_scanner_initialization(self, sample_config_dict):
        """Test scanner can be initialized with config."""
        from wp_qa_scanner.config import ScanConfig
        from wp_qa_scanner.engine import Scanner

        config = ScanConfig(**sample_config_dict)
        scanner = Scanner(config)

        assert scanner.result is not None
        assert scanner.result.target_url == str(config.target_url)
        assert "RUN-" in scanner.result.run_id

    def test_evidence_collector_setup(self, tmp_path):
        """Test evidence collector creates directories."""
        from wp_qa_scanner.evidence.collector import EvidenceCollector

        collector = EvidenceCollector(
            base_dir=tmp_path,
            run_id="TEST-001",
        )

        assert collector.evidence_dir.exists()
        assert collector.screenshots_dir.exists()
        assert collector.dom_dir.exists()
        assert collector.logs_dir.exists()

    def test_registry_discovers_rules(self):
        """Test rule registry discovers WordPress rules."""
        from wp_qa_scanner.rules.registry import RuleRegistry

        registry = RuleRegistry()
        count = registry.discover("wp_qa_scanner.rules.wordpress")

        # Should discover at least some rules
        assert count > 0
        assert "WP001" in registry
        assert "WP007" in registry
