"""
Render-Blocking Resources Detection Rule (WP011).

Detects render-blocking CSS and JavaScript in the head.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class RenderBlockingRule(BaseRule):
    """
    Detect render-blocking resources.

    Checks for scripts and stylesheets in <head> that block rendering
    without async/defer attributes.
    """

    rule_id = "WP011"
    name = "Render-Blocking Resources"
    category = IssueCategory.PERFORMANCE
    default_severity = Severity.MEDIUM
    description = (
        "Detects CSS and JavaScript files in the <head> that block page "
        "rendering without async or defer attributes."
    )
    remediation_template = (
        "Optimize render-blocking resources:\n"
        "1. Add 'defer' to non-critical scripts\n"
        "2. Inline critical CSS and defer non-critical stylesheets\n"
        "3. Use WordPress plugins like Autoptimize or WP Rocket\n"
        "4. Preload critical resources with <link rel='preload'>"
    )
    tags = ["performance", "speed", "rendering"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for render-blocking resources."""
        issues: list[Issue] = []

        # Analyze head resources
        resource_check = await page.evaluate("""
            () => {
                const head = document.head;
                
                // Check scripts in head
                const scripts = head.querySelectorAll('script[src]');
                const blockingScripts = [];
                const deferredScripts = [];
                
                for (const script of scripts) {
                    const src = script.src;
                    const hasAsync = script.hasAttribute('async');
                    const hasDefer = script.hasAttribute('defer');
                    const hasModule = script.type === 'module';
                    
                    if (!hasAsync && !hasDefer && !hasModule) {
                        blockingScripts.push({
                            src: src.split('/').pop().slice(0, 50),
                            fullSrc: src,
                            isWPCore: src.includes('wp-includes') || src.includes('wp-content'),
                        });
                    } else {
                        deferredScripts.push(src.split('/').pop());
                    }
                }
                
                // Check stylesheets in head
                const styles = head.querySelectorAll('link[rel="stylesheet"]');
                const allStyles = [];
                
                for (const style of styles) {
                    const href = style.href;
                    const media = style.media || 'all';
                    const hasPreload = style.getAttribute('rel') === 'preload';
                    
                    allStyles.push({
                        href: href.split('/').pop().slice(0, 50),
                        fullHref: href,
                        media,
                        isBlocking: media === 'all' || media === 'screen',
                        isWPCore: href.includes('wp-includes') || href.includes('wp-content'),
                    });
                }
                
                const blockingStyles = allStyles.filter(s => s.isBlocking);
                
                // Check for preload hints
                const preloads = head.querySelectorAll('link[rel="preload"]');
                const preloadCount = preloads.length;
                
                return {
                    blockingScriptCount: blockingScripts.length,
                    blockingScripts: blockingScripts.slice(0, 10),
                    deferredScriptCount: deferredScripts.length,
                    blockingStyleCount: blockingStyles.length,
                    blockingStyles: blockingStyles.slice(0, 10),
                    totalStyleCount: allStyles.length,
                    preloadCount,
                };
            }
        """)

        blocking_scripts = resource_check.get("blockingScriptCount", 0)
        blocking_styles = resource_check.get("blockingStyleCount", 0)

        # Check for excessive blocking scripts
        if blocking_scripts > 3:
            scripts = resource_check.get("blockingScripts", [])
            example_scripts = ", ".join([s["src"] for s in scripts[:3]])

            evidence = await context.evidence_collector.collect_full_evidence(
                page, "render_blocking_scripts"
            )

            severity = Severity.HIGH if blocking_scripts > 5 else Severity.MEDIUM

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"{blocking_scripts} render-blocking scripts found in <head>. "
                    f"Examples: {example_scripts}"
                ),
                detection_method=(
                    "Counted script[src] elements in <head> without async, defer, "
                    "or type='module' attributes."
                ),
                technical_details=(
                    "Blocking scripts:\n" +
                    "\n".join([f"- {s['src']}" for s in scripts[:5]])
                ),
                severity=severity,
                remediation_hint=(
                    "Add 'defer' attribute to scripts that can be deferred:\n"
                    "wp_script_add_data('handle', 'strategy', 'defer');\n\n"
                    "Or use filter:\n"
                    "add_filter('script_loader_tag', function($tag, $handle) {\n"
                    "    return str_replace(' src=', ' defer src=', $tag);\n"
                    "}, 10, 2);"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for excessive stylesheets
        if blocking_styles > 5:
            styles = resource_check.get("blockingStyles", [])
            example_styles = ", ".join([s["href"] for s in styles[:3]])

            severity = Severity.HIGH if blocking_styles > 10 else Severity.MEDIUM

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"{blocking_styles} render-blocking stylesheets found. "
                    f"Examples: {example_styles}"
                ),
                detection_method=(
                    "Counted link[rel='stylesheet'] elements with media='all' or 'screen'."
                ),
                severity=severity,
                remediation_hint=(
                    "Reduce render-blocking CSS:\n"
                    "1. Inline critical CSS for above-the-fold content\n"
                    "2. Load non-critical CSS with media='print' and onload switch\n"
                    "3. Use a plugin like Critical CSS or WP Rocket\n"
                    "4. Combine CSS files to reduce requests"
                ),
                viewport=context.viewport,
            ))

        # Check for missing preloads on heavy resources
        if resource_check.get("preloadCount", 0) == 0 and (blocking_scripts > 0 or blocking_styles > 3):
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "No resource preload hints found. Consider preloading critical "
                    "fonts, styles, or scripts."
                ),
                detection_method="Checked for <link rel='preload'> elements in <head>.",
                severity=Severity.LOW,
                remediation_hint=(
                    "Add preload hints for critical resources:\n"
                    "<link rel='preload' href='critical.css' as='style'>\n"
                    "<link rel='preload' href='font.woff2' as='font' crossorigin>\n\n"
                    "In WordPress:\n"
                    "wp_enqueue_style('critical', $url, [], null, 'media=\"preload\" as=\"style\"');"
                ),
                viewport=context.viewport,
            ))

        return issues
