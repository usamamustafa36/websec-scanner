"""
Unused Fonts Detection Rule (WP013).

Detects potentially unused web fonts (best-effort heuristic).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class UnusedFontsRule(BaseRule):
    """
    Detect potentially unused web fonts.

    Analyzes loaded fonts vs fonts actually used in visible content.
    This is a best-effort heuristic check.
    """

    rule_id = "WP013"
    name = "Unused Fonts/Icons"
    category = IssueCategory.PERFORMANCE
    default_severity = Severity.LOW
    description = (
        "Detects web fonts and icon libraries that may be loaded but "
        "not actively used on the page (best-effort heuristic)."
    )
    remediation_template = (
        "Review loaded fonts and icon libraries:\n"
        "1. Use font-display: swap to improve perceived performance\n"
        "2. Subset fonts to include only needed characters\n"
        "3. Self-host fonts instead of using Google Fonts\n"
        "4. Remove unused font weights/styles\n"
        "5. Use system fonts for body text where appropriate"
    )
    tags = ["performance", "fonts", "icons"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for unused fonts."""
        issues: list[Issue] = []

        # Analyze fonts
        font_check = await page.evaluate("""
            () => {
                // Get loaded font resources
                const fontLinks = document.querySelectorAll(
                    'link[href*="fonts.googleapis.com"], ' +
                    'link[href*="fonts.gstatic.com"], ' +
                    'link[href*=".woff"], ' +
                    'link[href*=".woff2"], ' +
                    'link[rel="preload"][as="font"]'
                );
                
                const fontStyles = document.querySelectorAll('style');
                let fontFaceCount = 0;
                fontStyles.forEach(style => {
                    const matches = style.textContent.match(/@font-face/g);
                    if (matches) fontFaceCount += matches.length;
                });
                
                // Get used font families from visible elements
                const usedFonts = new Set();
                const visibleElements = document.querySelectorAll('body *');
                
                for (const el of visibleElements) {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    
                    const style = getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') continue;
                    
                    const fontFamily = style.fontFamily;
                    // Extract font names
                    const fonts = fontFamily.split(',').map(f => 
                        f.trim().replace(/["']/g, '').toLowerCase()
                    );
                    fonts.forEach(f => usedFonts.add(f));
                }
                
                // Check for Google Fonts
                const googleFontsLinks = Array.from(fontLinks).filter(
                    l => l.href.includes('fonts.googleapis.com')
                );
                
                const loadedGoogleFonts = [];
                googleFontsLinks.forEach(link => {
                    const match = link.href.match(/family=([^&]+)/);
                    if (match) {
                        const families = match[1].split('|');
                        families.forEach(f => {
                            const name = f.split(':')[0].replace(/\+/g, ' ');
                            loadedGoogleFonts.push(name);
                        });
                    }
                });
                
                // Check for icon fonts
                const iconFonts = {
                    fontAwesome: !!document.querySelector(
                        'link[href*="font-awesome"], link[href*="fontawesome"], ' +
                        '.fa, .fas, .far, .fab, .fal, .fad'
                    ),
                    materialIcons: !!document.querySelector(
                        'link[href*="material-icons"], .material-icons'
                    ),
                    dashicons: !!document.querySelector(
                        'link[href*="dashicons"], .dashicons'
                    ),
                    genericons: !!document.querySelector(
                        'link[href*="genericons"]'
                    ),
                };
                
                // Check if icon fonts are actually used
                const faIconsUsed = document.querySelectorAll('.fa, .fas, .far, .fab, .fal, .fad, [class*="fa-"]').length;
                const materialIconsUsed = document.querySelectorAll('.material-icons, .material-icons-outlined').length;
                const dashiconsUsed = document.querySelectorAll('.dashicons').length;
                
                // Check for font-display property
                let hasFontDisplaySwap = false;
                fontStyles.forEach(style => {
                    if (style.textContent.includes('font-display')) {
                        hasFontDisplaySwap = true;
                    }
                });
                
                return {
                    fontLinksCount: fontLinks.length,
                    fontFaceCount,
                    usedFontCount: usedFonts.size,
                    usedFonts: Array.from(usedFonts).slice(0, 20),
                    loadedGoogleFonts,
                    iconFonts,
                    iconUsage: {
                        fontAwesome: faIconsUsed,
                        materialIcons: materialIconsUsed,
                        dashicons: dashiconsUsed,
                    },
                    hasFontDisplaySwap,
                };
            }
        """)

        # Check for excessive font loading
        font_links = font_check.get("fontLinksCount", 0)
        font_faces = font_check.get("fontFaceCount", 0)
        loaded_google = font_check.get("loadedGoogleFonts", [])

        if len(loaded_google) > 3:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "excessive_fonts"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"Multiple Google Font families loaded ({len(loaded_google)}). "
                    f"Fonts: {', '.join(loaded_google[:5])}"
                ),
                detection_method="Counted font families in Google Fonts API URLs.",
                severity=Severity.MEDIUM,
                remediation_hint=(
                    "Reduce Google Fonts usage:\n"
                    "1. Limit to 2-3 font families maximum\n"
                    "2. Only load needed font weights (e.g., 400, 700)\n"
                    "3. Consider self-hosting with optimized subsets\n"
                    "4. Use font-display: swap for better performance"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for unused icon fonts
        icon_fonts = font_check.get("iconFonts", {})
        icon_usage = font_check.get("iconUsage", {})

        if icon_fonts.get("fontAwesome") and icon_usage.get("fontAwesome", 0) == 0:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Font Awesome is loaded but no icons appear to be used on this page."
                ),
                detection_method=(
                    "Detected Font Awesome CSS but no elements with fa-* classes."
                ),
                severity=Severity.LOW,
                remediation_hint=(
                    "If Font Awesome is not needed on this page:\n"
                    "1. Use wp_dequeue_style() to remove it conditionally\n"
                    "2. Use Asset CleanUp to disable per-page\n"
                    "3. Consider using inline SVGs instead of icon fonts"
                ),
                viewport=context.viewport,
            ))

        if icon_fonts.get("dashicons") and icon_usage.get("dashicons", 0) == 0:
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "WordPress Dashicons loaded on frontend but not used."
                ),
                detection_method="Detected dashicons CSS but no .dashicons elements.",
                severity=Severity.LOW,
                remediation_hint=(
                    "Dashicons are typically only needed in wp-admin. "
                    "Dequeue on frontend:\n"
                    "wp_dequeue_style('dashicons');"
                ),
                viewport=context.viewport,
            ))

        # Check for missing font-display
        if (font_links > 0 or font_faces > 0) and not font_check.get("hasFontDisplaySwap"):
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Web fonts may not have font-display:swap set, causing "
                    "invisible text during font load (FOIT)."
                ),
                detection_method="Checked @font-face rules for font-display property.",
                severity=Severity.LOW,
                remediation_hint=(
                    "Add font-display: swap to @font-face rules:\n"
                    "@font-face {\n"
                    "  font-family: 'MyFont';\n"
                    "  font-display: swap;\n"
                    "  src: url(...);\n"
                    "}\n\n"
                    "For Google Fonts, add &display=swap to the URL."
                ),
                viewport=context.viewport,
            ))

        return issues
