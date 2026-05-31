"""Logger central da Lucy."""
from __future__ import annotations

import logging
from rich.logging import RichHandler
from rich.console import Console

import config

console = Console()
_configured = False


def setup_logging() -> None:
    global _configured
    if _configured:
        return
    level = getattr(logging, config.LOG_LEVEL, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True, show_path=False)],
    )
    for noisy in ("httpx", "openai", "urllib3", "chromadb"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    _configured = True


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)


def banner(text: str) -> None:
    console.rule(f"[bold cyan]{text}[/bold cyan]")


def say(text: str, style: str = "bold green") -> None:
    console.print(f"[{style}]Lucy:[/{style}] {text}")


def heard(text: str) -> None:
    console.print(f"[bold yellow]Você:[/bold yellow] {text}")
