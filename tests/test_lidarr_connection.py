import json
from pathlib import Path
from urllib.error import HTTPError
from io import BytesIO

from apit.lidarr_connection import (
    LidarrConnection,
    discover_lidarr,
    check_lidarr_connection,
)


def test_discover_lidarr_reads_port_url_base_and_api_key(tmp_path):
    config = tmp_path / "config.xml"
    config.write_text(
        "<Config><Port>8687</Port><UrlBase>/lidarr</UrlBase>"
        "<ApiKey>secret-key</ApiKey></Config>",
        encoding="utf-8",
    )

    result = discover_lidarr(config_paths=(config,))

    assert result is not None
    assert result.base_url == "http://127.0.0.1:8687/lidarr"
    assert result.api_key == "secret-key"
    assert result.config_path == config


def test_discover_lidarr_skips_missing_or_invalid_config(tmp_path):
    missing_key = tmp_path / "missing-key.xml"
    missing_key.write_text("<Config><Port>8686</Port></Config>", encoding="utf-8")
    invalid = tmp_path / "invalid.xml"
    invalid.write_text("<Config>", encoding="utf-8")

    assert discover_lidarr(config_paths=(invalid, missing_key)) is None


def test_lidarr_connection_test_sends_api_key_and_parses_status():
    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, _limit):
            return json.dumps({"version": "2.7.1", "instanceName": "Lidarr"}).encode()

    def opener(request, timeout):
        captured["url"] = request.full_url
        captured["key"] = request.get_header("X-api-key")
        captured["timeout"] = timeout
        return Response()

    connection = LidarrConnection("http://127.0.0.1:8686", "secret", Path("config.xml"))
    result = check_lidarr_connection(connection, opener=opener)

    assert result.success is True
    assert result.version == "2.7.1"
    assert result.instance_name == "Lidarr"
    assert captured["url"].endswith("/api/v1/system/status")
    assert captured["key"] == "secret"
    assert captured["timeout"] == 5.0


def test_lidarr_connection_test_reports_bad_api_key():
    connection = LidarrConnection("http://127.0.0.1:8686", "bad", Path("config.xml"))

    def opener(_request, timeout):
        raise HTTPError("http://127.0.0.1", 401, "Unauthorized", {}, BytesIO())

    result = check_lidarr_connection(connection, opener=opener)

    assert result.success is False
    assert "API key" in result.message
