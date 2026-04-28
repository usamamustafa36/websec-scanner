"""Tests for WP004 - Admin bar layout shift rule."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from wp_qa_scanner.rules.wordpress.admin_bar import AdminBarLayoutShiftRule
from wp_qa_scanner.rules.base import ScanContext
from wp_qa_scanner.evidence.collector import EvidenceCollector
from wp_qa_scanner.models import Severity, IssueCategory, Evidence


class TestAdminBarLayoutShiftRule:
    """Tests for AdminBarLayoutShiftRule."""

    def setup_method(self):
        """Setup for each test."""
        self.rule = AdminBarLayoutShiftRule()

    def test_rule_metadata(self):
        """Test rule has correct metadata."""
        assert self.rule.rule_id == "WP004"
        assert self.rule.name == "Admin Bar Layout Shift"
        assert self.rule.category == IssueCategory.UX
        assert self.rule.default_severity == Severity.MEDIUM

    @pytest.mark.asyncio
    async def test_skips_when_no_admin_bar(self, tmp_path):
        """Test rule skips when no admin bar is present."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={"hasAdminBar": False})

        evidence_collector = MagicMock(spec=EvidenceCollector)

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="desktop",
            viewport_width=1920,
            viewport_height=1080,
            evidence_collector=evidence_collector,
            is_authenticated=False,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_no_issues_when_properly_configured(self, tmp_path):
        """Test no issues when admin bar is properly handled."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasAdminBar": True,
            "adminBarHeight": 32,
            "hasAdminBarClass": True,
            "htmlMarginTop": 32,
            "fixedElements": [],
            "overlap": None,
            "properlyOffset": True,
        })

        evidence_collector = MagicMock(spec=EvidenceCollector)

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="desktop",
            viewport_width=1920,
            viewport_height=1080,
            evidence_collector=evidence_collector,
            is_authenticated=True,
        )

        issues = await self.rule.check(page, context)

        # No issues expected when properly configured
        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_detects_missing_admin_bar_class(self, tmp_path):
        """Test detection of missing admin-bar class."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasAdminBar": True,
            "adminBarHeight": 32,
            "hasAdminBarClass": False,  # Missing!
            "htmlMarginTop": 0,
            "fixedElements": [],
            "overlap": None,
        })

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
            is_authenticated=True,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) >= 1
        assert any("admin-bar" in issue.description for issue in issues)

    @pytest.mark.asyncio
    async def test_detects_fixed_element_overlap(self, tmp_path):
        """Test detection of fixed elements overlapping admin bar."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasAdminBar": True,
            "adminBarHeight": 32,
            "hasAdminBarClass": True,
            "htmlMarginTop": 32,
            "fixedElements": [
                {
                    "tag": "header",
                    "id": "main-header",
                    "classes": "site-header",
                    "top": "0px",
                    "topValue": 0,
                    "hasProperOffset": False,  # Not offset properly
                },
            ],
            "overlap": None,
        })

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
            is_authenticated=True,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) >= 1
        assert any("fixed" in issue.description.lower() or "overlap" in issue.description.lower() 
                  for issue in issues)
