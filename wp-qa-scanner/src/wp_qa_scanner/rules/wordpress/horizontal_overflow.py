"""
Horizontal Overflow Detection Rule (WP007).

Detects horizontal scrolling issues on common breakpoints.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class HorizontalOverflowRule(BaseRule):
    """
    Detect horizontal overflow and unwanted horizontal scrolling.

    Checks for elements causing horizontal overflow at the current viewport.
    """

    rule_id = "WP007"
    name = "Horizontal Overflow Detection"
    category = IssueCategory.UX
    default_severity = Severity.MEDIUM
    description = (
        "Detects horizontal scrolling issues by finding elements that extend "
        "beyond the viewport width."
    )
    remediation_template = (
        "Add 'overflow-x: hidden' to the body or fix the specific elements causing overflow. "
        "Common causes: fixed-width elements, images without max-width: 100%, "
        "negative margins, and absolutely positioned elements. Use CSS: "
        "img { max-width: 100%; height: auto; }"
    )
    tags = ["responsive", "layout", "mobile"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for horizontal overflow."""
        issues: list[Issue] = []

        # Check for horizontal overflow
        overflow_check = await page.evaluate("""
            () => {
                const docWidth = document.documentElement.clientWidth;
                const bodyWidth = document.body.scrollWidth;
                const htmlWidth = document.documentElement.scrollWidth;
                
                const hasOverflow = Math.max(bodyWidth, htmlWidth) > docWidth;
                const overflowAmount = Math.max(bodyWidth, htmlWidth) - docWidth;
                
                // Find elements causing overflow
                const offendingElements = [];
                
                if (hasOverflow) {
                    const allElements = document.querySelectorAll('*');
                    
                    for (const el of allElements) {
                        const rect = el.getBoundingClientRect();
                        // Element extends beyond right edge
                        if (rect.right > docWidth + 5) {
                            // Skip elements that are visually hidden
                            const style = getComputedStyle(el);
                            if (style.display === 'none' || style.visibility === 'hidden') {
                                continue;
                            }
                            
                            offendingElements.push({
                                tag: el.tagName.toLowerCase(),
                                id: el.id,
                                classes: el.className.split(' ').filter(c => c).slice(0, 3).join('.'),
                                width: rect.width,
                                right: rect.right,
                                overflow: rect.right - docWidth,
                                selector: el.id ? `#${el.id}` : 
                                         (el.className ? `.${el.className.split(' ')[0]}` : el.tagName.toLowerCase()),
                            });
                            
                            if (offendingElements.length >= 5) break;
                        }
                    }
                }
                
                return {
                    hasOverflow,
                    viewportWidth: docWidth,
                    scrollWidth: Math.max(bodyWidth, htmlWidth),
                    overflowAmount,
                    offendingElements,
                };
            }
        """)

        if overflow_check.get("hasOverflow"):
            overflow_amount = overflow_check.get("overflowAmount", 0)
            offenders = overflow_check.get("offendingElements", [])

            # Build description of problematic elements
            if offenders:
                offender_desc = ", ".join([
                    f"{el['tag']}{'#'+el['id'] if el['id'] else ''}"
                    f"{'.' + el['classes'] if el['classes'] else ''}"
                    f" ({el['overflow']:.0f}px overflow)"
                    for el in offenders[:3]
                ])
            else:
                offender_desc = "Could not identify specific elements"

            evidence = await context.evidence_collector.collect_full_evidence(
                page,
                f"horizontal_overflow_{context.viewport}",
                selector=offenders[0]["selector"] if offenders else None,
            )

            severity = Severity.HIGH if overflow_amount > 50 else Severity.MEDIUM

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Horizontal overflow detected ({overflow_amount:.0f}px beyond viewport). "
                    f"Problematic elements: {offender_desc}"
                ),
                detection_method=(
                    f"Compared scrollWidth ({overflow_check.get('scrollWidth')}px) to "
                    f"clientWidth ({overflow_check.get('viewportWidth')}px) and identified "
                    f"elements extending beyond viewport."
                ),
                technical_details=(
                    f"Viewport: {overflow_check.get('viewportWidth')}px, "
                    f"Content: {overflow_check.get('scrollWidth')}px, "
                    f"Overflow: {overflow_amount}px"
                ),
                selector=offenders[0]["selector"] if offenders else None,
                severity=severity,
                remediation_hint=(
                    "Fix the identified elements. Common solutions:\n"
                    "1. Add max-width: 100% to images and media\n"
                    "2. Replace fixed widths with max-width or use vw units\n"
                    "3. Add overflow-x: hidden to body (temporary fix)\n"
                    "4. Check for negative margins on mobile\n"
                    "5. Ensure tables have overflow-x: auto wrapper"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues
