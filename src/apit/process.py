"""Helpers for launching child processes without flashing console windows."""

from __future__ import annotations

import os
import subprocess
from typing import Any


def run_hidden(*popenargs: Any, **kwargs: Any) -> subprocess.CompletedProcess:
    """Run a child process without opening a console window on Windows.

    Captured stdout/stderr remain available to the caller, so GUI operations can
    report diagnostics in the application log instead of spawning console windows.
    Explicit creation flags supplied by a caller are preserved.
    """
    if os.name == "nt":
        kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return subprocess.run(*popenargs, **kwargs)
