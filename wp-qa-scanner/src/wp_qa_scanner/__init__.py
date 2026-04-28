"""
WordPress UI/UX QA Scanner
==========================

A production-grade WordPress-specific UI/UX QA Scanner with plugin-based rule system,
evidence capture, and enterprise reporting.

Usage:
    wp-qa-scanner scan --config config.yaml
    wp-qa-scanner list-rules
    wp-qa-scanner run-rule --rule WP001 --url https://example.com
"""

__version__ = "1.0.0"
__author__ = "Augmenteck"

from wp_qa_scanner.config import ScanConfig
from wp_qa_scanner.models import Issue, Severity, IssueCategory
from wp_qa_scanner.rules.base import BaseRule
from wp_qa_scanner.rules.registry import RuleRegistry

__all__ = [
    "ScanConfig",
    "Issue",
    "Severity",
    "IssueCategory",
    "BaseRule",
    "RuleRegistry",
    "__version__",
]
