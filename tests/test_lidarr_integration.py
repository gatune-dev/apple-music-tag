from pathlib import Path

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



def test_lidarr_test_event_logs_runtime_permission_failure(monkeypatch, tmp_path, capsys):
    def fail_runtime_access():
        raise PermissionError("access denied to runtime directory")

    monkeypatch.setattr(
        lidarr_integration,
        "_test_runtime_access",
        fail_runtime_access,
    )

    assert lidarr_integration.main({"lidarr_eventtype": "Test"}) == 1
    captured = capsys.readouterr()
    assert "PermissionError" in captured.err
    assert "access denied to runtime directory" in captured.err
    assert "Traceback" in captured.err

def test_windows_uppercase_environment_keys_are_recognized(monkeypatch, tmp_path):
    from apit.store import dependencies

    monkeypatch.setattr(
        lidarr_integration.os,
        "environ",
        {"LIDARR_EVENTTYPE": "Test"},
    )
    monkeypatch.setattr(dependencies, "app_data_directory", lambda: tmp_path)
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
    monkeypatch.setattr(lidarr_integration, "_wait_for_album_quiet_period", fake_wait)

    result = lidarr_integration.main(
        {
            "lidarr_eventtype": "AlbumDownload",
            "lidarr_addedtrackpaths": str(track),
        }
    )

    assert result == 3
    assert calls[0][0] == "wait"
    assert calls[0][1] == [track]
    assert calls[0][2]["start_delay"] == 0.0
    assert calls[0][2]["quiet_seconds"] == 3.0
    assert calls[0][2]["poll_interval"] == 1.0
    assert calls[0][2]["album_folder"] == tmp_path
    assert calls[1][0] == "review"
    assert calls[1][1] == tmp_path
    assert calls[1][2]["interactive"] is False


def test_uppercase_windows_event_and_track_path_keys_are_normalized(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.m4a"
    track.touch()
    monkeypatch.setattr(
        lidarr_integration, "_wait_for_album_quiet_period", lambda *args, **kwargs: None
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


def test_album_quiet_timer_restarts_when_any_album_file_changes(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.m4a"
    artwork = tmp_path / "cover.jpg"
    track.touch()
    artwork.touch()
    clock = [0.0]
    snapshots = iter([
        (("track", 1), ("cover", 1)),
        (("track", 1), ("cover", 2)),
        (("track", 1), ("cover", 2)),
        (("track", 1), ("cover", 2)),
        (("track", 1), ("cover", 2)),
        (("track", 1), ("cover", 2)),
    ])
    monkeypatch.setattr(
        lidarr_integration,
        "_album_file_snapshot",
        lambda folder: next(snapshots),
    )
    def fake_sleep(seconds):
        clock[0] += seconds

    lidarr_integration._wait_for_album_quiet_period(
        [track],
        album_folder=tmp_path,
        start_delay=0,
        quiet_seconds=3,
        poll_interval=1,
        timeout=30,
        monotonic=lambda: clock[0],
        sleep=fake_sleep,
        output_fn=lambda message: None,
    )

    # The artwork modification at t=1 resets the timer; processing is not
    # allowed until three complete seconds after that change.
    assert clock[0] == 4


def test_quiet_gate_can_be_cancelled_before_processing(monkeypatch, tmp_path):
    import threading

    track = tmp_path / "01.flac"
    track.write_bytes(b"audio")
    cancel_event = threading.Event()
    cancel_event.set()

    try:
        lidarr_integration._wait_for_album_quiet_period(
            [track],
            album_folder=tmp_path,
            start_delay=0,
            quiet_seconds=3,
            poll_interval=1,
            timeout=10,
            cancel_event=cancel_event,
            output_fn=lambda message: None,
        )
    except InterruptedError as error:
        assert "cancelled" in str(error).casefold()
    else:
        raise AssertionError("Expected the quiet-period wait to be cancelled")


def test_album_snapshot_includes_every_file_and_nested_folder(tmp_path):
    track = tmp_path / "01 - One.m4a"
    artwork = tmp_path / "cover.jpg"
    disc_folder = tmp_path / "Disc 2"
    disc_folder.mkdir()
    second_track = disc_folder / "01 - Two.m4a"
    for path in (track, artwork, second_track):
        path.write_bytes(b"album-data")

    snapshot = lidarr_integration._album_file_snapshot(tmp_path)

    assert len(snapshot) == 3
    assert {Path(item[0]).name for item in snapshot} == {
        "01 - One.m4a",
        "cover.jpg",
        "01 - Two.m4a",
    }


def test_runtime_access_creates_and_removes_write_probe(monkeypatch, tmp_path):
    from apit.store import dependencies

    monkeypatch.setattr(dependencies, "app_data_directory", lambda: tmp_path)
    lidarr_integration._test_runtime_access()
    assert list(tmp_path.iterdir()) == []



def test_lidarr_gate_uses_three_second_quiet_period_and_one_second_polls():
    assert lidarr_integration._settle_settings(
        {
            "apit_lidarr_quiet_seconds": "2",
            "apit_lidarr_poll_interval_seconds": "10",
        }
    ) == (0.0, 3.0, 1.0, 900.0)



def test_quiet_gate_does_not_require_musicbrainz_ids(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"audio without MusicBrainz tags")
    clock = [0.0]
    snapshots = iter([(("track", 1),)] * 5)
    monkeypatch.setattr(lidarr_integration, "_album_file_snapshot", lambda folder: next(snapshots))

    def fake_sleep(seconds):
        clock[0] += seconds

    lidarr_integration._wait_for_album_quiet_period(
        [track], album_folder=tmp_path, start_delay=0, quiet_seconds=3,
        poll_interval=1, timeout=10, monotonic=lambda: clock[0],
        sleep=fake_sleep, output_fn=lambda message: None,
    )
    assert clock[0] == 3



def test_quiet_gate_uses_file_stability_only(monkeypatch, tmp_path):
    tracks = [tmp_path / "01.flac", tmp_path / "02.flac"]
    for path in tracks:
        path.write_bytes(b"not tagged")
    snapshots = iter([(("one", 1), ("two", 1))] * 5)
    monkeypatch.setattr(lidarr_integration, "_album_file_snapshot", lambda folder: next(snapshots))
    clock = [0.0]
    lidarr_integration._wait_for_album_quiet_period(
        tracks, album_folder=tmp_path, start_delay=0, quiet_seconds=3,
        poll_interval=1, timeout=10, monotonic=lambda: clock[0],
        sleep=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
        output_fn=lambda message: None,
    )
    assert clock[0] == 3



def test_process_imported_album_uses_the_shared_review_engine(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.m4a"
    track.touch()
    calls = []

    monkeypatch.setattr(
        lidarr_integration,
        "_wait_for_album_quiet_period",
        lambda paths, **kwargs: calls.append(("wait", paths, kwargs)),
    )
    monkeypatch.setattr(
        lidarr_integration,
        "review_album",
        lambda folder, **kwargs: (
            calls.append(("review", folder, kwargs)) or
            (None, CommandResult.NEEDS_REVIEW)
        ),
    )

    result = lidarr_integration.process_imported_album(
        [track],
        interactive=True,
        select_candidate_fn=lambda candidates: 1,
        output_fn=lambda message: None,
    )

    assert result is CommandResult.NEEDS_REVIEW
    assert calls[0][0] == "wait"
    assert calls[1][0] == "review"
    assert calls[1][2]["interactive"] is True



def test_process_imported_album_uses_file_stability_only(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"audio with no MusicBrainz IDs")
    calls = []

    monkeypatch.setattr(
        lidarr_integration,
        "_wait_for_album_quiet_period",
        lambda paths, **kwargs: calls.append(("quiet", tuple(paths), kwargs["quiet_seconds"])),
    )
    monkeypatch.setattr(
        lidarr_integration,
        "review_album",
        lambda folder, **kwargs: (
            calls.append(("review", folder, kwargs)) or
            (None, CommandResult.SUCCESS)
        ),
    )

    result = lidarr_integration.process_imported_album(
        [track], output_fn=lambda message: None
    )

    assert result is CommandResult.SUCCESS
    assert calls[0] == ("quiet", (track,), 3.0)
    assert calls[1][0] == "review"


def test_process_imported_album_marks_readiness_after_quiet_gate(monkeypatch, tmp_path):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"audio")
    calls = []

    monkeypatch.setattr(
        lidarr_integration,
        "_wait_for_album_quiet_period",
        lambda paths, **kwargs: calls.append("quiet"),
    )
    monkeypatch.setattr(
        lidarr_integration,
        "review_album",
        lambda folder, **kwargs: (None, CommandResult.SUCCESS),
    )

    result = lidarr_integration.process_imported_album(
        [track],
        output_fn=lambda message: None,
        ready_callback=lambda: calls.append("ready"),
    )

    assert result is CommandResult.SUCCESS
    assert calls == ["quiet", "ready"]


def test_process_imported_album_never_repeats_a_completed_quiet_gate(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"audio")
    output = []

    def unexpected_quiet_wait(*args, **kwargs):
        raise AssertionError("completed quiet gate must not run again")

    monkeypatch.setattr(
        lidarr_integration, "_wait_for_album_quiet_period", unexpected_quiet_wait
    )
    monkeypatch.setattr(
        lidarr_integration,
        "review_album",
        lambda folder, **kwargs: (None, CommandResult.SUCCESS),
    )

    result = lidarr_integration.process_imported_album(
        [track],
        skip_quiet_period=True,
        output_fn=output.append,
    )

    assert result is CommandResult.SUCCESS
    assert any("will not be repeated" in line for line in output)

def test_track_tag_snapshot_accepts_multiple_musicbrainz_fields(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import mutagen

    track = tmp_path / "01 - One.flac"
    track.touch()
    tags = {
        "musicbrainz_trackid": ["track-id"],
        "musicbrainz_albumid": ["album-id"],
        "musicbrainz_artistid": ["artist-id"],
        "musicbrainz_releasegroupid": ["release-group-id"],
    }
    monkeypatch.setattr(
        mutagen, "File", lambda path, easy=False: SimpleNamespace(tags=tags)
    )

    snapshot = lidarr_integration._track_tag_snapshot(track)

    assert len(snapshot) == 4
    assert {key for key, _value in snapshot} == set(tags)


def test_album_snapshot_detects_embedded_tag_changes_without_mtime_change(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"same file bytes")
    signatures = iter([
        (("title", ("text", ("Old title",))),),
        (("title", ("text", ("New title",))),),
    ])
    monkeypatch.setattr(
        lidarr_integration, "_track_tag_snapshot", lambda path: next(signatures)
    )

    before = lidarr_integration._album_file_snapshot(tmp_path)
    after = lidarr_integration._album_file_snapshot(tmp_path)

    assert before[0][:4] == after[0][:4]
    assert before != after


def test_track_tag_snapshot_does_not_require_musicbrainz_fields(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import mutagen

    track = tmp_path / "01 - One.flac"
    track.touch()
    monkeypatch.setattr(
        mutagen,
        "File",
        lambda path, easy=False: SimpleNamespace(
            tags={"title": ["Track title"], "artist": ["Artist"]}
        ),
    )

    snapshot = lidarr_integration._track_tag_snapshot(track)

    assert {key for key, _value in snapshot} == {"title", "artist"}

def test_quiet_timer_restarts_when_embedded_track_tags_change(
    monkeypatch, tmp_path
):
    track = tmp_path / "01 - One.flac"
    track.write_bytes(b"unchanged audio file")
    old_tags = (("title", ("text", ("Old title",))),)
    new_tags = (("title", ("text", ("New title",))),)
    snapshots = iter([
        (("track", old_tags),),
        (("track", old_tags),),
        (("track", new_tags),),
        (("track", new_tags),),
        (("track", new_tags),),
        (("track", new_tags),),
        (("track", new_tags),),
    ])
    monkeypatch.setattr(
        lidarr_integration, "_album_file_snapshot", lambda folder: next(snapshots)
    )
    clock = [0.0]
    lidarr_integration._wait_for_album_quiet_period(
        [track],
        album_folder=tmp_path,
        start_delay=0,
        quiet_seconds=3,
        poll_interval=1,
        timeout=10,
        monotonic=lambda: clock[0],
        sleep=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
        output_fn=lambda message: None,
    )

    assert clock[0] == 5






def test_album_musicbrainz_status_requires_a_tag_in_every_track(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import sys

    first = tmp_path / "01.flac"
    second = tmp_path / "02.flac"
    first.touch()
    second.touch()
    audio = {
        str(first): SimpleNamespace(
            tags={"TITLE": ["One"], "MUSICBRAINZ_TRACKID": ["id-1"]}
        ),
        str(second): SimpleNamespace(tags={"TITLE": ["Two"]}),
    }
    monkeypatch.setitem(
        sys.modules, "mutagen",
        SimpleNamespace(File=lambda path, easy=False: audio[str(path)]),
    )

    missing, unreadable = lidarr_integration._album_musicbrainz_tag_status(
        [first, second]
    )

    assert missing == ("02.flac",)
    assert unreadable == ()


def test_album_musicbrainz_status_accepts_different_musicbrainz_fields_per_track(
    monkeypatch, tmp_path
):
    from types import SimpleNamespace
    import sys

    first = tmp_path / "01.flac"
    second = tmp_path / "02.flac"
    first.touch()
    second.touch()
    audio = {
        str(first): SimpleNamespace(tags={"MUSICBRAINZ_TRACKID": ["id-1"]}),
        str(second): SimpleNamespace(tags={"MUSICBRAINZ_ALBUMID": ["id-2"]}),
    }
    monkeypatch.setitem(
        sys.modules, "mutagen",
        SimpleNamespace(File=lambda path, easy=False: audio[str(path)]),
    )

    missing, unreadable = lidarr_integration._album_musicbrainz_tag_status(
        [first, second]
    )

    assert missing == ()
    assert unreadable == ()


def test_album_musicbrainz_status_reports_unreadable_tracks(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import sys

    readable = tmp_path / "01.flac"
    unreadable = tmp_path / "02.flac"
    readable.touch()
    unreadable.touch()
    audio = {
        str(readable): SimpleNamespace(tags={"MUSICBRAINZ_ARTISTID": ["id-1"]}),
        str(unreadable): None,
    }
    monkeypatch.setitem(
        sys.modules, "mutagen",
        SimpleNamespace(File=lambda path, easy=False: audio[str(path)]),
    )

    missing, unreadable_names = lidarr_integration._album_musicbrainz_tag_status(
        [readable, unreadable]
    )

    assert missing == ()
    assert unreadable_names == ("02.flac",)


def test_album_musicbrainz_status_reports_no_tags_without_requiring_any_fields(
    monkeypatch, tmp_path
):
    from types import SimpleNamespace
    import sys

    tracks = [tmp_path / "01.flac", tmp_path / "02.flac"]
    audio = {
        str(path): SimpleNamespace(tags={"TITLE": ["Track"], "ARTIST": ["Artist"]})
        for path in tracks
    }
    monkeypatch.setitem(
        sys.modules, "mutagen",
        SimpleNamespace(File=lambda path, easy=False: audio[str(path)]),
    )

    missing, unreadable = lidarr_integration._album_musicbrainz_tag_status(tracks)

    assert missing == ("01.flac", "02.flac")
    assert unreadable == ()


def test_process_imported_album_cancels_when_some_tracks_lack_musicbrainz(
    monkeypatch, tmp_path
):
    track = tmp_path / "01.flac"
    track.touch()
    reviewed = []
    monkeypatch.setattr(
        lidarr_integration, "_wait_for_album_quiet_period", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        lidarr_integration, "_album_musicbrainz_tag_status",
        lambda paths: (("02.flac",), ()),
    )
    monkeypatch.setattr(
        lidarr_integration, "review_album",
        lambda *args, **kwargs: reviewed.append(True),
    )

    try:
        lidarr_integration.process_imported_album(
            [track],
            interactive=True,
            output_fn=lambda message: None,
            confirm_missing_musicbrainz_fn=lambda message: False,
        )
    except InterruptedError as error:
        assert "some tracks" in str(error)
    else:
        raise AssertionError("Expected declining the prompt to cancel processing")
    assert reviewed == []


def test_process_imported_album_continues_when_user_accepts_missing_musicbrainz(
    monkeypatch, tmp_path
):
    track = tmp_path / "01.flac"
    track.touch()
    prompts = []
    logs = []
    monkeypatch.setattr(
        lidarr_integration, "_wait_for_album_quiet_period", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        lidarr_integration, "_album_musicbrainz_tag_status",
        lambda paths: (("02.flac",), ()),
    )
    monkeypatch.setattr(
        lidarr_integration, "review_album",
        lambda folder, **kwargs: (None, CommandResult.SUCCESS),
    )

    result = lidarr_integration.process_imported_album(
        [track],
        interactive=True,
        output_fn=logs.append,
        confirm_missing_musicbrainz_fn=lambda message: (
            prompts.append(message) or True
        ),
    )

    assert result is CommandResult.SUCCESS
    assert len(prompts) == 1
    assert "02.flac" in prompts[0]
    assert any("02.flac" in line for line in logs)


def test_process_imported_album_skips_prompt_when_all_tracks_have_musicbrainz(
    monkeypatch, tmp_path
):
    track = tmp_path / "01.flac"
    track.touch()
    prompts = []
    monkeypatch.setattr(
        lidarr_integration, "_wait_for_album_quiet_period", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        lidarr_integration, "_album_musicbrainz_tag_status",
        lambda paths: ((), ()),
    )
    monkeypatch.setattr(
        lidarr_integration, "review_album",
        lambda folder, **kwargs: (None, CommandResult.SUCCESS),
    )

    result = lidarr_integration.process_imported_album(
        [track],
        interactive=True,
        output_fn=lambda message: None,
        confirm_missing_musicbrainz_fn=lambda message: (
            prompts.append(message) or True
        ),
    )

    assert result is CommandResult.SUCCESS
    assert prompts == []
