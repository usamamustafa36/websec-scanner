"""
Evidence collector for WordPress QA Scanner.

FIXED: Screenshot capture with animations="disabled" to skip font waits.
"""

from __future__ import annotations

import hashlib
import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import aiofiles

if TYPE_CHECKING:
    from playwright.async_api import Page

from wp_qa_scanner.models import (
    Evidence,
    PageEvidence,
    generate_evidence_path,
    generate_page_evidence_path,
)

DEFAULT_MAX_HIGHLIGHT_ELEMENTS = 10

HIGHLIGHT_CSS = """
outline: 3px solid red !important;
outline-offset: 2px !important;
background-color: rgba(255, 0, 0, 0.1) !important;
"""


class EvidenceCollector:
    """Collects and stores evidence during scans with fixed screenshot capture."""

    def __init__(
        self,
        base_dir: Path,
        run_id: str,
        max_highlight_elements: int = DEFAULT_MAX_HIGHLIGHT_ELEMENTS,
    ):
        self.base_dir = Path(base_dir)
        self.run_id = run_id
        self.max_highlight_elements = max_highlight_elements
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._console_logs: list[dict[str, Any]] = []
        self._page_evidence_cache: dict[str, PageEvidence] = {}
        self._page_screenshot_cache: dict[str, str] = {}

    def _get_page_cache_key(self, url: str, viewport: str) -> str:
        return f"{url}:{viewport}"

    def _get_page_hash(self, url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:12]

    def _ensure_path_exists(self, filepath: Path) -> None:
        filepath.parent.mkdir(parents=True, exist_ok=True)

    async def safe_screenshot(
        self,
        page: "Page",
        filepath: Path,
        full_page: bool = True,
        timeout: int = 10000,
    ) -> tuple[bool, str | None]:
        """
        Intelligent screenshot capture with multiple fallback strategies.
        
        Strategies (in order):
        1. Try with animations disabled + short timeout
        2. Try with omit_background (lighter rendering)
        3. Try viewport-only (no scrolling)
        4. Try with reduced quality
        
        This handles sites with slow fonts, heavy animations, or rendering issues.
        """
        try:
            self._ensure_path_exists(filepath)
            
            # Quick DOM check
            try:
                await page.wait_for_load_state("domcontentloaded", timeout=3000)
            except Exception:
                pass
            
            # Minimal stabilization
            await page.wait_for_timeout(300)
            
            # STRATEGY 1: Fast screenshot with animations disabled
            try:
                await page.screenshot(
                    path=str(filepath),
                    full_page=full_page,
                    timeout=5000,  # Aggressive 5s timeout
                    animations="disabled",
                    scale="css",  # Use CSS pixels for consistency
                )
                return True, None
            except Exception as e1:
                # Strategy 1 failed, try lighter rendering
                pass
            
            # STRATEGY 2: Omit background (lighter rendering)
            try:
                await page.screenshot(
                    path=str(filepath),
                    full_page=full_page,
                    timeout=5000,
                    animations="disabled",
                    omit_background=True,  # Skip background rendering
                )
                return True, None
            except Exception as e2:
                pass
            
            # STRATEGY 3: Viewport-only (no scrolling)
            try:
                await page.screenshot(
                    path=str(filepath),
                    full_page=False,  # Just visible viewport
                    timeout=3000,
                    animations="disabled",
                )
                return True, None
            except Exception as e3:
                pass
            
            # STRATEGY 4: Reduced quality, minimal timeout
            try:
                await page.screenshot(
                    path=str(filepath),
                    full_page=False,
                    timeout=2000,
                    animations="disabled",
                    quality=60,  # Lower quality for speed
                    type="jpeg",  # JPEG is faster than PNG
                )
                # Rename to .png for consistency
                jpeg_path = filepath.with_suffix('.jpeg')
                if jpeg_path.exists():
                    jpeg_path.rename(filepath)
                return True, None
            except Exception as e4:
                # All strategies failed
                error_msg = f"All screenshot strategies failed. Last error: {str(e4)}"
                stack = traceback.format_exc()[:200]
                return False, f"{error_msg}\nStack: {stack}"
            
        except Exception as e:
            return False, f"Screenshot setup error: {str(e)}"

    async def capture_page_screenshot(
        self,
        page: "Page",
        run_id: str,
        viewport: str,
        page_hash: str,
    ) -> str | None:
        """Capture page-level screenshot (one per page+viewport)."""
        cache_key = f"{page_hash}:{viewport}"
        
        if cache_key in self._page_screenshot_cache:
            return self._page_screenshot_cache[cache_key]
        
        rel_path = f"evidence/screenshots/{run_id}/{viewport}/page_{page_hash}.png"
        filepath = self.base_dir / rel_path
        
        success, _ = await self.safe_screenshot(page, filepath)
        
        if success:
            self._page_screenshot_cache[cache_key] = rel_path
            return rel_path
        return None

    async def capture_issue_screenshot(
        self,
        page: "Page",
        run_id: str,
        viewport: str,
        rule_id: str,
        issue_id: str,
        full_page: bool = True,
    ) -> tuple[str | None, str | None]:
        """Capture issue-specific screenshot."""
        rel_path = generate_evidence_path(
            run_id=run_id,
            viewport=viewport,
            rule_id=rule_id,
            issue_id=issue_id,
        )
        filepath = self.base_dir / rel_path
        
        success, error = await self.safe_screenshot(page, filepath, full_page=full_page)
        
        if success:
            return rel_path, None
        else:
            return None, error

    async def capture_highlight_screenshot(
        self,
        page: "Page",
        run_id: str,
        viewport: str,
        rule_id: str,
        issue_id: str,
        selectors: list[str],
        full_page: bool = True,
    ) -> tuple[str | None, int, str | None]:
        """Capture screenshot with highlighted elements."""
        if not selectors:
            return None, 0, None
        
        highlighted_count = 0
        style_tag_id = f"wp-qa-highlight-{issue_id}"
        
        try:
            limited_selectors = selectors[:self.max_highlight_elements]
            
            css_rules = []
            for selector in limited_selectors:
                escaped_selector = selector.replace('"', '\\"')
                css_rules.append(f'{escaped_selector} {{ {HIGHLIGHT_CSS} }}')
            
            css_content = "\n".join(css_rules)
            
            await page.evaluate(f"""
                () => {{
                    const style = document.createElement('style');
                    style.id = '{style_tag_id}';
                    style.textContent = `{css_content}`;
                    document.head.appendChild(style);
                }}
            """)
            
            highlighted_count = await page.evaluate(f"""
                () => {{
                    const selectors = {json.dumps(limited_selectors)};
                    let count = 0;
                    for (const sel of selectors) {{
                        try {{
                            const els = document.querySelectorAll(sel);
                            count += els.length;
                        }} catch (e) {{}}
                    }}
                    return Math.min(count, {self.max_highlight_elements});
                }}
            """)
            
            rel_path = generate_evidence_path(
                run_id=run_id,
                viewport=viewport,
                rule_id=rule_id,
                issue_id=issue_id,
                suffix="_highlight",
            )
            filepath = self.base_dir / rel_path
            
            success, error = await self.safe_screenshot(page, filepath, full_page=full_page)
            
            if success:
                return rel_path, highlighted_count, None
            else:
                return None, highlighted_count, error
            
        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            return None, 0, error_msg
        finally:
            try:
                await page.evaluate(f"""
                    () => {{
                        const style = document.getElementById('{style_tag_id}');
                        if (style) style.remove();
                    }}
                """)
            except Exception:
                pass

    async def capture_page_evidence(
        self,
        page: "Page",
        url: str,
        viewport: str,
    ) -> PageEvidence:
        """Capture page-level evidence (DOM, console, network)."""
        cache_key = self._get_page_cache_key(url, viewport)
        
        if cache_key in self._page_evidence_cache:
            return self._page_evidence_cache[cache_key]
        
        page_hash = self._get_page_hash(url)
        error = None
        dom_path = None
        console_path = None
        network_path = None
        
        try:
            dom_rel_path = generate_page_evidence_path(
                run_id=self.run_id,
                viewport=viewport,
                page_hash=page_hash,
                evidence_type="dom",
                extension="html",
            )
            dom_filepath = self.base_dir / dom_rel_path
            self._ensure_path_exists(dom_filepath)
            
            html_content = await page.content()
            async with aiofiles.open(dom_filepath, "w", encoding="utf-8") as f:
                await f.write(html_content)
            dom_path = dom_rel_path
            
        except Exception as e:
            error = f"DOM capture failed: {e}"
        
        try:
            console_rel_path = generate_page_evidence_path(
                run_id=self.run_id,
                viewport=viewport,
                page_hash=page_hash,
                evidence_type="console",
                extension="json",
            )
            console_filepath = self.base_dir / console_rel_path
            self._ensure_path_exists(console_filepath)
            
            async with aiofiles.open(console_filepath, "w", encoding="utf-8") as f:
                await f.write(json.dumps(self._console_logs, indent=2))
            console_path = console_rel_path
            
        except Exception as e:
            if error:
                error += f"; Console capture failed: {e}"
            else:
                error = f"Console capture failed: {e}"
        
        try:
            network_rel_path = generate_page_evidence_path(
                run_id=self.run_id,
                viewport=viewport,
                page_hash=page_hash,
                evidence_type="network",
                extension="json",
            )
            network_filepath = self.base_dir / network_rel_path
            self._ensure_path_exists(network_filepath)
            
            network_data = await page.evaluate("""
                () => {
                    const entries = performance.getEntriesByType('resource');
                    return entries.map(e => ({
                        name: e.name,
                        type: e.initiatorType,
                        duration: e.duration,
                        transferSize: e.transferSize || 0,
                        encodedBodySize: e.encodedBodySize || 0,
                        failed: e.transferSize === 0 && e.encodedBodySize === 0,
                    }));
                }
            """)
            
            async with aiofiles.open(network_filepath, "w", encoding="utf-8") as f:
                await f.write(json.dumps(network_data, indent=2))
            network_path = network_rel_path
            
        except Exception as e:
            if error:
                error += f"; Network capture failed: {e}"
            else:
                error = f"Network capture failed: {e}"
        
        page_evidence = PageEvidence(
            url=url,
            viewport=viewport,
            dom_snapshot_path=dom_path,
            console_logs_path=console_path,
            network_logs_path=network_path,
            error=error,
        )
        
        self._page_evidence_cache[cache_key] = page_evidence
        
        return page_evidence

    async def collect_issue_evidence(
        self,
        page: "Page",
        run_id: str,
        viewport: str,
        rule_id: str,
        issue_id: str,
        page_evidence: PageEvidence,
        page_screenshot_path: str | None,
        selectors: list[str] | None = None,
        capture_highlight: bool = True,
    ) -> Evidence:
        """Collect complete evidence for a specific issue."""
        evidence_errors = []
        
        screenshot_path = page_screenshot_path
        
        issue_screenshot_path, issue_error = await self.capture_issue_screenshot(
            page=page,
            run_id=run_id,
            viewport=viewport,
            rule_id=rule_id,
            issue_id=issue_id,
        )
        
        if issue_screenshot_path:
            screenshot_path = issue_screenshot_path
        elif issue_error:
            evidence_errors.append(f"Issue screenshot: {issue_error}")
        
        highlight_path = None
        highlighted_count = 0
        
        if selectors and capture_highlight:
            highlight_path, highlighted_count, highlight_error = await self.capture_highlight_screenshot(
                page=page,
                run_id=run_id,
                viewport=viewport,
                rule_id=rule_id,
                issue_id=issue_id,
                selectors=selectors,
            )
            if highlight_error:
                evidence_errors.append(f"Highlight screenshot: {highlight_error}")
        
        affected_html = None
        if selectors:
            try:
                selector = selectors[0]
                affected_html = await page.evaluate(f"""
                    () => {{
                        const el = document.querySelector('{selector}');
                        return el ? el.outerHTML.substring(0, 500) : null;
                    }}
                """)
            except Exception:
                pass
        
        evidence_error = "; ".join(evidence_errors) if evidence_errors else None
        
        return Evidence(
            screenshot_path=screenshot_path,
            highlight_screenshot_path=highlight_path,
            dom_snapshot_path=page_evidence.dom_snapshot_path,
            console_logs_path=page_evidence.console_logs_path,
            network_logs_path=page_evidence.network_logs_path,
            affected_html=affected_html,
            highlighted_elements_count=highlighted_count,
            evidence_error=evidence_error,
        )

    def add_console_log(self, log_entry: dict[str, Any]) -> None:
        self._console_logs.append({"timestamp": datetime.now().isoformat(), **log_entry})

    def clear_console_logs(self) -> None:
        self._console_logs.clear()

    def get_evidence_dir(self) -> Path:
        return self.base_dir / "evidence"
    
    async def collect_full_evidence(
        self,
        page: "Page",
        name: str,
        selector: str | None = None,
    ) -> Evidence:
        """
        DEPRECATED: Backward-compatible wrapper for legacy rules.
        
        Returns minimal Evidence object. Legacy rules should be updated
        to use the engine's evidence collection instead.
        """
        evidence = Evidence()
        try:
            temp_path = self.base_dir / f"evidence/temp/{name}.png"
            temp_path.parent.mkdir(parents=True, exist_ok=True)
            success, error = await self.safe_screenshot(page, temp_path, full_page=False)
            if success:
                evidence.screenshot_path = str(temp_path.relative_to(self.base_dir))
            else:
                evidence.evidence_error = error
        except Exception as e:
            evidence.evidence_error = f"Legacy evidence collection failed: {str(e)}"
        return evidence
