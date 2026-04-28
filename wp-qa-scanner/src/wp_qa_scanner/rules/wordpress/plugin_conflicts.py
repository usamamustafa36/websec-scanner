"""
Plugin CSS/JS Conflict Detection Rule (WP005).

Detects duplicate libraries, multiple versions, and potential plugin conflicts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class PluginConflictsRule(BaseRule):
    """
    Detect plugin CSS/JS conflicts.

    Checks for duplicate jQuery, multiple Font Awesome instances,
    conflicting library versions, and excessive script loading.
    """

    rule_id = "WP005"
    name = "Plugin CSS/JS Conflicts"
    category = IssueCategory.PLUGIN
    default_severity = Severity.MEDIUM
    description = (
        "Detects duplicate JavaScript libraries, multiple CSS framework "
        "instances, and potential plugin conflicts."
    )
    remediation_template = (
        "Dequeue duplicate scripts using wp_dequeue_script() in your theme or "
        "a conflict resolution plugin. Ensure plugins use wp_register_script() "
        "with proper dependencies. Consider using a plugin that manages script "
        "loading like Asset CleanUp or Perfmatters."
    )
    tags = ["plugin", "performance", "conflicts"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for plugin script/style conflicts."""
        issues: list[Issue] = []

        # Analyze all scripts and styles for conflicts
        conflict_check = await page.evaluate("""
            () => {
                const scripts = Array.from(document.querySelectorAll('script[src]'));
                const styles = Array.from(document.querySelectorAll('link[rel="stylesheet"]'));
                
                // Extract script sources
                const scriptSrcs = scripts.map(s => s.src.toLowerCase());
                const styleSrcs = styles.map(s => s.href.toLowerCase());
                
                // Check for jQuery instances
                const jqueryScripts = scriptSrcs.filter(src => 
                    src.includes('jquery') && 
                    (src.includes('.min.js') || src.includes('.js'))
                );
                
                // Check for jQuery versions
                const jqueryVersions = jqueryScripts.map(src => {
                    const match = src.match(/jquery[.-]?([\d.]+)?/);
                    return match ? match[1] || 'unknown' : 'unknown';
                });
                
                // Check for Font Awesome instances
                const fontAwesome = [...scriptSrcs, ...styleSrcs].filter(src =>
                    src.includes('font-awesome') || 
                    src.includes('fontawesome') ||
                    src.includes('fa-')
                );
                
                // Check for Bootstrap instances
                const bootstrap = [...scriptSrcs, ...styleSrcs].filter(src =>
                    src.includes('bootstrap')
                );
                
                // Check for multiple slider libraries
                const sliders = scriptSrcs.filter(src =>
                    src.includes('slick') ||
                    src.includes('swiper') ||
                    src.includes('owl') ||
                    src.includes('carousel') ||
                    src.includes('slider')
                );
                
                // Check for multiple lightbox libraries
                const lightboxes = scriptSrcs.filter(src =>
                    src.includes('lightbox') ||
                    src.includes('fancybox') ||
                    src.includes('magnific') ||
                    src.includes('photoswipe')
                );
                
                // Count total scripts and styles
                const totalScripts = scripts.length;
                const totalStyles = styles.length;
                
                // Check for React instances
                const react = scriptSrcs.filter(src =>
                    src.includes('react.') || src.includes('react-dom')
                );
                
                // Check for Vue instances
                const vue = scriptSrcs.filter(src => src.includes('vue'));
                
                return {
                    jqueryCount: jqueryScripts.length,
                    jqueryVersions: [...new Set(jqueryVersions)],
                    fontAwesomeCount: fontAwesome.length,
                    bootstrapCount: bootstrap.length,
                    sliderCount: sliders.length,
                    lightboxCount: lightboxes.length,
                    reactCount: react.length,
                    vueCount: vue.length,
                    totalScripts,
                    totalStyles,
                    jquerySrcs: jqueryScripts.slice(0, 5),
                    fontAwesomeSrcs: fontAwesome.slice(0, 3),
                };
            }
        """)

        # Check for duplicate jQuery
        jquery_count = conflict_check.get("jqueryCount", 0)
        if jquery_count > 1:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "duplicate_jquery"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Multiple jQuery instances detected ({jquery_count} found). "
                    "This causes conflicts and increased page weight."
                ),
                detection_method="Counted script tags with 'jquery' in the source URL.",
                technical_details=(
                    f"jQuery versions: {conflict_check.get('jqueryVersions', [])}\n"
                    f"Sources: {conflict_check.get('jquerySrcs', [])}"
                ),
                severity=Severity.HIGH,
                remediation_hint=(
                    "Use wp_deregister_script('jquery') followed by wp_enqueue_script() "
                    "to load a single jQuery version. Ensure all plugins use WordPress's "
                    "bundled jQuery as a dependency."
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for multiple Font Awesome instances
        fa_count = conflict_check.get("fontAwesomeCount", 0)
        if fa_count > 1:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Multiple Font Awesome instances detected ({fa_count} found). "
                    "This increases page weight and may cause icon conflicts."
                ),
                detection_method="Counted scripts/styles containing 'font-awesome' or 'fontawesome'.",
                technical_details=f"Sources: {conflict_check.get('fontAwesomeSrcs', [])}",
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Use a single Font Awesome instance. Use a plugin like 'Font Awesome' "
                    "official plugin or manually dequeue duplicate instances using "
                    "wp_dequeue_style() and wp_dequeue_script()."
                ),
                viewport=context.viewport,
            ))

        # Check for multiple slider libraries
        slider_count = conflict_check.get("sliderCount", 0)
        if slider_count > 2:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Multiple slider/carousel libraries detected ({slider_count} found). "
                    "Consider consolidating to a single library."
                ),
                detection_method="Counted scripts containing slider library names.",
                severity=Severity.LOW,
                viewport=context.viewport,
            ))

        # Check for excessive scripts
        total_scripts = conflict_check.get("totalScripts", 0)
        if total_scripts > 30:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "excessive_scripts"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Excessive number of scripts loaded ({total_scripts} scripts). "
                    "This significantly impacts page performance."
                ),
                detection_method="Counted all script elements with src attribute.",
                severity=Severity.HIGH if total_scripts > 50 else Severity.MEDIUM,
                remediation_hint=(
                    "Use a plugin like Asset CleanUp, Perfmatters, or WP Rocket to "
                    "selectively disable unused scripts per page. Consider combining "
                    "and minifying scripts."
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for excessive stylesheets
        total_styles = conflict_check.get("totalStyles", 0)
        if total_styles > 20:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Excessive number of stylesheets loaded ({total_styles} stylesheets). "
                    "This impacts render performance."
                ),
                detection_method="Counted all link[rel='stylesheet'] elements.",
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Combine and minify CSS files. Use critical CSS and defer non-critical "
                    "styles. Disable unused plugin styles with Asset CleanUp or similar."
                ),
                viewport=context.viewport,
            ))

        return issues
