"""
Missing Form Labels Rule (WP008).

Detects form inputs without proper accessible labels.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import IssueCategory, Severity
from wp_qa_scanner.rules.base import BaseRule, ScanContext, Issue


class FormLabelsRule(BaseRule):
    """
    Detect form inputs without proper labels.

    Checks for inputs missing associated <label> elements or aria-label/
    aria-labelledby attributes.
    """

    rule_id = "WP008"
    name = "Missing Form Labels"
    category = IssueCategory.ACCESSIBILITY
    default_severity = Severity.HIGH
    description = (
        "Checks form inputs for proper accessible labels using <label>, "
        "aria-label, or aria-labelledby."
    )
    remediation_template = (
        "Add proper labels to all form inputs. Use <label for='input-id'>Label</label> "
        "or add aria-label='Description' to the input. For WordPress forms, ensure "
        "Contact Form 7, Gravity Forms, or WPForms generate proper labels."
    )
    tags = ["accessibility", "forms", "wcag"]

    async def check(self, page: "Page", context: ScanContext) -> list[Issue]:
        """Check for missing form labels."""
        issues: list[Issue] = []

        # Find all form inputs and check for labels
        form_check = await page.evaluate("""
            () => {
                // Get all labelable inputs
                const inputs = document.querySelectorAll(
                    'input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]):not([type="image"]), ' +
                    'select, textarea'
                );
                
                const unlabeled = [];
                const total = inputs.length;
                
                for (const input of inputs) {
                    const id = input.id;
                    const name = input.name;
                    const type = input.type || input.tagName.toLowerCase();
                    
                    // Check for various label methods
                    const hasLabel = (() => {
                        // 1. Associated label via for attribute
                        if (id) {
                            const label = document.querySelector(`label[for="${id}"]`);
                            if (label && label.textContent.trim()) return true;
                        }
                        
                        // 2. Wrapping label
                        const parent = input.closest('label');
                        if (parent && parent.textContent.trim()) return true;
                        
                        // 3. aria-label
                        if (input.getAttribute('aria-label')) return true;
                        
                        // 4. aria-labelledby
                        const labelledBy = input.getAttribute('aria-labelledby');
                        if (labelledBy) {
                            const labelEl = document.getElementById(labelledBy);
                            if (labelEl && labelEl.textContent.trim()) return true;
                        }
                        
                        // 5. title attribute (minimal fallback)
                        if (input.getAttribute('title')) return true;
                        
                        // 6. placeholder is NOT an accessible label but note it
                        
                        return false;
                    })();
                    
                    if (!hasLabel) {
                        unlabeled.push({
                            tag: input.tagName.toLowerCase(),
                            type,
                            id: id || null,
                            name: name || null,
                            placeholder: input.placeholder || null,
                            selector: id ? `#${id}` : 
                                     (name ? `[name="${name}"]` : 
                                     `${input.tagName.toLowerCase()}[type="${type}"]`),
                        });
                    }
                }
                
                return {
                    total,
                    unlabeledCount: unlabeled.length,
                    unlabeled: unlabeled.slice(0, 10),
                };
            }
        """)

        unlabeled_count = form_check.get("unlabeledCount", 0)
        total_inputs = form_check.get("total", 0)

        if unlabeled_count > 0:
            unlabeled = form_check.get("unlabeled", [])

            # Create detailed description
            examples = ", ".join([
                f"{el['type']}{'#'+el['id'] if el['id'] else ''}"
                for el in unlabeled[:3]
            ])

            evidence = await context.evidence_collector.collect_full_evidence(
                page, "missing_labels"
            )

            severity = Severity.HIGH
            if unlabeled_count == total_inputs:
                severity = Severity.CRITICAL  # No inputs have labels

            issues.append(self.create_issue(
                url=context.url,
                description=(
                    f"{unlabeled_count} of {total_inputs} form inputs are missing accessible labels. "
                    f"Examples: {examples}"
                ),
                detection_method=(
                    "Checked each input for: associated label[for], wrapping label, "
                    "aria-label, aria-labelledby, or title attribute."
                ),
                technical_details=(
                    "Unlabeled inputs:\n" +
                    "\n".join([
                        f"- {el['type']}: {el.get('selector', 'unknown')}"
                        f"{' (has placeholder: ' + el['placeholder'] + ')' if el.get('placeholder') else ''}"
                        for el in unlabeled[:5]
                    ])
                ),
                severity=severity,
                remediation_hint=(
                    "Add labels to form inputs. For each input:\n"
                    "1. Add an id attribute if missing\n"
                    "2. Add <label for='input-id'>Label Text</label>\n"
                    "Or use aria-label='Description' on the input.\n"
                    "Note: placeholder is NOT a valid label replacement."
                ),
                evidence=evidence,
                viewport=context.viewport,
            ))

        return issues
