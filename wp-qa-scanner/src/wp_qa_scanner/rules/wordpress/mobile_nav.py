"""
Mobile Navigation Detection Rule (WP006).

Detects broken or inaccessible mobile navigation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class MobileNavRule(BaseRule):
    """
    Detect mobile navigation issues.

    Checks if mobile menu toggle is visible, clickable, and if the
    navigation is accessible on mobile viewports.
    """

    rule_id = "WP006"
    name = "Mobile Navigation Issues"
    category = IssueCategory.UX
    default_severity = Severity.HIGH
    description = (
        "Checks if mobile navigation is functional, including menu toggle "
        "visibility, clickability, and navigation accessibility."
    )
    remediation_template = (
        "Ensure mobile menu toggle button is visible and has proper click/tap handling. "
        "The button should have aria-expanded attribute and control a visible navigation. "
        "Test on actual mobile devices and use proper touch-target sizes (minimum 44x44px)."
    )
    tags = ["mobile", "navigation", "accessibility"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for mobile navigation issues."""
        issues: list[Issue] = []

        # Only check on mobile viewport
        if context.viewport != "mobile":
            return issues

        # Check for mobile navigation elements
        nav_check = await page.evaluate("""
            () => {
                // Common mobile menu toggle selectors
                const toggleSelectors = [
                    '.menu-toggle',
                    '.mobile-menu-toggle',
                    '.navbar-toggler',
                    '.hamburger',
                    '.mobile-nav-toggle',
                    'button.menu-toggle',
                    '[data-toggle="collapse"]',
                    '.wp-block-navigation__responsive-container-open',
                    'button[aria-controls*="menu"]',
                    'button[aria-controls*="nav"]',
                    '.nav-toggle',
                    '#menu-toggle',
                ];
                
                let toggle = null;
                let toggleSelector = null;
                
                for (const sel of toggleSelectors) {
                    const el = document.querySelector(sel);
                    if (el) {
                        toggle = el;
                        toggleSelector = sel;
                        break;
                    }
                }
                
                if (!toggle) {
                    // Try to find any button with hamburger-like content
                    const buttons = document.querySelectorAll('button, [role="button"]');
                    for (const btn of buttons) {
                        const rect = btn.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0 && rect.width < 100) {
                            // Check if it might be a menu button
                            const hasMenuText = btn.textContent.toLowerCase().includes('menu');
                            const hasAriaNav = btn.getAttribute('aria-controls')?.includes('nav');
                            const hasAriaMenu = btn.getAttribute('aria-controls')?.includes('menu');
                            if (hasMenuText || hasAriaNav || hasAriaMenu) {
                                toggle = btn;
                                toggleSelector = 'button (heuristic)';
                                break;
                            }
                        }
                    }
                }
                
                if (!toggle) {
                    return { hasToggle: false };
                }
                
                const rect = toggle.getBoundingClientRect();
                const style = getComputedStyle(toggle);
                
                return {
                    hasToggle: true,
                    toggleSelector,
                    isVisible: rect.width > 0 && rect.height > 0 && 
                               style.display !== 'none' && 
                               style.visibility !== 'hidden',
                    toggleRect: {
                        width: rect.width,
                        height: rect.height,
                        top: rect.top,
                        left: rect.left,
                    },
                    hasAriaExpanded: toggle.hasAttribute('aria-expanded'),
                    ariaExpanded: toggle.getAttribute('aria-expanded'),
                    hasAriaControls: toggle.hasAttribute('aria-controls'),
                    ariaControls: toggle.getAttribute('aria-controls'),
                    hasAriaLabel: toggle.hasAttribute('aria-label') || 
                                  toggle.hasAttribute('aria-labelledby'),
                    touchTargetOk: rect.width >= 44 && rect.height >= 44,
                    isClickable: style.pointerEvents !== 'none',
                };
            }
        """)

        # No toggle found
        if not nav_check.get("hasToggle"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "mobile_nav_no_toggle"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "No mobile menu toggle button found. Mobile users may not be able "
                    "to access navigation."
                ),
                detection_method=(
                    "Searched for common mobile menu toggle selectors: .menu-toggle, "
                    ".hamburger, .navbar-toggler, etc."
                ),
                severity=Severity.CRITICAL,
                evidence=evidence,
                viewport=context.viewport,
            ))
            return issues

        # Toggle not visible
        if not nav_check.get("isVisible"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "mobile_nav_hidden"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Mobile menu toggle exists but is not visible. "
                    f"Found: {nav_check.get('toggleSelector')}"
                ),
                detection_method="Checked bounding rect and computed styles for visibility.",
                selector=nav_check.get("toggleSelector"),
                severity=Severity.HIGH,
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Touch target too small
        if not nav_check.get("touchTargetOk"):
            rect = nav_check.get("toggleRect", {})
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Mobile menu toggle touch target is too small "
                    f"({rect.get('width', 0):.0f}x{rect.get('height', 0):.0f}px). "
                    "Minimum recommended size is 44x44px."
                ),
                detection_method="Measured button bounding rect dimensions.",
                selector=nav_check.get("toggleSelector"),
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Increase the touch target size to at least 44x44 pixels. "
                    "Use padding to increase the clickable area without changing visual size."
                ),
                viewport=context.viewport,
            ))

        # Missing accessibility attributes
        if not nav_check.get("hasAriaExpanded"):
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Mobile menu toggle missing aria-expanded attribute. "
                    "Screen readers won't know if menu is open or closed."
                ),
                detection_method="Checked for aria-expanded attribute on toggle button.",
                selector=nav_check.get("toggleSelector"),
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Add aria-expanded='false' to the toggle button and update it to "
                    "'true' when the menu is opened via JavaScript."
                ),
                viewport=context.viewport,
            ))

        if not nav_check.get("hasAriaLabel"):
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Mobile menu toggle missing accessible name (aria-label). "
                    "Screen reader users won't know what the button does."
                ),
                detection_method="Checked for aria-label or aria-labelledby attribute.",
                selector=nav_check.get("toggleSelector"),
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Add aria-label='Open menu' or aria-label='Toggle navigation' "
                    "to the menu toggle button."
                ),
                viewport=context.viewport,
            ))

        # Try clicking the toggle and check if navigation appears
        if nav_check.get("isVisible") and nav_check.get("toggleSelector"):
            try:
                toggle_selector = nav_check.get("toggleSelector")
                # Skip heuristic matches for clicking
                if "heuristic" not in toggle_selector:
                    await page.click(toggle_selector, timeout=2000)
                    await page.wait_for_timeout(500)

                    # Check if navigation appeared
                    nav_visible = await page.evaluate("""
                        () => {
                            const navs = document.querySelectorAll('nav, .navigation, .main-navigation, .primary-menu, [role="navigation"]');
                            for (const nav of navs) {
                                const rect = nav.getBoundingClientRect();
                                const style = getComputedStyle(nav);
                                if (rect.height > 50 && style.display !== 'none' && style.visibility !== 'hidden') {
                                    return true;
                                }
                            }
                            return false;
                        }
                    """)

                    if not nav_visible:
                        evidence = await context.evidence_collector.collect_full_evidence(
                            page, "mobile_nav_not_opening"
                        )
                        issues.append(self.create_issue(
                            url=context.url,
                            description=(
                                "Mobile menu toggle clicked but navigation did not appear visible."
                            ),
                            detection_method="Clicked toggle button and checked for visible navigation element.",
                            selector=toggle_selector,
                            severity=Severity.HIGH,
                            evidence=evidence,
                            viewport=context.viewport,
                        ))
            except Exception:
                # Could not click toggle - not a failure per se
                pass

        return issues
