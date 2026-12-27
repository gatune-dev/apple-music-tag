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
