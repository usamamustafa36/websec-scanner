# WordPress QA Scanner

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

A production-grade WordPress UI/UX QA scanner with evidence capture, plugin-based rules, and CI-ready reporting.

## Features

- **13 WordPress-Specific Rules** - Theme hooks, Gutenberg, admin bar, plugins, accessibility, performance
- **Evidence Capture** - Screenshots, DOM snapshots, console logs, network data
- **Multiple Viewports** - Desktop and mobile testing
- **Plugin Architecture** - Extensible rule system with auto-discovery
- **CI Integration** - Exit codes, JSON schema, GitHub Actions ready
- **Professional Reports** - JSON, CSV, and HTML exports

## Installation

```bash
# Clone and install
cd wp-qa-scanner
pip install -e ".[dev]"

# Install Playwright browsers
playwright install chromium
```

## Quick Start

```bash
# Create configuration
cp sample_config.yaml my_config.yaml
# Edit my_config.yaml with your WordPress site URL

# Run scan
wp-qa-scanner scan --config my_config.yaml

# List available rules
wp-qa-scanner list-rules

# Debug a single rule
wp-qa-scanner run-rule --rule WP007 --url https://your-site.com
```

## CLI Commands

### `scan`
Run a full QA scan against WordPress site(s).

```bash
wp-qa-scanner scan --config config.yaml [OPTIONS]

Options:
  -o, --output PATH       Override output directory
  -f, --format [json|html|csv]  Output formats (multiple allowed)
  --headless/--no-headless      Browser mode
  -d, --debug             Enable debug logging
```

### `validate-config`
Validate a configuration file without running a scan.

```bash
wp-qa-scanner validate-config --config config.yaml
```

### `list-rules`
List all available QA rules.

```bash
wp-qa-scanner list-rules [OPTIONS]

Options:
  -c, --category TEXT     Filter by category
  -s, --severity [INFO|LOW|MEDIUM|HIGH|CRITICAL]  Minimum severity
```

### `run-rule`
Run a single rule for debugging.

```bash
wp-qa-scanner run-rule --rule WP001 --url https://example.com [OPTIONS]

Options:
  --headless/--no-headless  Browser mode
  --json                    Output raw JSON
```

## Configuration

See `sample_config.yaml` for full options. Key settings:

```yaml
target_url: "https://your-wordpress-site.com"
pages:
  - "/"
  - "/about/"
  - "/contact/"

check_mobile: true
headless: true

auth:
  enabled: false
  username: ""
  password: ""

rules:
  enabled: ["*"]
  disabled: []
  severity_threshold: "INFO"

output:
  directory: "./wp-qa-reports"
  formats: ["json", "html", "csv"]
```

### Environment Variables

Override config values with environment variables:

- `WP_QA_TARGET_URL` - Target URL
- `WP_QA_USERNAME` - WordPress username
- `WP_QA_PASSWORD` - WordPress password

## Available Rules

| ID | Name | Category | Severity |
|----|------|----------|----------|
| WP001 | Missing wp_head/wp_footer Hooks | Theme | CRITICAL |
| WP002 | Template Hierarchy Mismatch | Theme | MEDIUM |
| WP003 | Theme.json / Gutenberg Configuration | Theme | MEDIUM |
| WP004 | Admin Bar Layout Shift | UX | MEDIUM |
| WP005 | Plugin CSS/JS Conflicts | Plugin | MEDIUM |
| WP006 | Mobile Navigation Issues | UX | HIGH |
| WP007 | Horizontal Overflow Detection | UX | MEDIUM |
| WP008 | Missing Form Labels | Accessibility | HIGH |
| WP009 | Focus Trap in Modals | Accessibility | MEDIUM |
| WP010 | Color Contrast Failures | Accessibility | HIGH |
| WP011 | Render-Blocking Resources | Performance | MEDIUM |
| WP012 | Excessive DOM Size | Performance | MEDIUM |
| WP013 | Unused Fonts/Icons | Performance | LOW |

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success, no critical/high issues |
| 1 | Critical or high severity issues found |
| 2 | Configuration error |
| 3 | Runtime error |

## CI Integration

### GitHub Actions

```yaml
- name: Run WordPress QA Scan
  run: |
    pip install wp-qa-scanner
    playwright install chromium
    wp-qa-scanner scan --config config.yaml --format json
  continue-on-error: false
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src/

# Linting
ruff check src/
ruff format src/

# Pre-commit hooks
pre-commit install
pre-commit run --all-files
```

## Creating Custom Rules

```python
from wp_qa_scanner.rules.base import BaseRule, ScanContext
from wp_qa_scanner.models import IssueCategory, Severity, Issue

class MyCustomRule(BaseRule):
    rule_id = "CUSTOM001"
    name = "My Custom Rule"
    category = IssueCategory.THEME
    default_severity = Severity.MEDIUM
    description = "Checks for something custom"
    remediation_template = "Fix by doing X"

    async def check(self, page, context: ScanContext) -> list[Issue]:
        # Use page.evaluate() for DOM inspection
        result = await page.evaluate("() => document.title")
        
        if "bad" in result:
            return [self.create_issue(
                url=context.url,
                description="Found 'bad' in title",
                detection_method="Checked document.title",
            )]
        return []
```

Place custom rules in `wp_qa_scanner/rules/wordpress/` for auto-discovery.

## License

MIT License
