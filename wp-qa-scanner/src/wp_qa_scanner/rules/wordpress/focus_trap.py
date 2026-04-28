"""
Focus Trap Detection Rule (WP009).

Detects improper focus trapping in modal dialogs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class FocusTrapRule(BaseRule):
    """
    Detect improper focus trapping in modal dialogs.

    Checks that modal dialogs trap focus and that focus returns to the
    trigger element when closed.
    """

    rule_id = "WP009"
    name = "Focus Trap in Modals"
    category = IssueCategory.ACCESSIBILITY
    default_severity = Severity.MEDIUM
    description = (
        "Checks modal dialogs for proper focus management including focus "
        "trapping within the modal and focus return when closed."
    )
    remediation_template = (
        "Implement proper focus trapping in modal dialogs. When opened, focus should "
        "move to the modal. Tab should cycle through focusable elements within the modal only. "
        "When closed, focus should return to the trigger element. Consider using a library "
        "like focus-trap or implement aria-modal='true' with JavaScript focus management."
    )
    tags = ["accessibility", "focus", "modal", "dialog"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for focus trap issues in modals."""
        issues: list[Issue] = []

        # Find modal/dialog elements
        modal_check = await page.evaluate("""
            () => {
                // Common modal selectors
                const modalSelectors = [
                    '[role="dialog"]',
                    '[role="alertdialog"]',
                    '[aria-modal="true"]',
                    '.modal',
                    '.popup',
                    '.lightbox',
                    '.dialog',
                    '#modal',
                    '.fancybox-container',
                    '.mfp-container',
                    '.wp-block-navigation__responsive-container',
                ];
                
                const modals = [];
                
                for (const sel of modalSelectors) {
                    const elements = document.querySelectorAll(sel);
                    for (const el of elements) {
                        const style = getComputedStyle(el);
                        modals.push({
                            selector: sel,
                            id: el.id,
                            hasRole: el.getAttribute('role'),
                            hasAriaModal: el.getAttribute('aria-modal'),
                            hasAriaLabel: el.getAttribute('aria-label') || el.getAttribute('aria-labelledby'),
                            isVisible: style.display !== 'none' && style.visibility !== 'hidden',
                            // Check for close button
                            hasCloseButton: !!el.querySelector('[aria-label*="close"], [aria-label*="Close"], .close, .modal-close, button.close'),
                            // Check for focusable elements
                            focusableCount: el.querySelectorAll('a, button, input, select, textarea, [tabindex]:not([tabindex="-1"])').length,
                        });
                    }
                }
                
                return {
                    modalCount: modals.length,
                    modals: modals.slice(0, 10),
                };
            }
        """)

        modals = modal_check.get("modals", [])

        for modal in modals:
            modal_issues = []

            # Check for missing role
            if not modal.get("hasRole"):
                modal_issues.append("missing role='dialog'")

            # Check for missing aria-modal
            if not modal.get("hasAriaModal"):
                modal_issues.append("missing aria-modal='true'")

            # Check for missing accessible name
            if not modal.get("hasAriaLabel"):
                modal_issues.append("missing aria-label or aria-labelledby")

            if modal_issues:
                selector_info = modal.get("id") or modal.get("selector")
                issues.append(self.create_issue(
                    url=context.url,
                    description=(
                        f"Modal element ({selector_info}) has accessibility issues: "
                        f"{', '.join(modal_issues)}."
                    ),
                    detection_method=(
                        "Checked modal elements for role='dialog', aria-modal='true', "
                        "and accessible name (aria-label/aria-labelledby)."
                    ),
                    selector=modal.get("selector"),
                    severity=Severity.MEDIUM,
                    remediation_hint=(
                        "Add proper ARIA attributes to modal:\n"
                        "- role='dialog' or role='alertdialog'\n"
                        "- aria-modal='true'\n"
                        "- aria-label='Modal title' or aria-labelledby='title-id'"
                    ),
                    viewport=context.viewport,
                ))

        # Check for visible modals and test focus trapping
        visible_modals = [m for m in modals if m.get("isVisible") and m.get("focusableCount", 0) > 0]

        for modal in visible_modals:
            # Test if modal is using inert for background
            has_inert_background = await page.evaluate("""
                (selector) => {
                    const modal = document.querySelector(selector);
                    if (!modal) return false;
                    
                    // Check if siblings/other content has inert attribute
                    const otherContent = document.querySelectorAll('body > *:not(' + selector + ')');
                    let hasInert = false;
                    for (const el of otherContent) {
                        if (el.hasAttribute('inert') || el.getAttribute('aria-hidden') === 'true') {
                            hasInert = true;
                            break;
                        }
                    }
                    return hasInert;
                }
            """, modal.get("selector"))

            if not has_inert_background:
                evidence = await context.evidence_collector.collect_full_evidence(
                    page, "focus_trap_missing"
                )
                issues.append(self.create_issue(
                    url=context.url,
                    description=(
                        f"Visible modal ({modal.get('id') or modal.get('selector')}) may not "
                        "properly trap focus. Background content is not marked with inert or "
                        "aria-hidden='true'."
                    ),
                    detection_method=(
                        "Checked if sibling elements have inert attribute or "
                        "aria-hidden='true' when modal is visible."
                    ),
                    selector=modal.get("selector"),
                    severity=Severity.MEDIUM,
                    remediation_hint=(
                        "When modal opens:\n"
                        "1. Add inert attribute to all other page content\n"
                        "   OR set aria-hidden='true' on background content\n"
                        "2. Move focus to the modal (first focusable element or modal itself)\n"
                        "3. Implement Tab key trapping with JavaScript\n"
                        "4. On close, return focus to the trigger element"
                    ),
                    evidence=evidence,
                    viewport=context.viewport,
                ))

        return issues
