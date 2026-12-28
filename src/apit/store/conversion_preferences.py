"""Persistent user preference for FLAC conversion quality."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile

from apit.store.dependencies import app_data_directory

DEFAULT_CONVERSION_QUALITY = "aac_400"
VALID_CONVERSION_QUALITIES = {"aac_400", "alac"}


def load_conversion_quality() -> str:
    path = app_data_directory() / "settings.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        value = data.get("conversion_quality") if isinstance(data, dict) else None
        return value if value in VALID_CONVERSION_QUALITIES else DEFAULT_CONVERSION_QUALITY
    except (OSError, ValueError, TypeError):
        return DEFAULT_CONVERSION_QUALITY


def save_conversion_quality(value: str) -> None:
    if value not in VALID_CONVERSION_QUALITIES:
        raise ValueError("Unsupported conversion quality.")
    path = app_data_directory() / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    data["conversion_quality"] = value
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".settings.", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
