"""
Template Hierarchy Detection Rule (WP002).

Detects potential template hierarchy issues by analyzing WordPress body classes
and template indicators.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class TemplateHierarchyRule(BaseRule):
    """
    Detect template hierarchy configuration issues.

    WordPress uses body classes to indicate which template is being used.
    Missing or incorrect classes can indicate template hierarchy problems.
    """

    rule_id = "WP002"
    name = "Template Hierarchy Mismatch"
    category = IssueCategory.THEME
    default_severity = Severity.MEDIUM
    description = (
        "Analyzes WordPress body classes to detect potential template "
        "hierarchy issues and missing template coverage."
    )
    remediation_template = (
        "Review your theme's template files. Ensure you have appropriate "
        "templates for different content types: single.php, page.php, "
        "archive.php, category.php, etc. Use the Template Hierarchy "
        "documentation: https://developer.wordpress.org/themes/basics/template-hierarchy/"
    )
    tags = ["theme", "templates"]

    # Expected body classes for different page types
    TEMPLATE_CLASSES = {
        "home": ["home", "blog"],
        "single": ["single", "single-post", "postid-"],
        "page": ["page", "page-id-", "page-template"],
        "archive": ["archive", "category", "tag", "author", "date"],
        "search": ["search", "search-results"],
        "404": ["error404"],
    }

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for template hierarchy issues."""
        issues: list[Issue] = []

        # Get body classes and other template indicators
        template_info = await page.evaluate("""
            () => {
                const body = document.body;
                const html = document.documentElement;
                return {
                    bodyClasses: body.className.split(/\\s+/).filter(c => c),
                    bodyId: body.id,
                    htmlClasses: html.className.split(/\\s+/).filter(c => c),
                    hasWordPressClass: body.className.includes('wp-') || 
                                       body.className.includes('wordpress'),
                    hasThemeClass: body.className.includes('theme-'),
                    hasPageClass: body.className.includes('page-') ||
                                  body.className.includes('single-') ||
                                  body.className.includes('archive-'),
                    // Check for common WordPress page identifiers
                    isHome: body.classList.contains('home'),
                    isSingle: body.classList.contains('single'),
                    isPage: body.classList.contains('page'),
                    isArchive: body.classList.contains('archive'),
                    is404: body.classList.contains('error404'),
                    isSearch: body.classList.contains('search'),
                    // Additional indicators
                    hasSidebar: !!document.querySelector('.sidebar, #sidebar, aside.widget-area'),
                    hasComments: !!document.getElementById('comments'),
                };
            }
        """)

        body_classes = template_info.get("bodyClasses", [])

        # Check if body has any WordPress-specific classes
        if not body_classes:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "template_no_body_classes"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "The body element has no CSS classes. WordPress themes should "
                    "use body_class() to add template-specific classes."
                ),
                detection_method="Checked body element className attribute.",
                selector="body",
                severity=Severity.HIGH,
                remediation_hint=(
                    "Add <?php body_class(); ?> to your theme's body tag: "
                    "<body <?php body_class(); ?>>"
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))
            return issues

        # Check for WordPress body class patterns
        has_wp_classes = any(
            cls.startswith(('wp-', 'wordpress', 'post-', 'page-', 'single-',
                           'archive-', 'category-', 'tag-', 'home', 'blog'))
            for cls in body_classes
        )

        if not has_wp_classes:
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "template_missing_wp_classes"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Body classes do not follow WordPress conventions. "
                    f"Found classes: {', '.join(body_classes[:5])}..."
                ),
                detection_method=(
                    "Checked for WordPress standard body classes (home, single, "
                    "page, archive, post-*, page-*, etc.)."
                ),
                technical_details=f"All body classes: {', '.join(body_classes)}",
                selector="body",
                evidence=evidence,
                viewport=context.viewport,
            ))

        # Check for fallback template indicators (index.php being used)
        # This is harder to detect directly, but we can look for missing specific classes
        template_indicators = template_info
        is_generic_page = (
            not template_indicators.get("isHome") and
            not template_indicators.get("isSingle") and
            not template_indicators.get("isPage") and
            not template_indicators.get("isArchive") and
            not template_indicators.get("is404") and
            not template_indicators.get("isSearch")
        )

        if is_generic_page and template_indicators.get("hasPageClass"):
            # Has some page class but no standard template type
            evidence = await context.evidence_collector.collect_full_evidence(
                page, "template_unclear_type"
            )
            issues.append(self.create_issue(
                url=context.url,
                description=(
                    "Page template type is unclear. The page may be using a "
                    "fallback template (index.php) instead of a specific template."
                ),
                detection_method=(
                    "Checked for standard WordPress template type classes "
                    "(home, single, page, archive, 404, search)."
                ),
                severity=Severity.LOW,
                technical_details=f"Body classes found: {', '.join(body_classes)}",
                selector="body",
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues
