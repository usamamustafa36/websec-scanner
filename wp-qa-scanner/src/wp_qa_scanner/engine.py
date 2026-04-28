"""
Core scanner engine for WordPress QA Scanner.

Orchestrates page scanning, rule execution, and evidence collection.
Evidence-first approach: captures evidence for every issue.
"""

from __future__ import annotations

import hashlib
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from wp_qa_scanner.config import ScanConfig
from wp_qa_scanner.evidence.collector import EvidenceCollector
from wp_qa_scanner.logging import ScannerLogger
from wp_qa_scanner.models import (
    Evidence,
    Issue,
    PageEvidence,
    PageResult,
    ScanResult,
    Severity,
)
from wp_qa_scanner.rules.base import BaseRule, ScanContext
from wp_qa_scanner.rules.registry import RuleRegistry, get_registry


class Scanner:
    """
    Core WordPress QA Scanner engine.

    Orchestrates browser automation, rule execution, and result collection.
    Implements evidence-first approach: every issue gets a screenshot.
    """

    def __init__(
        self,
        config: ScanConfig,
        registry: RuleRegistry | None = None,
        logger: ScannerLogger | None = None,
    ):
        """
        Initialize the scanner.

        Args:
            config: Validated scan configuration
            registry: Rule registry (uses global if not provided)
            logger: Logger instance (creates one if not provided)
        """
        self.config = config
        self.registry = registry or get_registry()
        self.result: ScanResult | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

        # Create result with run ID
        self.result = ScanResult(
            target_url=str(config.target_url),
            config_hash=self._hash_config(),
        )

        self.logger = logger or ScannerLogger(
            run_id=self.result.run_id,
            debug=config.debug,
        )

        # Setup evidence collector
        self.evidence_collector = EvidenceCollector(
            base_dir=config.output.directory,
            run_id=self.result.run_id,
            max_highlight_elements=config.output.max_highlight_elements,
        )

    def _hash_config(self) -> str:
        """Generate hash of configuration for reproducibility."""
        config_str = self.config.model_dump_json()
        return hashlib.sha256(config_str.encode()).hexdigest()[:16]

    async def run(self) -> ScanResult:
        """
        Execute the full scan.

        Returns:
            ScanResult with all findings
        """
        start_time = time.time()

        try:
            self.logger.scan_start(
                target_url=str(self.config.target_url),
                pages=self.config.pages,
            )

            # Get enabled rules
            enabled_rules = self.registry.filter_enabled(self.config.rules)
            self.result.rules_executed = [r.rule_id for r in enabled_rules]

            if not enabled_rules:
                self.logger.warning("No rules enabled for scanning")
                return self.result

            # Launch browser
            async with async_playwright() as p:
                self._browser = await p.chromium.launch(
                    headless=self.config.headless,
                )

                # Scan desktop viewport
                await self._scan_viewport(
                    enabled_rules,
                    self.config.viewport.width,
                    self.config.viewport.height,
                    "desktop",
                )

                # Scan mobile viewport if enabled
                if self.config.check_mobile:
                    await self._scan_viewport(
                        enabled_rules,
                        self.config.mobile_viewport.width,
                        self.config.mobile_viewport.height,
                        "mobile",
                    )

                await self._browser.close()

            # Finalize result
            self.result.duration_ms = int((time.time() - start_time) * 1000)
            self.result.finalize()

            self.logger.scan_complete(
                duration_ms=self.result.duration_ms,
                issues_count=len(self.result.issues),
            )

            return self.result

        except Exception as e:
            self.logger.exception("Scan failed", error=str(e))
            self.result.errors.append(str(e))
            raise

    async def _scan_viewport(
        self,
        rules: list[type[BaseRule]],
        width: int,
        height: int,
        viewport_name: str,
    ) -> None:
        """Scan all pages at a specific viewport."""
        self._context = await self._browser.new_context(
            viewport={"width": width, "height": height},
            user_agent=self.config.user_agent,
        )

        # Setup console log capture
        page = await self._context.new_page()
        page.on("console", lambda msg: self._handle_console(msg))

        try:
            # Authenticate if needed
            is_authenticated = False
            if self.config.auth.enabled:
                is_authenticated = await self._authenticate(page)

            # Scan each page
            for page_path in self.config.pages:
                await self._scan_page(
                    page,
                    page_path,
                    rules,
                    viewport_name,
                    width,
                    height,
                    is_authenticated,
                )

        finally:
            await self._context.close()

    async def _authenticate(self, page: Page) -> bool:
        """
        Perform WordPress authentication.

        Returns:
            True if authentication succeeded
        """
        try:
            auth = self.config.auth
            login_url = f"{self.config.base_url}{auth.wp_admin_url}"

            await page.goto(login_url, timeout=self.config.timeout_ms)
            await page.wait_for_load_state("networkidle")

            # Fill login form
            selectors = auth.login_selectors
            await page.fill(selectors["username_field"], auth.username)
            await page.fill(selectors["password_field"], auth.password)
            await page.click(selectors["submit_button"])

            # Wait for redirect
            await page.wait_for_load_state("networkidle")

            # Check for success indicator
            success = await page.query_selector(selectors["login_success_indicator"])
            self.logger.auth_attempt(success=bool(success))
            return bool(success)

        except Exception as e:
            self.logger.error("Authentication failed", error=str(e))
            return False

    async def _scan_page(
        self,
        page: Page,
        page_path: str,
        rules: list[type[BaseRule]],
        viewport_name: str,
        width: int,
        height: int,
        is_authenticated: bool,
    ) -> None:
        """
        Scan a single page with all enabled rules.
        
        Evidence-first flow:
        1. Navigate to page
        2. Wait for idle
        3. Capture page-level evidence (DOM, console, network)
        4. Run rules to detect issues
        5. For each issue: capture per-issue screenshot + highlight screenshot
        """
        url = f"{self.config.base_url}{page_path}"
        page_result = PageResult(url=url, scan_start=datetime.utcnow())

        self.logger.page_start(url)
        start_time = time.time()

        try:
            # Clear console logs from previous page
            self.evidence_collector.clear_console_logs()
            
            # Navigate to page - use 'commit' to handle sites with persistent preloaders
            # 'commit' waits only for the initial server response, not for full page load
            try:
                await page.goto(url, timeout=self.config.timeout_ms, wait_until="commit")
            except Exception as nav_error:
                # If navigation fails, try once more with longer timeout
                self.logger.debug(f"First navigation attempt failed: {nav_error}")
                await page.goto(url, timeout=self.config.timeout_ms * 2, wait_until="commit")
            
            # Wait for DOM to be ready
            try:
                await page.wait_for_load_state("domcontentloaded", timeout=30000)
            except Exception:
                # Some sites never fire domcontentloaded properly, continue anyway
                self.logger.debug("domcontentloaded timeout, continuing with scan")
            
            # Wait for additional time to allow dynamic content/preloaders
            if self.config.wait_for_idle_ms > 0:
                await page.wait_for_timeout(self.config.wait_for_idle_ms)

            # Capture page-level evidence (shared across all issues on this page+viewport)
            page_evidence: PageEvidence | None = None
            if self.config.output.include_evidence:
                try:
                    page_evidence = await self.evidence_collector.capture_page_evidence(
                        page=page,
                        url=url,
                        viewport=viewport_name,
                    )
                except Exception as e:
                    self.logger.debug(f"Page evidence capture failed: {e}")
                    page_evidence = PageEvidence(
                        url=url,
                        viewport=viewport_name,
                        error=str(e),
                    )
            else:
                page_evidence = PageEvidence(url=url, viewport=viewport_name)
            
            page_result.page_evidence = page_evidence
            
            # Capture page-level screenshot (one per page+viewport)
            page_screenshot_path = None
            if self.config.output.include_evidence:
                try:
                    page_hash = self.evidence_collector._get_page_hash(url)
                    page_screenshot_path = await self.evidence_collector.capture_page_screenshot(
                        page=page,
                        run_id=self.result.run_id,
                        viewport=viewport_name,
                        page_hash=page_hash,
                    )
                except Exception as e:
                    self.logger.debug(f"Page screenshot capture failed: {e}")

            # Create scan context
            context = ScanContext(
                url=url,
                base_url=self.config.base_url,
                page_path=page_path,
                viewport=viewport_name,
                viewport_width=width,
                viewport_height=height,
                evidence_collector=self.evidence_collector,
                is_authenticated=is_authenticated,
            )

            # Import RuleResult for telemetry
            from wp_qa_scanner.models import RuleResult
            
            # Execute each rule
            for rule_class in rules:
                rule_start_time = time.time()
                rule_status = "ran"
                rule_error = None
                issues_found = []
                
                try:
                    rule = rule_class()
                    self.logger.rule_start(rule.rule_id, rule.name)

                    # Check if rule should run
                    if not await rule.should_run(page, context):
                        rule_status = "skipped"
                        continue

                    # Execute rule - returns issues WITHOUT evidence
                    issues = await rule.check(page, context)

                    # Filter by severity threshold
                    threshold = Severity[self.config.rules.severity_threshold]
                    issues = [i for i in issues if i.severity >= threshold]

                    # Capture evidence for each issue
                    for issue in issues:
                        if self.config.output.include_evidence:
                            try:
                                # Determine selectors for highlighting
                                selectors = issue.affected_selectors or []
                                if issue.affected_selector and issue.affected_selector not in selectors:
                                    selectors = [issue.affected_selector] + selectors
                                
                                # Capture per-issue evidence (includes page screenshot fallback)
                                issue.evidence = await self.evidence_collector.collect_issue_evidence(
                                    page=page,
                                    run_id=self.result.run_id,
                                    viewport=viewport_name,
                                    rule_id=rule.rule_id,
                                    issue_id=issue.issue_id,
                                    page_evidence=page_evidence,
                                    page_screenshot_path=page_screenshot_path,
                                    selectors=selectors if selectors else None,
                                    capture_highlight=bool(selectors),
                                )
                                
                                # Update technical details with highlight count if applicable
                                if issue.evidence.highlighted_elements_count > 0:
                                    issue.technical_details = (
                                        f"Highlighted {issue.evidence.highlighted_elements_count} element(s). "
                                        f"{issue.technical_details}"
                                    )
                                    
                            except Exception as e:
                                self.logger.debug(f"Evidence capture failed for {issue.issue_id}: {e}")
                                issue.evidence = Evidence(
                                    screenshot_path=page_screenshot_path,  # Fallback to page screenshot
                                    evidence_error=str(e),
                                    dom_snapshot_path=page_evidence.dom_snapshot_path if page_evidence else None,
                                    console_logs_path=page_evidence.console_logs_path if page_evidence else None,
                                    network_logs_path=page_evidence.network_logs_path if page_evidence else None,
                                )

                        self.logger.issue_found(
                            rule_id=issue.rule_id,
                            severity=issue.severity.value,
                            description=issue.description,
                            selector=issue.affected_selector,
                        )
                    
                    issues_found = issues
                    page_result.issues.extend(issues)
                    
                    # Set status based on findings
                    if len(issues) > 0:
                        rule_status = "findings"
                    else:
                        rule_status = "no_findings"
                    
                    self.logger.rule_complete(rule.rule_id, len(issues))

                except Exception as e:
                    rule_status = "failed"
                    rule_error = str(e)
                    self.logger.error(
                        f"Rule {rule_class.rule_id} failed",
                        error=str(e),
                    )
                
                finally:
                    # Record rule result for telemetry
                    rule_duration_ms = int((time.time() - rule_start_time) * 1000)
                    rule_result = RuleResult(
                        rule_id=rule_class.rule_id,
                        rule_name=rule_class.name,
                        status=rule_status,
                        duration_ms=rule_duration_ms,
                        findings_count=len(issues_found),
                        error=rule_error,
                    )
                    self.result.per_rule_results.append(rule_result)

            page_result.scan_end = datetime.utcnow()
            self.result.add_page_result(page_result)

            duration_ms = int((time.time() - start_time) * 1000)
            self.logger.page_complete(url, len(page_result.issues), duration_ms)

        except Exception as e:
            page_result.error = str(e)
            page_result.scan_end = datetime.utcnow()
            self.result.add_page_result(page_result)
            self.logger.error(f"Page scan failed: {url}", error=str(e))

    def _handle_console(self, msg) -> None:
        """Capture browser console messages."""
        self.evidence_collector.add_console_log({
            "type": msg.type,
            "text": msg.text,
            "location": str(msg.location) if msg.location else None,
        })


async def run_single_rule(
    rule_id: str,
    url: str,
    headless: bool = True,
    timeout_ms: int = 30000,
) -> list[Issue]:
    """
    Run a single rule against a URL for debugging.

    Args:
        rule_id: Rule ID to execute (e.g., "WP001")
        url: Target URL
        headless: Run browser headless
        timeout_ms: Page load timeout

    Returns:
        List of issues found
    """
    registry = get_registry()
    rule_class = registry.get(rule_id)

    if not rule_class:
        raise ValueError(f"Unknown rule: {rule_id}")

    issues: list[Issue] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        try:
            await page.goto(url, timeout=timeout_ms)
            await page.wait_for_load_state("networkidle")

            # Create evidence collector
            evidence_collector = EvidenceCollector(
                base_dir=Path("./wp-qa-reports"),
                run_id=f"debug-{rule_id}",
            )

            scan_context = ScanContext(
                url=url,
                base_url=url.rsplit("/", 1)[0],
                page_path="/",
                viewport="desktop",
                viewport_width=1920,
                viewport_height=1080,
                evidence_collector=evidence_collector,
            )

            rule = rule_class()
            issues = await rule.check(page, scan_context)

        finally:
            await browser.close()

    return issues
