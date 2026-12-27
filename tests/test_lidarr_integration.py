from apit.command_result import CommandResult
from apit import lidarr_integration


def test_lidarr_album_folder_uses_imported_track_paths(tmp_path):
    first = tmp_path / "01 - One.m4a"
    second = tmp_path / "02 - Two.m4a"
    first.touch()
    second.touch()

    folder = lidarr_integration._album_folder_from_event(
        {"lidarr_addedtrackpaths": f"{first}|{second}"}
    )

    assert folder == tmp_path


def test_lidarr_album_folder_rejects_tracks_in_different_folders(tmp_path):
    first_folder = tmp_path / "disc1"
    second_folder = tmp_path / "disc2"
    first_folder.mkdir()
    second_folder.mkdir()
    first = first_folder / "01 - One.m4a"
    second = second_folder / "01 - Two.m4a"
    first.touch()
    second.touch()

    try:
        lidarr_integration._album_folder_from_event(
            {"lidarr_addedtrackpaths": f"{first}|{second}"}
        )
    except ValueError as error:
        assert "more than one folder" in str(error)
    else:
        raise AssertionError("Expected multi-folder album to be rejected")


def test_lidarr_test_event_checks_runtime_write_access(monkeypatch, tmp_path):
    monkeypatch.setattr(
        lidarr_integration,
        "_test_runtime_access",
        lambda: None,
    )

    assert lidarr_integration.main({"lidarr_eventtype": "Test"}) == 0


def test_windows_uppercase_environment_keys_are_recognized(monkeypatch):
    monkeypatch.setattr(
        lidarr_integration.os,
        "environ",
        {"LIDARR_EVENTTYPE": "Test"},
    )
    monkeypatch.setattr(lidarr_integration, "_test_runtime_access", lambda: None)

    assert lidarr_integration.main() == 0


def test_lidarr_import_event_waits_for_stable_tracks_before_review(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.m4a"
    track.touch()
    calls = []

    def fake_review(folder, **kwargs):
        calls.append(("review", folder, kwargs))
        return None, CommandResult.NEEDS_REVIEW

    def fake_wait(paths, **kwargs):
        calls.append(("wait", paths, kwargs))

    monkeypatch.setattr(lidarr_integration, "review_album", fake_review)
    monkeypatch.setattr(lidarr_integration, "_wait_for_tracks_to_settle", fake_wait)

    result = lidarr_integration.main(
        {
            "lidarr_eventtype": "AlbumDownload",
            "lidarr_addedtrackpaths": str(track),
        }
    )

    assert result == 3
    assert calls[0][0] == "wait"
    assert calls[0][1] == [track]
    assert calls[0][2]["start_delay"] == 60.0
    assert calls[0][2]["stable_seconds"] == 30.0
    assert calls[1][0] == "review"
    assert calls[1][1] == tmp_path
    assert calls[1][2]["interactive"] is False


def test_uppercase_windows_event_and_track_path_keys_are_normalized(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.m4a"
    track.touch()
    monkeypatch.setattr(
        lidarr_integration, "_wait_for_tracks_to_settle", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        lidarr_integration,
        "review_album",
        lambda folder, **kwargs: (None, CommandResult.NEEDS_REVIEW),
    )

    result = lidarr_integration.main(
        {
            "LIDARR_EVENTTYPE": "AlbumDownload",
            "LIDARR_ADDEDTRACKPATHS": str(track),
        }
    )

    assert result == 3


def test_stability_timer_restarts_when_a_track_changes(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.m4a"
    track.touch()
    clock = [0.0]
    snapshots = iter([(1,), (1,), (2,), (2,), (2,)])

    monkeypatch.setattr(
        lidarr_integration,
        "_track_snapshot",
        lambda paths: next(snapshots),
    )

    def fake_sleep(seconds):
        clock[0] += seconds

    lidarr_integration._wait_for_tracks_to_settle(
        [track],
        start_delay=0,
        stable_seconds=10,
        poll_interval=5,
        timeout=60,
        monotonic=lambda: clock[0],
        sleep=fake_sleep,
        output_fn=lambda message: None,
    )

    assert clock[0] == 20


def test_runtime_access_creates_and_removes_write_probe(monkeypatch, tmp_path):
    from apit.store import dependencies

    monkeypatch.setattr(dependencies, "app_data_directory", lambda: tmp_path)
    lidarr_integration._test_runtime_access()
    assert list(tmp_path.iterdir()) == []
