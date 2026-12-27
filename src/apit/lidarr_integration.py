"""Lidarr post-import adapter for Apit - Nova Tagger."""

from __future__ import annotations

from collections.abc import Mapping
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback

from apit.command_result import CommandResult
from apit.commands.review import review_album
from apit.store.processing_state import ProcessingStateStore


DEFAULT_START_DELAY_SECONDS = 0.0
DEFAULT_POST_TAG_QUIET_SECONDS = 3.0
DEFAULT_POLL_INTERVAL_SECONDS = 1.0
DEFAULT_STABILITY_TIMEOUT_SECONDS = 900.0


def _normalise_environment(environment: Mapping[str, str]) -> dict[str, str]:
    """Make environment lookup case-insensitive, including copied Windows environments."""
    return {key.casefold(): value for key, value in environment.items()}


def _track_paths_from_event(environment: dict[str, str]) -> list[Path]:
    raw_paths = environment.get("lidarr_addedtrackpaths", "")
    paths = [Path(value.strip()) for value in raw_paths.split("|") if value.strip()]
    if not paths:
        raise ValueError("Lidarr did not provide any imported track paths.")
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise ValueError(
            "Lidarr supplied track paths that do not exist: "
            + ", ".join(str(path) for path in missing)
        )
    supported = {".mp3", ".m4a", ".flac"}
    if any(path.suffix.casefold() not in supported for path in paths):
        raise ValueError("Lidarr supplied a track with an unsupported audio extension.")
    return paths


def _album_folder_from_event(environment: dict[str, str]) -> Path:
    paths = _track_paths_from_event(environment)
    parents = {path.parent.resolve() for path in paths}
    if len(parents) != 1:
        raise ValueError(
            "Imported tracks are in more than one folder. Refusing to guess the album folder."
        )
    return next(iter(parents))


def _track_snapshot(paths: list[Path]) -> tuple[tuple[str, int, int, int], ...]:
    """Return file identity, size and timestamps used to detect ongoing album writes."""
    snapshot = []
    for path in paths:
        stat = path.stat()
        snapshot.append(
            (str(path.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        )
    return tuple(sorted(snapshot))


def _album_file_snapshot(folder: Path) -> tuple[tuple[str, int, int, int], ...]:
    """Snapshot every regular file in the album folder, including nested disc folders."""
    snapshot = []
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            stat = path.stat()
            snapshot.append(
                (str(path.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
            )
    if not snapshot:
        raise ValueError(f"No files were found in the imported album folder: {folder}")
    return tuple(snapshot)


def _musicbrainz_tag_status(paths: list[Path]) -> tuple[bool, list[str]]:
    """Require MusicBrainz album and track identifiers on every imported audio file."""
    from mutagen import File as MutagenFile

    missing = []
    for path in paths:
        audio = MutagenFile(path)
        tags = audio.tags if audio is not None else None
        keys = {str(key).casefold().replace("_", " ").replace("-", " ") for key in (tags or {})}
        has_album_id = any(
            "musicbrainz album id" in key or "musicbrainz release id" in key
            for key in keys
        )
        has_track_id = any("musicbrainz track id" in key for key in keys)
        if not (has_album_id and has_track_id):
            missing.append(path.name)
    return not missing, missing


def _wait_for_musicbrainz_tags(
    paths: list[Path],
    *,
    album_folder: Path | None = None,
    start_delay: float = DEFAULT_START_DELAY_SECONDS,
    quiet_seconds: float = DEFAULT_POST_TAG_QUIET_SECONDS,
    poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    timeout: float = DEFAULT_STABILITY_TIMEOUT_SECONDS,
    monotonic=time.monotonic,
    sleep=time.sleep,
    output_fn=print,
) -> None:
    """Wait for MusicBrainz IDs on every track, then require 3 quiet seconds."""
    if start_delay < 0 or quiet_seconds <= 0 or poll_interval <= 0 or timeout <= 0:
        raise ValueError("Lidarr tag-wait timing values must be positive (delay may be zero).")
    deadline = monotonic() + timeout
    output_fn("Waiting for Lidarr to apply MusicBrainz metadata to every imported audio file...")
    sleep(min(start_delay, max(0.0, deadline - monotonic())))
    tags_ready = False
    previous_snapshot = None
    quiet_since = None
    while monotonic() < deadline:
        all_tagged, missing = _musicbrainz_tag_status(paths)
        if not all_tagged:
            tags_ready = False
            previous_snapshot = None
            quiet_since = None
            if int(monotonic()) % 5 == 0:
                output_fn(
                    f"Waiting for MusicBrainz tags on {len(missing)} track(s): "
                    + ", ".join(missing[:8])
                )
        else:
            folder = album_folder or paths[0].parent
            snapshot = _album_file_snapshot(folder)
            now = monotonic()
            if not tags_ready:
                tags_ready = True
                previous_snapshot = snapshot
                quiet_since = now
                output_fn(
                    f"MusicBrainz album and track IDs are present on all {len(paths)} imported tracks. "
                    f"Checking for further changes for {quiet_seconds:g} seconds."
                )
            elif snapshot != previous_snapshot:
                previous_snapshot = snapshot
                quiet_since = now
                output_fn("Album files changed after MusicBrainz tagging; restarting the 3-second quiet period.")
            elif quiet_since is not None and now - quiet_since >= quiet_seconds:
                still_tagged, _still_missing = _musicbrainz_tag_status(paths)
                final_snapshot = _album_file_snapshot(folder)
                if still_tagged and final_snapshot == previous_snapshot:
                    output_fn(
                        "MusicBrainz tags verified on every track and no album files changed "
                        f"for {quiet_seconds:g} seconds; Nova Tag processing may begin."
                    )
                    return
                if not still_tagged:
                    tags_ready = False
                    previous_snapshot = None
                    quiet_since = None
                    output_fn("MusicBrainz tags changed during final verification; waiting again.")
                else:
                    previous_snapshot = final_snapshot
                    quiet_since = now
        remaining = deadline - monotonic()
        if remaining <= 0:
            break
        sleep(min(poll_interval, remaining))
    raise TimeoutError(
        "MusicBrainz tags were not confirmed on every imported track, followed by "
        f"{quiet_seconds:g} seconds without album-file changes, within {timeout:g} seconds. "
        "No Nova Tag metadata changes were made."
    )

def _settle_settings(environment: dict[str, str]) -> tuple[float, float, float, float]:
    """Keep MusicBrainz tag verification and the 3-second quiet period fixed."""
    try:
        timeout = float(
            environment.get(
                "apit_lidarr_stability_timeout_seconds",
                DEFAULT_STABILITY_TIMEOUT_SECONDS,
            )
        )
    except (TypeError, ValueError) as error:
        raise ValueError("Invalid numeric Lidarr stability timeout.") from error
    if timeout <= 0:
        raise ValueError("Lidarr stability timeout must be positive.")
    return (
        DEFAULT_START_DELAY_SECONDS,
        DEFAULT_POST_TAG_QUIET_SECONDS,
        DEFAULT_POLL_INTERVAL_SECONDS,
        timeout,
    )


def _test_runtime_access() -> None:
    from apit.store.dependencies import app_data_directory

    directory = app_data_directory()
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="lidarr-write-test-", dir=directory, delete=True
    ):
        pass



def process_imported_album(
    track_paths: list[Path] | tuple[Path, ...],
    *,
    interactive: bool = True,
    select_candidate_fn=None,
    output_fn=print,
    progress_fn=None,
):
    """Run the standard tag-readiness gate and shared review engine for an API import."""
    paths = [Path(path) for path in track_paths]
    if not paths:
        raise ValueError("Lidarr did not provide any imported audio-file paths.")
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise ValueError(
            "Lidarr supplied track paths that do not exist: "
            + ", ".join(str(path) for path in missing)
        )
    parents = {path.parent.resolve() for path in paths}
    if len(parents) != 1:
        raise ValueError(
            "Imported tracks are in more than one folder. Refusing to guess the album folder."
        )
    folder = next(iter(parents))
    start_delay, quiet_seconds, poll_interval, timeout = _settle_settings({})
    _wait_for_musicbrainz_tags(
        paths,
        start_delay=start_delay,
        quiet_seconds=quiet_seconds,
        album_folder=folder,
        poll_interval=poll_interval,
        timeout=timeout,
        output_fn=output_fn,
    )
    _selected, result = review_album(
        folder,
        interactive=interactive,
        state_store=ProcessingStateStore(),
        output_fn=output_fn,
        select_candidate_fn=select_candidate_fn,
        progress_fn=progress_fn,
    )
    return result


def main(environment: dict[str, str] | None = None) -> int:
    """Run after Lidarr's album import, waiting for MusicBrainz tags and a quiet period."""
    source_environment = os.environ if environment is None else environment
    environment = _normalise_environment(source_environment)
    event = environment.get("lidarr_eventtype", "").casefold()
    if event == "test":
        from apit.store.dependencies import app_data_directory

        directory = app_data_directory()
        print(f"Starting Nova Tag Lidarr test; runtime directory: {directory}")
        try:
            _test_runtime_access()
        except Exception as error:
            print(
                f"Nova Tagger runtime access test failed "
                f"({type(error).__name__}): {error}",
                file=sys.stderr,
            )
            traceback.print_exc(file=sys.stderr)
            return 1
        print("Apit - Nova Tagger Lidarr script test succeeded.")
        return 0
    if event != "albumdownload":
        print(f"Ignoring unsupported Lidarr event: {event or 'not supplied'}")
        return 0
    try:
        tracks = _track_paths_from_event(environment)
        folder = _album_folder_from_event(environment)
        start_delay, stable_seconds, poll_interval, timeout = _settle_settings(
            environment
        )
        _wait_for_musicbrainz_tags(
            tracks,
            start_delay=start_delay,
            quiet_seconds=stable_seconds,
            album_folder=folder,
            poll_interval=poll_interval,
            timeout=timeout,
            output_fn=print,
        )
    except (OSError, TimeoutError, ValueError) as error:
        print(
            f"Nova Tagger could not safely start the imported album: {error}",
            file=sys.stderr,
        )
        return 1

    print(f"Lidarr imported album folder: {folder}")
    try:
        _selected, result = review_album(
            folder,
            interactive=False,
            state_store=ProcessingStateStore(),
            output_fn=print,
        )
    except Exception as error:
        print(
            f"Nova Tagger failed while processing the imported album: {error}",
            file=sys.stderr,
        )
        return 1
    if result is CommandResult.NEEDS_REVIEW:
        print(
            "This album needs a one-time manual edition approval. "
            "Open Nova Tagger standalone and process this same folder.",
            file=sys.stderr,
        )
        return 3
    return 0 if result is CommandResult.SUCCESS else 1


if __name__ == "__main__":
    raise SystemExit(main())
