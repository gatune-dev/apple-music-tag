import subprocess

from apit import process


def test_run_hidden_disables_console_window_on_windows(monkeypatch):
    captured = {}

    def fake_run(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(process.os, "name", "nt")
    monkeypatch.setattr(process.subprocess, "CREATE_NO_WINDOW", 0x08000000, raising=False)
    monkeypatch.setattr(process.subprocess, "run", fake_run)

    result = process.run_hidden(["ffmpeg", "-version"], capture_output=True, text=True)

    assert result.returncode == 0
    assert captured["kwargs"]["creationflags"] == 0x08000000
    assert captured["kwargs"]["capture_output"] is True
    assert captured["kwargs"]["text"] is True


def test_run_hidden_preserves_explicit_creation_flags(monkeypatch):
    captured = {}

    def fake_run(*args, **kwargs):
        captured.update(kwargs)
        return subprocess.CompletedProcess(args[0], 0)

    monkeypatch.setattr(process.os, "name", "nt")
    monkeypatch.setattr(process.subprocess, "CREATE_NO_WINDOW", 0x08000000, raising=False)
    monkeypatch.setattr(process.subprocess, "run", fake_run)

    process.run_hidden(["tool"], creationflags=0x00000010)

    assert captured["creationflags"] == 0x00000010
