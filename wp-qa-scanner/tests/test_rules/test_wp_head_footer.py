"""Tests for WP001 - wp_head/wp_footer detection rule."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from wp_qa_scanner.rules.wordpress.wp_head_footer import WPHeadFooterRule
from wp_qa_scanner.rules.base import ScanContext
from wp_qa_scanner.evidence.collector import EvidenceCollector
from wp_qa_scanner.models import Severity, IssueCategory, Evidence


class TestWPHeadFooterRule:
    """Tests for WPHeadFooterRule."""

    def setup_method(self):
        """Setup for each test."""
        self.rule = WPHeadFooterRule()

    def test_rule_metadata(self):
        """Test rule has correct metadata."""
        assert self.rule.rule_id == "WP001"
        assert self.rule.name == "Missing wp_head/wp_footer Hooks"
        assert self.rule.category == IssueCategory.THEME
        assert self.rule.default_severity == Severity.CRITICAL

    def test_rule_has_remediation(self):
        """Test rule has remediation template."""
        assert "wp_head()" in self.rule.remediation_template
        assert "wp_footer()" in self.rule.remediation_template

    @pytest.mark.asyncio
    async def test_no_issues_when_hooks_present(self, tmp_path):
        """Test no issues when wp_head and wp_footer are present."""
        # Mock page
        page = AsyncMock()
        page.evaluate = AsyncMock(side_effect=[
            # wp_head check - all present
            {
                "hasAnyWPHead": True,
                "hasWPEmoji": True,
                "headScriptCount": 5,
            },
            # wp_footer check - all present
            {
                "hasAnyWPFooter": True,
                "hasWPEmbedScript": True,
                "hasFooterScripts": 3,
            },
        ])

        # Mock evidence collector
        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="desktop",
            viewport_width=1920,
            viewport_height=1080,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_detects_missing_wp_head(self, tmp_path):
        """Test detection of missing wp_head."""
        page = AsyncMock()
        page.evaluate = AsyncMock(side_effect=[
            # wp_head check - missing
            {
                "hasAnyWPHead": False,
                "hasWPEmoji": False,
                "headScriptCount": 0,
            },
            # wp_footer check - present
            {
                "hasAnyWPFooter": True,
                "hasWPEmbedScript": True,
            },
        ])

        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="desktop",
            viewport_width=1920,
            viewport_height=1080,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 1
        assert "wp_head()" in issues[0].description
        assert issues[0].severity == Severity.CRITICAL

    @pytest.mark.asyncio
    async def test_detects_missing_wp_footer(self, tmp_path):
        """Test detection of missing wp_footer."""
        page = AsyncMock()
        page.evaluate = AsyncMock(side_effect=[
            # wp_head check - present
            {
                "hasAnyWPHead": True,
                "hasWPEmoji": True,
            },
            # wp_footer check - missing
            {
                "hasAnyWPFooter": False,
                "hasWPEmbedScript": False,
                "hasFooterScripts": 0,
            },
        ])

        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="desktop",
            viewport_width=1920,
            viewport_height=1080,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 1
        assert "wp_footer()" in issues[0].description
