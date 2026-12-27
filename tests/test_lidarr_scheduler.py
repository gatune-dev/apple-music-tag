from types import SimpleNamespace

import pytest

from apit import lidarr_scheduler


def test_task_registration_script_grants_localservice_only_task_execution():
    script = lidarr_scheduler.build_task_registration_script(
        r"C:\Nova Tag\python.exe",
        "-m apit.gui --lidarr-wake",
        r"C:\Nova Tag",
    )

    assert "New-ScheduledTaskPrincipal" in script
    assert "LogonType Interactive" in script
    assert "New-ScheduledTaskTrigger" not in script
    assert "GRGX;;;LS" in script
    assert "SetSecurityDescriptor" in script
    assert "C:\\Nova Tag" not in script


def test_task_registration_fails_outside_windows():
    with pytest.raises(RuntimeError, match="Windows only"):
        lidarr_scheduler.install_lidarr_wake_task(platform_name="posix")


def test_task_registration_reports_windows_failure():
    def runner(*_args, **_kwargs):
        return SimpleNamespace(returncode=1, stderr="access denied", stdout="")

    with pytest.raises(RuntimeError, match="access denied"):
        lidarr_scheduler.install_lidarr_wake_task(
            runner=runner,
            platform_name="nt",
        )


def test_trigger_uses_exact_task_name():
    captured = {}

    def runner(args, **kwargs):
        captured["args"] = args
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    lidarr_scheduler.trigger_lidarr_wake_task(
        runner=runner,
        platform_name="nt",
    )

    assert captured["args"] == [
        "schtasks.exe",
        "/run",
        "/tn",
        r"\NovaTagProcessLidarrImport",
    ]

def test_remove_task_uses_only_nova_tag_task_name():
    captured = {}

    def runner(args, **kwargs):
        captured["args"] = args
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    message = lidarr_scheduler.remove_lidarr_wake_task(
        runner=runner,
        platform_name="nt",
    )

    import base64

    script = base64.b64decode(captured["args"][-1]).decode("utf-16le")
    assert "Nova Tag" in message
    assert "Unregister-ScheduledTask" in script
    assert "NovaTagProcessLidarrImport" in script
