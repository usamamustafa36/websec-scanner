"""
CLI for WordPress QA Scanner.

Provides commands for scanning, configuration validation, and rule management.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from wp_qa_scanner import __version__
from wp_qa_scanner.config import ScanConfig, ScanConfigLoader
from wp_qa_scanner.engine import Scanner, run_single_rule
from wp_qa_scanner.exporters import JSONExporter, CSVExporter, HTMLExporter
from wp_qa_scanner.rules.registry import get_registry


console = Console()

# Exit codes
EXIT_SUCCESS = 0
EXIT_ISSUES_FOUND = 1
EXIT_CONFIG_ERROR = 2
EXIT_RUNTIME_ERROR = 3


@click.group()
@click.version_option(version=__version__, prog_name="wp-qa-scanner")
def main():
    """
    WordPress UI/UX QA Scanner.

    A production-grade scanner for WordPress websites that detects
    automatable UI/UX issues with evidence capture.
    """
    pass


@main.command()
@click.option(
    "--config", "-c",
    required=True,
    type=click.Path(exists=True),
    help="Path to YAML/JSON configuration file",
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    help="Override output directory from config",
)
@click.option(
    "--format", "-f",
    multiple=True,
    type=click.Choice(["json", "html", "csv"]),
    help="Output formats (default: from config)",
)
@click.option(
    "--headless/--no-headless",
    default=None,
    help="Run browser in headless mode",
)
@click.option(
    "--debug", "-d",
    is_flag=True,
    help="Enable debug logging",
)
def scan(config: str, output: str | None, format: tuple, headless: bool | None, debug: bool):
    """
    Run a full QA scan against WordPress site(s).

    Example:
        wp-qa-scanner scan --config config.yaml
    """
    try:
        # Load configuration
        scan_config = ScanConfigLoader.load(config)

        # Apply overrides
        if output:
            scan_config.output.directory = Path(output)
        if format:
            scan_config.output.formats = list(format)
        if headless is not None:
            scan_config.headless = headless
        if debug:
            scan_config.debug = True

        console.print(f"\n[bold blue]WordPress QA Scanner v{__version__}[/bold blue]\n")
        console.print(f"Target: [cyan]{scan_config.target_url}[/cyan]")
        console.print(f"Pages: {len(scan_config.pages)}")
        console.print(f"Headless: {scan_config.headless}")
        console.print()

        # Run scan
        scanner = Scanner(scan_config)
        result = asyncio.run(scanner.run())

        # Export results
        output_dir = scan_config.output.directory
        exported_files = []

        if "json" in scan_config.output.formats:
            json_path = JSONExporter(output_dir).export(result)
            exported_files.append(("JSON", json_path))

        if "csv" in scan_config.output.formats:
            csv_path = CSVExporter(output_dir).export(result)
            exported_files.append(("CSV", csv_path))

        if "html" in scan_config.output.formats:
            html_path = HTMLExporter(output_dir).export(result)
            exported_files.append(("HTML", html_path))

        # Print summary
        console.print("\n[bold]Scan Complete[/bold]\n")

        # Summary table
        table = Table(title="Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="white")

        table.add_row("Run ID", result.run_id)
        table.add_row("Duration", f"{result.duration_ms / 1000:.2f}s")
        table.add_row("Pages Scanned", str(result.summary.pages_scanned))
        table.add_row("Total Issues", str(result.summary.total_issues))
        table.add_row("Critical", str(result.summary.by_severity.get("CRITICAL", 0)))
        table.add_row("High", str(result.summary.by_severity.get("HIGH", 0)))
        table.add_row("Medium", str(result.summary.by_severity.get("MEDIUM", 0)))
        table.add_row("Low", str(result.summary.by_severity.get("LOW", 0)))

        console.print(table)

        # Print exported files
        console.print("\n[bold]Reports Generated:[/bold]")
        for format_type, filepath in exported_files:
            console.print(f"  {format_type}: [green]{filepath}[/green]")

        # Exit code based on issues
        if result.summary.by_severity.get("CRITICAL", 0) > 0:
            sys.exit(EXIT_ISSUES_FOUND)
        if result.summary.by_severity.get("HIGH", 0) > 0:
            sys.exit(EXIT_ISSUES_FOUND)

        sys.exit(EXIT_SUCCESS)

    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(EXIT_CONFIG_ERROR)
    except ValueError as e:
        console.print(f"[red]Configuration Error:[/red] {e}")
        sys.exit(EXIT_CONFIG_ERROR)
    except Exception as e:
        console.print(f"[red]Runtime Error:[/red] {e}")
        if debug:
            console.print_exception()
        sys.exit(EXIT_RUNTIME_ERROR)


@main.command("validate-config")
@click.option(
    "--config", "-c",
    required=True,
    type=click.Path(exists=True),
    help="Path to configuration file to validate",
)
def validate_config(config: str):
    """
    Validate a configuration file.

    Example:
        wp-qa-scanner validate-config --config config.yaml
    """
    is_valid, errors = ScanConfigLoader.validate_file(config)

    if is_valid:
        console.print(f"[green]✓[/green] Configuration is valid: {config}")
        sys.exit(EXIT_SUCCESS)
    else:
        console.print(f"[red]✗[/red] Configuration is invalid: {config}\n")
        for error in errors:
            console.print(f"  [red]•[/red] {error}")
        sys.exit(EXIT_CONFIG_ERROR)


@main.command("list-rules")
@click.option(
    "--category", "-c",
    type=str,
    help="Filter by category",
)
@click.option(
    "--severity", "-s",
    type=click.Choice(["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]),
    help="Filter by minimum severity",
)
def list_rules(category: str | None, severity: str | None):
    """
    List all available QA rules.

    Example:
        wp-qa-scanner list-rules
        wp-qa-scanner list-rules --category Accessibility
    """
    registry = get_registry()

    # Ensure rules are discovered
    if registry.count() == 0:
        console.print("[yellow]No rules found. Installing rule package...[/yellow]")
        registry.discover()

    rules = registry.list_all()

    # Filter by category
    if category:
        rules = [r for r in rules if category.lower() in r.category.value.lower()]

    # Filter by severity
    if severity:
        from wp_qa_scanner.models import Severity
        min_sev = Severity[severity]
        rules = [r for r in rules if r.default_severity >= min_sev]

    if not rules:
        console.print("[yellow]No rules match the filters.[/yellow]")
        sys.exit(EXIT_SUCCESS)

    # Create table
    table = Table(title=f"WordPress QA Rules ({len(rules)} total)")
    table.add_column("ID", style="cyan", width=8)
    table.add_column("Name", style="white", width=30)
    table.add_column("Category", style="blue", width=15)
    table.add_column("Severity", style="yellow", width=10)
    table.add_column("Description", style="dim", width=40)

    for rule in sorted(rules, key=lambda r: r.rule_id):
        table.add_row(
            rule.rule_id,
            rule.name,
            rule.category.value,
            rule.default_severity.value,
            rule.description[:40] + "..." if len(rule.description) > 40 else rule.description,
        )

    console.print(table)
    sys.exit(EXIT_SUCCESS)


@main.command("run-rule")
@click.option(
    "--rule", "-r",
    required=True,
    help="Rule ID to execute (e.g., WP001)",
)
@click.option(
    "--url", "-u",
    required=True,
    help="Target URL to scan",
)
@click.option(
    "--headless/--no-headless",
    default=True,
    help="Run browser in headless mode",
)
@click.option(
    "--json", "output_json",
    is_flag=True,
    help="Output raw JSON",
)
def run_rule(rule: str, url: str, headless: bool, output_json: bool):
    """
    Run a single rule for debugging.

    Example:
        wp-qa-scanner run-rule --rule WP001 --url https://example.com
    """
    try:
        console.print(f"\n[bold]Running rule {rule} against {url}[/bold]\n")

        issues = asyncio.run(run_single_rule(
            rule_id=rule,
            url=url,
            headless=headless,
        ))

        if output_json:
            import json
            print(json.dumps([i.to_dict() for i in issues], indent=2, default=str))
            sys.exit(EXIT_SUCCESS if not issues else EXIT_ISSUES_FOUND)

        if not issues:
            console.print(f"[green]✓[/green] No issues found for rule {rule}")
            sys.exit(EXIT_SUCCESS)

        # Display issues
        console.print(f"[yellow]Found {len(issues)} issue(s):[/yellow]\n")

        for issue in issues:
            console.print(f"[bold]{issue.severity.value}[/bold] - {issue.description}")
            if issue.affected_selector:
                console.print(f"  Selector: [cyan]{issue.affected_selector}[/cyan]")
            console.print(f"  Remediation: {issue.remediation_hint[:100]}...")
            console.print()

        sys.exit(EXIT_ISSUES_FOUND)

    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(EXIT_CONFIG_ERROR)
    except Exception as e:
        console.print(f"[red]Runtime Error:[/red] {e}")
        console.print_exception()
        sys.exit(EXIT_RUNTIME_ERROR)


if __name__ == "__main__":
    main()
