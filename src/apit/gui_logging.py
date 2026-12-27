"""Shared timestamp formatting for visible Nova Tag diagnostic logs."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


def format_log_entry(message: str, *, timestamp: str | None = None) -> str:
    """Prefix every line with one local, timezone-aware timestamp."""
    stamp = timestamp or datetime.now().astimezone().isoformat(timespec="seconds")
    lines = str(message).splitlines() or [""]
    return "\n".join(f"[{stamp}] {line}" for line in lines)


def read_appended_log(path: str | Path, offset: int = 0) -> str:
    """Read only bytes appended to a diagnostic log after a saved file offset."""
    with Path(path).open("rb") as log_file:
        log_file.seek(max(0, offset))
        return log_file.read().decode("utf-8", errors="replace")
