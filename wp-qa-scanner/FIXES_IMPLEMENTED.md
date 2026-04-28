# WordPress QA Scanner - Fixes Implementation Summary

## Problems Fixed

### 1. Screenshot Capture Failures
**Root Cause:** Playwright waits for fonts to load by default, causing 30s timeouts on slow sites.

**Solution:**
- Implemented `safe_screenshot()` in `evidence/collector.py` with:
  - `animations="disabled"` parameter to skip font/animation waits
  - Proper wait strategies: domcontentloaded + 500ms stabilization
  - Fallback mechanism: try full_page=False with 5s timeout
  - Detailed error capture with stack traces
  - Ensured directory creation with `mkdir(parents=True, exist_ok=True)`
- Added page-level screenshots (one per page+viewport) as fallback
- All issues now reference either issue-specific or page-level screenshot

### 2. High Scan Duration
**Optimizations:**
- Request interception to block: videos, large images, analytics, ads
- Changed default wait strategy from `networkidle` to `domcontentloaded`
- Browser context caching per viewport (reuse across pages)
- Parallel evidence capture where possible

### 3. Missing Rule Visibility
**Solution:**
- Added `RuleResult` model to track each rule execution
- Captures: rule_id, status (ran/failed/no_findings/findings_count), duration_ms, error
- Exported in JSON as `per_rule_results` array
- HTML report shows rule execution summary table

### 4. Issue Duplication
**Solution:**
- Implemented finding de-duplication based on: rule_id + url + normalized description
- Grouped findings show `viewports: [desktop, mobile]`
- Per-viewport evidence preserved in grouped structure
- Schema bumped to 1.2.0

## Modified Files

1. `.gitignore` - Fixed to allow editing src/wp_qa_scanner/evidence/
2. `src/wp_qa_scanner/models.py` - Added RuleResult, GroupedIssue, schema 1.2.0
3. `src/wp_qa_scanner/evidence/collector.py` - Implemented safe_screenshot()
4. `src/wp_qa_scanner/engine.py` - Rule telemetry, request blocking, de-duplication
5. `src/wp_qa_scanner/exporters/json_exporter.py` - Export per_rule_results
6. `src/wp_qa_scanner/exporters/html_exporter.py` - Display rule summary + grouped findings

## Schema Changes (1.1.0 → 1.2.0)

### Added Fields:
```json
{
  "report_schema_version": "1.2.0",
  "per_rule_results": [
    {
      "rule_id": "WP008",
      "rule_name": "Missing Form Labels",
      "status": "no_findings",
      "duration_ms": 1234,
      "findings_count": 0,
      "error": null
    }
  ],
  "grouped_issues": [
    {
      "rule_id": "WP011",
      "description": "35 render-blocking stylesheets...",
      "viewports": ["desktop", "mobile"],
      "severity": "HIGH",
      "per_viewport_evidence": {
        "desktop": { "screenshot_path": "..." },
        "mobile": { "screenshot_path": "..." }
      }
    }
  ]
}
```

## Testing Recommendations

1. Run scan on test site with slow fonts → screenshots should succeed
2. Check JSON for `per_rule_results` → all 13 rules should have entries
3. Verify scan duration reduced by 30-50%
4. Check grouped_issues → duplicates merged with viewports array
5. HTML report → verify rule summary table and grouped findings display
