"""
Color Contrast Detection Rule (WP010).

Detects WCAG color contrast failures.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class ColorContrastRule(BaseRule):
    """
    Detect color contrast failures against WCAG guidelines.

    Checks text elements for sufficient contrast ratio against their
    background colors.
    """

    rule_id = "WP010"
    name = "Color Contrast Failures"
    category = IssueCategory.ACCESSIBILITY
    default_severity = Severity.HIGH
    description = (
        "Checks text elements for WCAG 2.1 color contrast compliance. "
        "Normal text requires 4.5:1, large text requires 3:1."
    )
    remediation_template = (
        "Increase the contrast between text and background colors. WCAG 2.1 AA requires:\n"
        "- Normal text (<18pt or <14pt bold): 4.5:1 contrast ratio\n"
        "- Large text (>=18pt or >=14pt bold): 3:1 contrast ratio\n"
        "Use tools like WebAIM Contrast Checker to find compliant color combinations."
    )
    tags = ["accessibility", "wcag", "color", "contrast"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for color contrast issues."""
        issues: list[Issue] = []

        # Check contrast for visible text elements
        contrast_check = await page.evaluate("""
            () => {
                // Parse color to RGB
                function parseColor(colorStr) {
                    if (!colorStr || colorStr === 'transparent') return null;
                    
                    // Handle rgb/rgba
                    let match = colorStr.match(/rgba?\\s*\\(\\s*(\\d+)\\s*,\\s*(\\d+)\\s*,\\s*(\\d+)/);
                    if (match) {
                        return {
                            r: parseInt(match[1]),
                            g: parseInt(match[2]),
                            b: parseInt(match[3])
                        };
                    }
                    
                    // Handle hex
                    match = colorStr.match(/#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i);
                    if (match) {
                        return {
                            r: parseInt(match[1], 16),
                            g: parseInt(match[2], 16),
                            b: parseInt(match[3], 16)
                        };
                    }
                    
                    return null;
                }
                
                // Calculate relative luminance
                function getLuminance(rgb) {
                    const [r, g, b] = [rgb.r, rgb.g, rgb.b].map(c => {
                        c = c / 255;
                        return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
                    });
                    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
                }
                
                // Calculate contrast ratio
                function getContrastRatio(color1, color2) {
                    const l1 = getLuminance(color1);
                    const l2 = getLuminance(color2);
                    const lighter = Math.max(l1, l2);
                    const darker = Math.min(l1, l2);
                    return (lighter + 0.05) / (darker + 0.05);
                }
                
                // Get effective background color (traversing up the DOM)
                function getEffectiveBackground(el) {
                    let current = el;
                    while (current) {
                        const bg = getComputedStyle(current).backgroundColor;
                        const parsed = parseColor(bg);
                        if (parsed && bg !== 'rgba(0, 0, 0, 0)') {
                            return parsed;
                        }
                        current = current.parentElement;
                    }
                    // Default to white
                    return { r: 255, g: 255, b: 255 };
                }
                
                // Check if text is large (>= 18pt or >= 14pt bold)
                function isLargeText(el) {
                    const style = getComputedStyle(el);
                    const fontSize = parseFloat(style.fontSize);
                    const fontWeight = parseInt(style.fontWeight) || 400;
                    
                    // 18pt = 24px, 14pt = 18.67px
                    return fontSize >= 24 || (fontSize >= 18.67 && fontWeight >= 700);
                }
                
                const failures = [];
                const textElements = document.querySelectorAll('p, span, a, h1, h2, h3, h4, h5, h6, li, td, th, label, button');
                
                for (const el of textElements) {
                    // Skip hidden elements
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    
                    const style = getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') continue;
                    
                    // Skip elements with no text
                    if (!el.textContent.trim()) continue;
                    
                    const textColor = parseColor(style.color);
                    if (!textColor) continue;
                    
                    const bgColor = getEffectiveBackground(el);
                    const ratio = getContrastRatio(textColor, bgColor);
                    const isLarge = isLargeText(el);
                    const required = isLarge ? 3 : 4.5;
                    
                    if (ratio < required) {
                        failures.push({
                            tag: el.tagName.toLowerCase(),
                            text: el.textContent.trim().slice(0, 50),
                            textColor: style.color,
                            bgColor: style.backgroundColor,
                            ratio: ratio.toFixed(2),
                            required: required,
                            isLarge,
                            selector: el.id ? `#${el.id}` : 
                                     (el.className ? `.${el.className.split(' ')[0]}` : el.tagName.toLowerCase()),
                        });
                        
                        if (failures.length >= 10) break;
                    }
                }
                
                return {
                    failureCount: failures.length,
                    failures,
                    hasMoreFailures: failures.length >= 10,
                };
            }
        """)

        failure_count = contrast_check.get("failureCount", 0)

        if failure_count > 0:
            failures = contrast_check.get("failures", [])

            # Build detailed description
            examples = "; ".join([
                f"{f['tag']} ({f['ratio']}:1 vs required {f['required']}:1)"
                for f in failures[:3]
            ])

            evidence = await context.evidence_collector.collect_full_evidence(
                page, "contrast_failures"
            )

            severity = Severity.HIGH if failure_count >= 5 else Severity.MEDIUM

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"{failure_count}+ text elements have insufficient color contrast. "
                    f"Examples: {examples}"
                    f"{'...(more)' if contrast_check.get('hasMoreFailures') else ''}"
                ),
                detection_method=(
                    "Calculated contrast ratio between text color and effective "
                    "background color for visible text elements."
                ),
                technical_details=(
                    "Failed elements:\n" +
                    "\n".join([
                        f"- {f['tag']}: \"{f['text'][:30]}...\" - {f['ratio']}:1 "
                        f"(needs {f['required']}:1) - color: {f['textColor']}"
                        for f in failures[:5]
                    ])
                ),
                severity=severity,
                remediation_hint=(
                    "Update CSS colors to meet WCAG 2.1 AA requirements:\n"
                    "- Normal text: minimum 4.5:1 contrast ratio\n"
                    "- Large text (18pt+ or 14pt+ bold): minimum 3:1\n"
                    "Use browser devtools or WebAIM Contrast Checker to test combinations."
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues
