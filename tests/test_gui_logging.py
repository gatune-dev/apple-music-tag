from apit.gui_logging import format_log_entry


def test_format_log_entry_adds_timezone_aware_timestamp_to_message():
    result = format_log_entry("Album preview started", timestamp="2026-12-27T09:30:00+01:00")

    assert result == "[2026-12-27T09:30:00+01:00] Album preview started"


def test_format_log_entry_timestamps_every_traceback_line():
    result = format_log_entry(
        "Traceback (most recent call last):\n  File \"worker.py\", line 4\nRuntimeError: failed",
        timestamp="2026-12-27T09:30:00+01:00",
    )

    assert result.splitlines() == [
        "[2026-12-27T09:30:00+01:00] Traceback (most recent call last):",
        "[2026-12-27T09:30:00+01:00]   File \"worker.py\", line 4",
        "[2026-12-27T09:30:00+01:00] RuntimeError: failed",
    ]


def test_format_log_entry_handles_empty_message():
    assert format_log_entry("", timestamp="test-time") == "[test-time] "

\n\ndef test_read_appended_log_returns_only_new_output(tmp_path):
    from apit.gui_logging import read_appended_log

    path = tmp_path / "Lidarr-Custom-Script.log"
    path.write_text("previous run\\n", encoding="utf-8")
    offset = path.stat().st_size
    with path.open("a", encoding="utf-8") as log_file:
        log_file.write("new run\\nPython traceback\\n")

    assert read_appended_log(path, offset) == "new run\\nPython traceback\\n"


def test_read_appended_log_decodes_invalid_bytes_without_failing(tmp_path):
    from apit.gui_logging import read_appended_log

    path = tmp_path / "Lidarr-Custom-Script.log"
    path.write_bytes(b"diagnostic: \\xff")
    assert read_appended_log(path) == "diagnostic: \\ufffd"
