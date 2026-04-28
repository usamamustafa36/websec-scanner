"""Rules module with base class and registry."""

from wp_qa_scanner.rules.base import BaseRule, ScanContext
from wp_qa_scanner.rules.registry import RuleRegistry

__all__ = ["BaseRule", "ScanContext", "RuleRegistry"]
