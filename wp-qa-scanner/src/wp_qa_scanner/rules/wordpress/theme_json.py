"""
Theme.json / Gutenberg Configuration Rule (WP003).

Detects potential theme.json misconfiguration and missing Gutenberg support.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class ThemeJsonRule(BaseRule):
    """
    Detect theme.json and Gutenberg configuration issues.

    Modern WordPress themes should support the block editor (Gutenberg)
    and use theme.json for configuration.
    """

    rule_id = "WP003"
    name = "Theme.json / Gutenberg Configuration"
    category = IssueCategory.THEME
    default_severity = Severity.MEDIUM
    description = (
        "Checks for proper theme.json configuration and Gutenberg block "
        "editor support indicators."
    )
    remediation_template = (
        "Add a theme.json file to your theme root with proper configuration. "
        "See: https://developer.wordpress.org/block-editor/how-to-guides/themes/theme-json/ "
        "Ensure theme supports block editor features with add_theme_support()."
    )
    tags = ["theme", "gutenberg", "block-editor"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for theme.json and Gutenberg support."""
        issues: list[Issue] = []

        # Check for Gutenberg/block editor indicators
        gutenberg_check = await page.evaluate("""
            () => {
                return {
                    // Global styles from theme.json
                    hasGlobalStyles: !!document.querySelector('style#global-styles-inline-css'),
                    
                    // Theme.json generated CSS custom properties
                    hasThemeJsonVars: !!document.querySelector(':root').style.cssText.includes('--wp--'),
                    
                    // Check for CSS custom properties in computed styles
                    hasCSSVars: (() => {
                        const root = getComputedStyle(document.documentElement);
                        const wpVars = [];
                        for (let i = 0; i < 500; i++) {
                            try {
                                const prop = root.item(i);
                                if (prop && prop.startsWith('--wp--')) {
                                    wpVars.push(prop);
                                }
                            } catch (e) { break; }
                        }
                        return wpVars.length > 0;
                    })(),
                    
                    // Block styles
                    hasBlockStyles: !!document.querySelector('style.wp-block-library, link[id*="wp-block"]'),
                    
                    // Editor styles
                    hasEditorStyles: !!document.querySelector('link[id*="editor-styles"]'),
                    
                    // Block-based content
                    hasBlocks: !!document.querySelector('[class*="wp-block-"]'),
                    
                    // Check for alignment support
                    hasAlignWide: !!document.querySelector('.alignwide, .alignfull'),
                    
                    // Layout support
                    hasLayoutStyles: !!document.querySelector('.is-layout-flow, .is-layout-constrained, .is-layout-flex'),
                    
                    // Count blocks
                    blockCount: document.querySelectorAll('[class*="wp-block-"]').length,
                    
                    // Specific block types found
                    blockTypes: [...new Set(
                        Array.from(document.querySelectorAll('[class*="wp-block-"]'))
                            .map(el => {
                                const match = el.className.match(/wp-block-([a-z0-9-]+)/);
                                return match ? match[1] : null;
                            })
                            .filter(Boolean)
                    )].slice(0, 10),
                };
            }
        """)

        # Check for missing global styles (theme.json not configured)
        if not gutenberg_check.get("hasGlobalStyles") and not gutenberg_check.get("hasBlockStyles"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "theme_json_missing"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "No theme.json global styles detected. The theme may not be "
                    "using theme.json for block editor configuration."
                ),
                detection_method=(
                    "Checked for #global-styles-inline-css style element and "
                    "wp-block library styles."
                ),
                severity=Severity.LOW,
                remediation_hint=(
                    "Create a theme.json file in your theme root. Start with a basic "
                    "configuration and add styles, settings, and custom templates."
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for blocks without proper styling
        if gutenberg_check.get("hasBlocks") and not gutenberg_check.get("hasBlockStyles"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "blocks_no_styles"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Block content detected but block library styles are missing. "
                    f"Found {gutenberg_check.get('blockCount', 0)} blocks."
                ),
                detection_method=(
                    "Found elements with wp-block-* classes but no block library "
                    "CSS included."
                ),
                technical_details=(
                    f"Block types found: {', '.join(gutenberg_check.get('blockTypes', []))}"
                ),
                remediation_hint=(
                    "Ensure block styles are enqueued. Check that wp_enqueue_scripts "
                    "includes block styles or that they're not being dequeued. "
                    "Use: wp_enqueue_style('wp-block-library');"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for wide alignment support
        has_wide_content = gutenberg_check.get("hasAlignWide", False)
        if gutenberg_check.get("hasBlocks") and not has_wide_content:
            # Only report if appears to need wide alignment
            wide_blocks = ["image", "cover", "gallery", "columns", "group"]
            found_blocks = gutenberg_check.get("blockTypes", [])
            needs_wide = any(b in found_blocks for b in wide_blocks)

            if needs_wide:
                issues.append(self.create_issue(
                    url=context.url,
                    description=(
                        "Theme may not support wide/full width alignments. "
                        "Blocks that could benefit from wide alignment were found."
                    ),
                    detection_method=(
                        "Found layout blocks (image, cover, gallery, columns) but "
                        "no .alignwide or .alignfull elements."
                    ),
                    severity=Severity.LOW,
                    remediation_hint=(
                        "Add theme support for wide alignment in functions.php: "
                        "add_theme_support('align-wide'); And add corresponding CSS "
                        "for .alignwide and .alignfull classes."
                    ),
                    viewport=context.viewport,
                ))

        return issues
