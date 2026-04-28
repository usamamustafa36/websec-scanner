"""Tests for rule registry."""

import pytest

from wp_qa_scanner.rules.base import BaseRule, ScanContext
from wp_qa_scanner.rules.registry import RuleRegistry, get_registry, reset_registry
from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.config import RulesConfig


class MockRule(BaseRule):
    """Mock rule for testing."""
    
    rule_id = "TEST001"
    name = "Test Rule"
    category = IssueCategory.THEME
    default_severity = Severity.MEDIUM
    description = "A test rule for unit testing."
    remediation_template = "Test remediation hint."
    
    async def check(self, page, context) -> list:
        return []


class MockRule2(BaseRule):
    """Second mock rule for testing."""
    
    rule_id = "TEST002"
    name = "Test Rule 2"
    category = IssueCategory.ACCESSIBILITY
    default_severity = Severity.HIGH
    description = "Another test rule."
    remediation_template = "Test remediation."
    
    async def check(self, page, context) -> list:
        return []


class TestRuleRegistry:
    """Tests for RuleRegistry."""

    def setup_method(self):
        """Reset registry before each test."""
        reset_registry()
        self.registry = RuleRegistry()

    def test_register_rule(self):
        """Test registering a rule."""
        self.registry.register(MockRule)
        
        assert "TEST001" in self.registry
        assert self.registry.count() == 1

    def test_register_duplicate_raises(self):
        """Test that registering duplicate rule ID raises error."""
        self.registry.register(MockRule)
        
        with pytest.raises(ValueError, match="conflict"):
            self.registry.register(MockRule)

    def test_get_rule(self):
        """Test getting a rule by ID."""
        self.registry.register(MockRule)
        
        rule_class = self.registry.get("TEST001")
        
        assert rule_class is MockRule

    def test_get_nonexistent_rule(self):
        """Test getting a nonexistent rule returns None."""
        result = self.registry.get("NONEXISTENT")
        
        assert result is None

    def test_list_all(self):
        """Test listing all registered rules."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        rules = self.registry.list_all()
        
        assert len(rules) == 2
        assert any(r.rule_id == "TEST001" for r in rules)
        assert any(r.rule_id == "TEST002" for r in rules)

    def test_filter_enabled_all(self):
        """Test filtering with all rules enabled."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        config = RulesConfig(enabled=["*"], disabled=[])
        enabled = self.registry.filter_enabled(config)
        
        assert len(enabled) == 2

    def test_filter_enabled_specific(self):
        """Test filtering with specific rules enabled."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        config = RulesConfig(enabled=["TEST001"], disabled=[])
        enabled = self.registry.filter_enabled(config)
        
        assert len(enabled) == 1
        assert enabled[0].rule_id == "TEST001"

    def test_filter_disabled(self):
        """Test filtering with rules disabled."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        config = RulesConfig(enabled=["*"], disabled=["TEST001"])
        enabled = self.registry.filter_enabled(config)
        
        assert len(enabled) == 1
        assert enabled[0].rule_id == "TEST002"

    def test_filter_by_category(self):
        """Test filtering rules by category."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        theme_rules = self.registry.filter_by_category(IssueCategory.THEME)
        
        assert len(theme_rules) == 1
        assert theme_rules[0].rule_id == "TEST001"

    def test_filter_by_severity(self):
        """Test filtering rules by minimum severity."""
        self.registry.register(MockRule)
        self.registry.register(MockRule2)
        
        high_rules = self.registry.filter_by_severity(Severity.HIGH)
        
        assert len(high_rules) == 1
        assert high_rules[0].rule_id == "TEST002"


class TestGlobalRegistry:
    """Tests for global registry functions."""

    def setup_method(self):
        """Reset global registry before each test."""
        reset_registry()

    def test_get_registry_creates_instance(self):
        """Test that get_registry creates a singleton."""
        registry1 = get_registry()
        registry2 = get_registry()
        
        assert registry1 is registry2

    def test_reset_registry(self):
        """Test that reset_registry clears the global instance."""
        registry1 = get_registry()
        reset_registry()
        registry2 = get_registry()
        
        assert registry1 is not registry2
