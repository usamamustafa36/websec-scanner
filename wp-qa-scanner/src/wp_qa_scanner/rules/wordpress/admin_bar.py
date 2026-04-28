"""
Admin Bar Layout Shift Detection Rule (WP004).

Detects Cumulative Layout Shift (CLS) issues caused by the WordPress admin bar.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class AdminBarLayoutShiftRule(BaseRule):
    """
    Detect layout shift and overlap issues from the WordPress admin bar.

    The admin bar adds 32px (desktop) or 46px (mobile) to the top of the page.
    If themes don't account for this, it can cause CLS and overlap issues.
    """

    rule_id = "WP004"
    name = "Admin Bar Layout Shift"
    category = IssueCategory.UX
    default_severity = Severity.MEDIUM
    description = (
        "Detects layout shift and content overlap caused by the WordPress "
        "admin bar when users are logged in."
    )
    remediation_template = (
        "Ensure your theme properly handles the admin bar. WordPress adds "
        "'admin-bar' class to <html> and applies margin-top to the HTML element. "
        "Fixed/sticky headers should account for the admin bar height (32px desktop, "
        "46px mobile). Use: html.admin-bar .your-header { top: 32px; }"
    )
    tags = ["ux", "layout", "admin-bar"]
    requires_auth = True

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for admin bar layout issues."""
        issues: list[Issue] = []

        # Check for admin bar presence and related layout issues
        admin_bar_check = await page.evaluate("""
            () => {
                const adminBar = document.getElementById('wpadminbar');
                const html = document.documentElement;
                const body = document.body;
                
                if (!adminBar) {
                    return { hasAdminBar: false };
                }
                
                const adminBarRect = adminBar.getBoundingClientRect();
                const adminBarHeight = adminBarRect.height;
                
                // Check for admin-bar class on html
                const hasAdminBarClass = html.classList.contains('admin-bar');
                
                // Get HTML margin-top
                const htmlMarginTop = parseFloat(getComputedStyle(html).marginTop);
                
                // Find fixed/sticky elements
                const fixedElements = [];
                document.querySelectorAll('*').forEach(el => {
                    const style = getComputedStyle(el);
                    if (style.position === 'fixed' || style.position === 'sticky') {
                        const rect = el.getBoundingClientRect();
                        // Only check elements near the top
                        if (rect.top < 100) {
                            fixedElements.push({
                                tag: el.tagName.toLowerCase(),
                                id: el.id,
                                classes: el.className.split(' ').slice(0, 3).join(' '),
                                top: style.top,
                                topValue: parseFloat(style.top) || 0,
                                hasProperOffset: parseFloat(style.top) >= 32 || 
                                                 rect.top >= adminBarHeight,
                            });
                        }
                    }
                });
                
                // Check for content overlap
                const overlap = (() => {
                    const firstContent = document.querySelector('main, #main, .main, article, .content');
                    if (!firstContent) return null;
                    const contentRect = firstContent.getBoundingClientRect();
                    return {
                        contentTop: contentRect.top,
                        overlapsAdminBar: contentRect.top < adminBarHeight,
                    };
                })();
                
                return {
                    hasAdminBar: true,
                    adminBarHeight,
                    hasAdminBarClass,
                    htmlMarginTop,
                    fixedElements,
                    overlap,
                    properlyOffset: htmlMarginTop >= 32 || hasAdminBarClass,
                };
            }
        """)

        # No admin bar present - skip checks
        if not admin_bar_check.get("hasAdminBar"):
            return issues

        admin_bar_height = admin_bar_check.get("adminBarHeight", 32)

        # Check if html element has admin-bar class
        if not admin_bar_check.get("hasAdminBarClass"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "admin_bar_no_class"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "HTML element missing 'admin-bar' class. This class is needed "
                    "for proper admin bar offset styling."
                ),
                detection_method="Checked for 'admin-bar' class on <html> element.",
                selector="html",
                severity=Severity.LOW,
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for fixed/sticky elements that may overlap
        fixed_elements = admin_bar_check.get("fixedElements", [])
        problematic_fixed = [
            el for el in fixed_elements
            if not el.get("hasProperOffset")
        ]

        if problematic_fixed:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "admin_bar_overlap"
            )
            affected_elements = ", ".join([
                f"{el['tag']}#{el['id']}" if el['id'] else f"{el['tag']}.{el['classes']}"
                for el in problematic_fixed[:3]
            ])
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Fixed/sticky elements may overlap with admin bar. "
                    f"Found {len(problematic_fixed)} element(s) without proper offset: "
                    f"{affected_elements}"
                ),
                detection_method=(
                    f"Found fixed/sticky elements with top position < {admin_bar_height}px."
                ),
                technical_details=(
                    f"Elements: {[el['tag'] + '(' + str(el['topValue']) + 'px)' for el in problematic_fixed]}"
                ),
                remediation_hint=(
                    f"Add CSS for admin bar offset: "
                    f"html.admin-bar .your-fixed-header {{ top: {admin_bar_height}px; }}"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for content overlap
        overlap = admin_bar_check.get("overlap")
        if overlap and overlap.get("overlapsAdminBar"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "admin_bar_content_overlap"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Main content may be hidden behind admin bar. Content starts "
                    f"at {overlap.get('contentTop', 0):.0f}px from top, admin bar is "
                    f"{admin_bar_height}px tall."
                ),
                detection_method=(
                    "Compared main content bounding rect with admin bar height."
                ),
                selector="main, #main, .main, article",
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues

    async def should_run(self, page: "Page", context: ScanContext) -> bool:
        """Only run if user appears to be logged in."""
        # Check for admin bar even if not authenticated (simulates logged-in user)
        has_admin_bar = await page.evaluate(
            "() => !!document.getElementById('wpadminbar')"
        )
        return has_admin_bar or context.is_authenticated
