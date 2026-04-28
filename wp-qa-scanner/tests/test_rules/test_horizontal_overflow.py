"""Tests for WP007 - Horizontal overflow detection rule."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from wp_qa_scanner.rules.wordpress.horizontal_overflow import HorizontalOverflowRule
from wp_qa_scanner.rules.base import ScanContext
from wp_qa_scanner.evidence.collector import EvidenceCollector
from wp_qa_scanner.models import Severity, IssueCategory, Evidence


class TestHorizontalOverflowRule:
    """Tests for HorizontalOverflowRule."""

    def setup_method(self):
        """Setup for each test."""
        self.rule = HorizontalOverflowRule()

    def test_rule_metadata(self):
        """Test rule has correct metadata."""
        assert self.rule.rule_id == "WP007"
        assert self.rule.name == "Horizontal Overflow Detection"
        assert self.rule.category == IssueCategory.UX
        assert self.rule.default_severity == Severity.MEDIUM

    @pytest.mark.asyncio
    async def test_no_issues_when_no_overflow(self, tmp_path):
        """Test no issues when page has no overflow."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasOverflow": False,
            "viewportWidth": 1920,
            "scrollWidth": 1920,
            "overflowAmount": 0,
            "offendingElements": [],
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
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_detects_horizontal_overflow(self, tmp_path):
        """Test detection of horizontal overflow."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasOverflow": True,
            "viewportWidth": 375,
            "scrollWidth": 450,
            "overflowAmount": 75,
            "offendingElements": [
                {
                    "tag": "img",
                    "id": "",
                    "classes": "hero-image",
                    "width": 500,
                    "right": 450,
                    "overflow": 75,
                    "selector": ".hero-image",
                },
            ],
        })

        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="mobile",
            viewport_width=375,
            viewport_height=812,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 1
        assert "overflow" in issues[0].description.lower()
        assert "75" in issues[0].description

    @pytest.mark.asyncio
    async def test_severity_based_on_overflow_amount(self, tmp_path):
        """Test severity is based on overflow amount."""
        page = AsyncMock()
        
        # Large overflow should be HIGH severity
        page.evaluate = AsyncMock(return_value={
            "hasOverflow": True,
            "viewportWidth": 375,
            "scrollWidth": 500,
            "overflowAmount": 125,  # > 50px
            "offendingElements": [],
        })

        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="mobile",
            viewport_width=375,
            viewport_height=812,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 1
        assert issues[0].severity == Severity.HIGH

    @pytest.mark.asyncio
    async def test_identifies_offending_elements(self, tmp_path):
        """Test that offending elements are identified in the description."""
        page = AsyncMock()
        page.evaluate = AsyncMock(return_value={
            "hasOverflow": True,
            "viewportWidth": 375,
            "scrollWidth": 400,
            "overflowAmount": 25,
            "offendingElements": [
                {
                    "tag": "table",
                    "id": "data-table",
                    "classes": "wp-block-table",
                    "width": 600,
                    "right": 400,
                    "overflow": 25,
                    "selector": "#data-table",
                },
            ],
        })

        evidence_collector = MagicMock(spec=EvidenceCollector)
        evidence_collector.collect_full_evidence = AsyncMock(return_value=Evidence())

        context = ScanContext(
            url="https://example.com/",
            base_url="https://example.com",
            page_path="/",
            viewport="mobile",
            viewport_width=375,
            viewport_height=812,
            evidence_collector=evidence_collector,
        )

        issues = await self.rule.check(page, context)

        assert len(issues) == 1
        assert "table" in issues[0].description.lower()
