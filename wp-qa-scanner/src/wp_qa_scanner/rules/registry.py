"""
Rule registry with plugin-based auto-discovery.

Automatically discovers and loads rules from packages without editing core code.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from typing import Any

from wp_qa_scanner.config import RulesConfig
from wp_qa_scanner.models import IssueCategory, RuleInfo, Severity
from wp_qa_scanner.rules.base import BaseRule


class RuleRegistry:
    """
    Registry for WordPress QA rules with auto-discovery.

    Provides plugin-based rule loading, filtering, and lookup.
    """

    def __init__(self):
        self._rules: dict[str, type[BaseRule]] = {}
        self._initialized = False

    def register(self, rule_class: type[BaseRule]) -> None:
        """
        Register a rule class.

        Args:
            rule_class: Rule class to register

        Raises:
            ValueError: If rule_id conflicts with existing rule
        """
        if not hasattr(rule_class, "rule_id"):
            raise ValueError(f"Rule class {rule_class.__name__} missing rule_id attribute")

        rule_id = rule_class.rule_id
        if rule_id in self._rules:
            existing = self._rules[rule_id].__name__
            raise ValueError(
                f"Rule ID '{rule_id}' conflict: {rule_class.__name__} vs {existing}"
            )

        self._rules[rule_id] = rule_class

    def discover(self, package_name: str = "wp_qa_scanner.rules.wordpress") -> int:
        """
        Auto-discover rules from a package.

        Scans all modules in the package and registers any BaseRule subclasses.

        Args:
            package_name: Dotted package path to scan

        Returns:
            Number of rules discovered
        """
        try:
            package = importlib.import_module(package_name)
        except ImportError as e:
            raise ImportError(f"Could not import rule package: {package_name}") from e

        count = 0

        # Iterate over all modules in the package
        if hasattr(package, "__path__"):
            for _, module_name, _ in pkgutil.iter_modules(package.__path__):
                full_name = f"{package_name}.{module_name}"
                try:
                    module = importlib.import_module(full_name)

                    # Find all BaseRule subclasses in the module
                    for name, obj in inspect.getmembers(module, inspect.isclass):
                        if (
                            issubclass(obj, BaseRule)
                            and obj is not BaseRule
                            and hasattr(obj, "rule_id")
                        ):
                            try:
                                self.register(obj)
                                count += 1
                            except ValueError:
                                # Skip duplicate registrations
                                pass

                except ImportError:
                    # Skip modules that fail to import
                    continue

        self._initialized = True
        return count

    def get(self, rule_id: str) -> type[BaseRule] | None:
        """
        Get a rule class by ID.

        Args:
            rule_id: Rule identifier (e.g., "WP001")

        Returns:
            Rule class or None if not found
        """
        return self._rules.get(rule_id)

    def get_all(self) -> dict[str, type[BaseRule]]:
        """Get all registered rules."""
        return self._rules.copy()

    def list_all(self) -> list[RuleInfo]:
        """
        Get metadata for all registered rules.

        Returns:
            List of RuleInfo objects
        """
        return [
            RuleInfo(
                rule_id=cls.rule_id,
                name=cls.name,
                category=cls.category,
                default_severity=cls.default_severity,
                description=cls.description,
            )
            for cls in self._rules.values()
        ]

    def filter_enabled(self, config: RulesConfig) -> list[type[BaseRule]]:
        """
        Get rules enabled by configuration.

        Processes enabled/disabled lists from config.

        Args:
            config: RulesConfig with enabled/disabled lists

        Returns:
            List of enabled rule classes
        """
        result: list[type[BaseRule]] = []

        # Determine which rules are enabled
        if "*" in config.enabled:
            # All rules enabled by default
            enabled_ids = set(self._rules.keys())
        else:
            enabled_ids = set(config.enabled)

        # Remove disabled rules
        enabled_ids -= set(config.disabled)

        # Build result list
        for rule_id in enabled_ids:
            if rule_id in self._rules:
                result.append(self._rules[rule_id])

        return result

    def filter_by_category(self, category: IssueCategory) -> list[type[BaseRule]]:
        """Get rules by category."""
        return [
            cls for cls in self._rules.values()
            if cls.category == category
        ]

    def filter_by_severity(
        self,
        min_severity: Severity = Severity.INFO,
    ) -> list[type[BaseRule]]:
        """Get rules at or above a minimum severity."""
        return [
            cls for cls in self._rules.values()
            if cls.default_severity >= min_severity
        ]

    def count(self) -> int:
        """Get number of registered rules."""
        return len(self._rules)

    def __contains__(self, rule_id: str) -> bool:
        return rule_id in self._rules

    def __len__(self) -> int:
        return len(self._rules)


# Global registry instance
_global_registry: RuleRegistry | None = None


def get_registry() -> RuleRegistry:
    """
    Get the global rule registry.

    Creates and initializes the registry on first call.
    """
    global _global_registry

    if _global_registry is None:
        _global_registry = RuleRegistry()
        try:
            _global_registry.discover()
        except ImportError:
            # Package not found - registry will be empty
            pass

    return _global_registry


def reset_registry() -> None:
    """Reset the global registry (mainly for testing)."""
    global _global_registry
    _global_registry = None
