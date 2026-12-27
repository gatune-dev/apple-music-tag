"""Local Lidarr discovery and API connection diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from collections.abc import Callable


@dataclass(frozen=True)
class LidarrConnection:
    """A discovered local Lidarr instance; the API key is never displayed."""

    base_url: str
    api_key: str
    config_path: Path


@dataclass(frozen=True)
class LidarrConnectionTest:
    """Safe, user-facing result of a Lidarr system-status request."""

    success: bool
    message: str
    version: str | None = None
    instance_name: str | None = None


def _config_candidates(environment: dict[str, str] | None = None) -> tuple[Path, ...]:
    values = os.environ if environment is None else environment
    candidates: list[Path] = []
    program_data = values.get("PROGRAMDATA")
    local_app_data = values.get("LOCALAPPDATA")
    if program_data:
        candidates.append(Path(program_data) / "Lidarr" / "config.xml")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Lidarr" / "config.xml")
    if os.name == "nt":
        candidates.append(Path("C:/ProgramData/Lidarr/config.xml"))
    return tuple(dict.fromkeys(candidates))


def _xml_value(root: ET.Element, name: str, default: str = "") -> str:
    wanted = name.casefold()
    for element in root.iter():
        if element.tag.casefold() == wanted and element.text:
            return element.text.strip()
    return default


def discover_lidarr(
    *,
    environment: dict[str, str] | None = None,
    config_paths: tuple[Path, ...] | None = None,
) -> LidarrConnection | None:
    """Find a standard local Lidarr config and derive its local API endpoint."""
    for path in config_paths or _config_candidates(environment):
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError):
            continue
        api_key = _xml_value(root, "ApiKey")
        port_text = _xml_value(root, "Port", "8686")
        if not api_key or not port_text.isdigit():
            continue
        port = int(port_text)
        if not 1 <= port <= 65535:
            continue
        url_base = _xml_value(root, "UrlBase").strip("/")
        base_url = f"http://127.0.0.1:{port}"
        if url_base:
            base_url += f"/{url_base}"
        return LidarrConnection(base_url, api_key, path)
    return None


def check_lidarr_connection(
    connection: LidarrConnection,
    *,
    opener: Callable = urlopen,
    timeout: float = 5.0,
) -> LidarrConnectionTest:
    """Call Lidarr's authenticated system-status endpoint with a short timeout."""
    parsed = urlsplit(connection.base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return LidarrConnectionTest(False, "The detected Lidarr address is invalid.")
    endpoint = connection.base_url.rstrip("/") + "/api/v1/system/status"
    request = Request(
        endpoint,
        headers={
            "X-Api-Key": connection.api_key,
            "Accept": "application/json",
            "User-Agent": "NovaTag-Lidarr-Integration",
        },
    )
    try:
        with opener(request, timeout=timeout) as response:
            payload = response.read(1024 * 1024 + 1)
        if len(payload) > 1024 * 1024:
            return LidarrConnectionTest(False, "Lidarr returned an unexpectedly large response.")
        data = json.loads(payload.decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("version"), str):
            return LidarrConnectionTest(False, "Lidarr responded, but its status data was not recognised.")
        return LidarrConnectionTest(
            True,
            "Connected to Lidarr successfully.",
            data.get("version"),
            data.get("instanceName") if isinstance(data.get("instanceName"), str) else None,
        )
    except HTTPError as error:
        if error.code in {401, 403}:
            message = "Lidarr rejected the API key. Check the key in Lidarr settings."
        else:
            message = f"Lidarr returned HTTP {error.code}."
        return LidarrConnectionTest(False, message)
    except (URLError, TimeoutError, OSError):
        return LidarrConnectionTest(
            False,
            "Nova Tag could not reach Lidarr. Check that Lidarr is running and listening on this PC.",
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        return LidarrConnectionTest(False, "Lidarr returned an invalid status response.")
