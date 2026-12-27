"""Shared timestamp formatting for visible Nova Tag diagnostic logs."""

from __future__ import annotations

from datetime import datetime


def format_log_entry(message: str, *, timestamp: str | None = None) -> str:
    """Prefix every line with one local, timezone-aware timestamp."""
    stamp = timestamp or datetime.now().astimezone().isoformat(timespec="seconds")
    lines = str(message).splitlines() or [""]
    return "\n".join(f"[{stamp}] {line}" for line in lines)
