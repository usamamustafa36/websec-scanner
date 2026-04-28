"""
Structured logging for WordPress QA Scanner.

Provides consistent, structured logs with run IDs for traceability.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog
from rich.console import Console
from rich.logging import RichHandler


def setup_logging(
    level: str = "INFO",
    run_id: str = "",
    debug: bool = False,
    log_file: str | None = None,
) -> structlog.stdlib.BoundLogger:
    """
    Configure structured logging for the scanner.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        run_id: Unique run identifier to include in all logs
        debug: Enable debug mode with verbose output
        log_file: Optional file path to write logs

    Returns:
        Configured structlog logger
    """
    if debug:
        level = "DEBUG"

    # Configure standard logging with Rich handler for console
    console = Console(stderr=True)

    handlers: list[logging.Handler] = [
        RichHandler(
            console=console,
            show_time=True,
            show_path=debug,
            rich_tracebacks=True,
            tracebacks_show_locals=debug,
        )
    ]

    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        )
        handlers.append(file_handler)

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        handlers=handlers,
        format="%(message)s",
        force=True,
    )

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer(colors=True),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Create logger with run_id context
    logger = structlog.get_logger()
    if run_id:
        logger = logger.bind(run_id=run_id)

    return logger


def get_logger(name: str = "wp_qa_scanner") -> structlog.stdlib.BoundLogger:
    """Get a logger instance with optional name binding."""
    return structlog.get_logger(name)


class ScannerLogger:
    """
    High-level logger for scanner operations.

    Provides semantic logging methods for common scanner events.
    """

    def __init__(self, run_id: str = "", debug: bool = False):
        self.run_id = run_id
        self._debug_mode = debug  # Renamed to avoid collision with debug() method
        self._logger = setup_logging(
            level="DEBUG" if debug else "INFO",
            run_id=run_id,
            debug=debug,
        )

    def bind(self, **context: Any) -> "ScannerLogger":
        """Create a new logger with additional context."""
        new_logger = ScannerLogger(self.run_id, self._debug_mode)
        new_logger._logger = self._logger.bind(**context)
        return new_logger

    def info(self, message: str, **kwargs: Any) -> None:
        self._logger.info(message, **kwargs)

    def debug(self, message: str, **kwargs: Any) -> None:
        self._logger.debug(message, **kwargs)

    def warning(self, message: str, **kwargs: Any) -> None:
        self._logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs: Any) -> None:
        self._logger.error(message, **kwargs)

    def exception(self, message: str, **kwargs: Any) -> None:
        self._logger.exception(message, **kwargs)

    # Semantic logging methods

    def scan_start(self, target_url: str, pages: list[str]) -> None:
        """Log scan start."""
        self._logger.info(
            "Starting WordPress QA scan",
            target_url=target_url,
            pages_count=len(pages),
        )

    def scan_complete(self, duration_ms: int, issues_count: int) -> None:
        """Log scan completion."""
        self._logger.info(
            "Scan complete",
            duration_ms=duration_ms,
            issues_found=issues_count,
        )

    def page_start(self, url: str) -> None:
        """Log page scan start."""
        self._logger.info("Scanning page", url=url)

    def page_complete(self, url: str, issues_count: int, duration_ms: int) -> None:
        """Log page scan completion."""
        self._logger.info(
            "Page scan complete",
            url=url,
            issues=issues_count,
            duration_ms=duration_ms,
        )

    def rule_start(self, rule_id: str, rule_name: str) -> None:
        """Log rule execution start."""
        self._logger.debug("Executing rule", rule_id=rule_id, rule_name=rule_name)

    def rule_complete(self, rule_id: str, issues_count: int) -> None:
        """Log rule execution completion."""
        level = "info" if issues_count > 0 else "debug"
        getattr(self._logger, level)(
            "Rule complete",
            rule_id=rule_id,
            issues_found=issues_count,
        )

    def issue_found(
        self,
        rule_id: str,
        severity: str,
        description: str,
        selector: str | None = None,
    ) -> None:
        """Log issue discovery."""
        self._logger.warning(
            "Issue found",
            rule_id=rule_id,
            severity=severity,
            description=description[:100],
            selector=selector,
        )

    def evidence_captured(self, evidence_type: str, path: str) -> None:
        """Log evidence capture."""
        self._logger.debug(
            "Evidence captured",
            type=evidence_type,
            path=path,
        )

    def auth_attempt(self, success: bool) -> None:
        """Log authentication attempt."""
        if success:
            self._logger.info("WordPress authentication successful")
        else:
            self._logger.error("WordPress authentication failed")
