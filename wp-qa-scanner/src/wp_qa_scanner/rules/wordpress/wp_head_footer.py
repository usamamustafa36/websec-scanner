"""
WordPress Head/Footer Hook Detection Rule (WP001).

Detects missing wp_head() and wp_footer() theme hooks which are essential
for WordPress core, plugins, and themes to function correctly.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class WPHeadFooterRule(BaseRule):
    """
    Detect missing wp_head and wp_footer theme hooks.

    WordPress themes must call wp_head() in the <head> and wp_footer()
    before </body>. Missing these breaks plugin functionality, admin bar,
    and core features.
    """

    rule_id = "WP001"
    name = "Missing wp_head/wp_footer Hooks"
    category = IssueCategory.THEME
    default_severity = Severity.CRITICAL
    description = (
        "Checks for proper wp_head() and wp_footer() hook implementation "
        "by detecting WordPress-injected scripts and styles."
    )
    remediation_template = (
        "Ensure your theme's header.php contains <?php wp_head(); ?> "
        "before </head> and footer.php contains <?php wp_footer(); ?> "
        "before </body>. These hooks are required for WordPress core, "
        "plugins, and the admin bar to function."
    )
    tags = ["theme", "hooks", "critical"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for wp_head and wp_footer markers."""
        issues: list[Issue] = []

        # Check for wp_head indicators
        wp_head_check = await page.evaluate("""
            () => {
                const indicators = {
                    hasWPEmoji: !!document.querySelector('script[src*="wp-emoji"]'),
                    hasWPIncludesScripts: !!document.querySelector('script[src*="wp-includes"]'),
                    hasWPContentStyles: !!document.querySelector('link[href*="wp-content"]'),
                    hasWPBlock: !!document.querySelector('style#global-styles-inline-css'),
                    hasWPJsonScript: !!document.querySelector('script[type="application/ld+json"]'),
                    hasMetaGenerator: !!document.querySelector('meta[name="generator"][content*="WordPress"]'),
                    headScriptCount: document.querySelectorAll('head script[src*="wp-"]').length,
                    headStyleCount: document.querySelectorAll('head link[href*="wp-"]').length,
                };
                indicators.hasAnyWPHead = (
                    indicators.hasWPEmoji ||
                    indicators.hasWPIncludesScripts ||
                    indicators.hasWPContentStyles ||
                    indicators.hasWPBlock ||
                    indicators.hasMetaGenerator ||
                    indicators.headScriptCount > 0 ||
                    indicators.headStyleCount > 0
                );
                return indicators;
            }
        """)

        if not wp_head_check.get("hasAnyWPHead"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "wp_head_missing"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "wp_head() hook appears to be missing. No WordPress core scripts, "
                    "styles, or meta tags were detected in the <head> section."
                ),
                detection_method=(
                    "Checked for wp-includes scripts, wp-content styles, WordPress "
                    "generator meta tag, and block editor global styles in <head>."
                ),
                technical_details=(
                    f"Detection results: WP Emoji: {wp_head_check.get('hasWPEmoji')}, "
                    f"WP Scripts: {wp_head_check.get('headScriptCount')}, "
                    f"WP Styles: {wp_head_check.get('headStyleCount')}"
                ),
                selector="head",
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for wp_footer indicators
        wp_footer_check = await page.evaluate("""
            () => {
                const body = document.body;
                const indicators = {
                    hasWPEmbedScript: !!document.querySelector('script[src*="wp-embed.min.js"]'),
                    hasWPIncludesFooter: Array.from(document.querySelectorAll('body > script[src*="wp-includes"]')).length,
                    hasJQuery: !!document.querySelector('script[src*="jquery"]'),
                    hasWPAdminBar: !!document.getElementById('wpadminbar'),
                    hasFooterScripts: document.querySelectorAll('body > script[src*="wp-"]').length,
                    // Check for scripts after main content (near end of body)
                    lastScripts: Array.from(document.querySelectorAll('body > script')).slice(-5).some(
                        s => s.src && (s.src.includes('wp-') || s.src.includes('jquery'))
                    ),
                };
                indicators.hasAnyWPFooter = (
                    indicators.hasWPEmbedScript ||
                    indicators.hasWPIncludesFooter > 0 ||
                    indicators.hasFooterScripts > 0 ||
                    indicators.lastScripts
                );
                return indicators;
            }
        """)

        if not wp_footer_check.get("hasAnyWPFooter"):
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "wp_footer_missing"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "wp_footer() hook appears to be missing. No WordPress footer "
                    "scripts were detected before </body>."
                ),
                detection_method=(
                    "Checked for wp-embed.min.js, jQuery, wp-includes scripts, "
                    "and admin bar in the body footer area."
                ),
                technical_details=(
                    f"Detection results: WP Embed: {wp_footer_check.get('hasWPEmbedScript')}, "
                    f"Footer Scripts: {wp_footer_check.get('hasFooterScripts')}, "
                    f"Admin Bar: {wp_footer_check.get('hasWPAdminBar')}"
                ),
                selector="body",
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues
