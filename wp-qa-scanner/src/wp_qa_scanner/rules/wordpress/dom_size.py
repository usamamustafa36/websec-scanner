"""
Excessive DOM Size Detection Rule (WP012).

Detects pages with excessive DOM complexity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class DOMSizeRule(BaseRule):
    """
    Detect excessive DOM size.

    Large DOM trees can slow down page performance, especially on mobile devices.
    """

    rule_id = "WP012"
    name = "Excessive DOM Size"
    category = IssueCategory.PERFORMANCE
    default_severity = Severity.MEDIUM
    description = (
        "Checks if the page DOM exceeds recommended limits for optimal "
        "performance (1500 nodes warning, 3000 nodes problem)."
    )
    remediation_template = (
        "Reduce DOM complexity:\n"
        "1. Remove unnecessary wrapper divs\n"
        "2. Use virtualization for long lists\n"
        "3. Lazy-load content below the fold\n"
        "4. Remove hidden elements rather than hiding with CSS\n"
        "5. Review page builder output for excessive nesting"
    )
    tags = ["performance", "dom", "speed"]

    # Thresholds based on Google Lighthouse recommendations
    WARNING_THRESHOLD = 1500
    PROBLEM_THRESHOLD = 3000
    MAX_DEPTH_THRESHOLD = 32
    MAX_CHILDREN_THRESHOLD = 60

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for excessive DOM size."""
        issues: list[Issue] = []

        # Analyze DOM structure
        dom_check = await page.evaluate("""
            () => {
                const allElements = document.querySelectorAll('*');
                const totalNodes = allElements.length;
                
                // Calculate max depth
                let maxDepth = 0;
                let deepestElement = null;
                
                function getDepth(el) {
                    let depth = 0;
                    let current = el;
                    while (current.parentElement) {
                        depth++;
                        current = current.parentElement;
                    }
                    return depth;
                }
                
                // Find element with most children
                let maxChildren = 0;
                let widestElement = null;
                
                for (const el of allElements) {
                    // Check depth
                    const depth = getDepth(el);
                    if (depth > maxDepth) {
                        maxDepth = depth;
                        deepestElement = {
                            tag: el.tagName.toLowerCase(),
                            id: el.id,
                            classes: el.className.split(' ').slice(0, 2).join('.'),
                        };
                    }
                    
                    // Check children count
                    const childCount = el.children.length;
                    if (childCount > maxChildren) {
                        maxChildren = childCount;
                        widestElement = {
                            tag: el.tagName.toLowerCase(),
                            id: el.id,
                            classes: el.className.split(' ').slice(0, 2).join('.'),
                        };
                    }
                }
                
                // Identify heavy sections
                const heavySections = [];
                const sections = document.querySelectorAll('section, article, div[class*="container"], .elementor-section, .wp-block-group');
                
                for (const section of sections) {
                    const nodeCount = section.querySelectorAll('*').length;
                    if (nodeCount > 200) {
                        heavySections.push({
                            tag: section.tagName.toLowerCase(),
                            id: section.id,
                            classes: section.className.split(' ').filter(c => c).slice(0, 2).join('.'),
                            nodeCount,
                        });
                    }
                }
                
                // Sort by size
                heavySections.sort((a, b) => b.nodeCount - a.nodeCount);
                
                return {
                    totalNodes,
                    maxDepth,
                    deepestElement,
                    maxChildren,
                    widestElement,
                    heavySections: heavySections.slice(0, 5),
                    // Check for page builder indicators
                    hasElementor: !!document.querySelector('.elementor'),
                    hasWPBakery: !!document.querySelector('.vc_row'),
                    hasDivi: !!document.querySelector('.et_pb_section'),
                    hasGutenberg: !!document.querySelector('.wp-block-'),
                };
            }
        """)

        total_nodes = dom_check.get("totalNodes", 0)
        max_depth = dom_check.get("maxDepth", 0)
        max_children = dom_check.get("maxChildren", 0)

        # Check total node count
        if total_nodes > self.PROBLEM_THRESHOLD:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "dom_size_critical"
            )

            heavy_sections = dom_check.get("heavySections", [])
            sections_info = ", ".join([
                f"{s['tag']}.{s['classes']} ({s['nodeCount']} nodes)"
                for s in heavy_sections[:3]
            ]) if heavy_sections else "N/A"

            # Check for page builder
            builder = None
            if dom_check.get("hasElementor"):
                builder = "Elementor"
            elif dom_check.get("hasWPBakery"):
                builder = "WPBakery"
            elif dom_check.get("hasDivi"):
                builder = "Divi"

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Excessive DOM size: {total_nodes} elements (recommended: <{self.WARNING_THRESHOLD}). "
                    f"Heaviest sections: {sections_info}"
                ),
                detection_method="Counted all DOM elements using querySelectorAll('*').",
                technical_details=(
                    f"Total nodes: {total_nodes}\n"
                    f"Max depth: {max_depth}\n"
                    f"Max children in single element: {max_children}\n"
                    f"Page builder detected: {builder or 'None'}"
                ),
                severity=Severity.HIGH,
                remediation_hint=(
                    f"DOM has {total_nodes} nodes (should be < {self.WARNING_THRESHOLD}).\n"
                    + (f"Consider optimizing {builder} output by reducing sections/columns.\n" if builder else "")
                    + "Strategies:\n"
                    "- Remove hidden elements from DOM instead of CSS display:none\n"
                    "- Virtualize long lists/tables\n"
                    "- Lazy-load below-fold content\n"
                    "- Reduce page builder nesting"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        elif total_nodes > self.WARNING_THRESHOLD:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"DOM size is approaching limits: {total_nodes} elements "
                    f"(warning at {self.WARNING_THRESHOLD}, problem at {self.PROBLEM_THRESHOLD})."
                ),
                detection_method="Counted all DOM elements.",
                severity=Severity.LOW,
                viewport=context.viewport,
            ))

        # Check max depth
        if max_depth > self.MAX_DEPTH_THRESHOLD:
            deepest = dom_check.get("deepestElement", {})
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Excessive DOM nesting depth: {max_depth} levels "
                    f"(recommended: <{self.MAX_DEPTH_THRESHOLD}). "
                    f"Deepest: {deepest.get('tag', 'unknown')}"
                ),
                detection_method="Calculated maximum nesting depth of DOM tree.",
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Reduce DOM nesting by:\n"
                    "- Flattening unnecessary wrapper elements\n"
                    "- Using CSS Grid/Flexbox instead of nested divs\n"
                    "- Reviewing page builder section/column structure"
                ),
                viewport=context.viewport,
            ))

        # Check max children
        if max_children > self.MAX_CHILDREN_THRESHOLD:
            widest = dom_check.get("widestElement", {})
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Element with too many direct children: {max_children} children "
                    f"in {widest.get('tag', 'unknown')} "
                    f"(recommended: <{self.MAX_CHILDREN_THRESHOLD})."
                ),
                detection_method="Found element with most direct children.",
                severity=Severity.LOW,
                remediation_hint=(
                    "Consider virtualizing or paginating lists with many items. "
                    "Use lazy loading for gallery/grid items."
                ),
                viewport=context.viewport,
            ))

        return issues
