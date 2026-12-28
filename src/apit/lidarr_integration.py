"""Lidarr post-import adapter for Apit - Nova Tagger."""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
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


def _tag_value_signature(value):
    """Return a stable, lightweight representation of a Mutagen tag value."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bytes):
        return ("bytes", hashlib.sha256(value).hexdigest(), len(value))
    if isinstance(value, (list, tuple)):
        return tuple(_tag_value_signature(item) for item in value)
    if hasattr(value, "text"):
        return ("text", _tag_value_signature(value.text))
    if hasattr(value, "data"):
        return ("data", _tag_value_signature(value.data))
    return str(value)


def _track_tag_snapshot(path: Path) -> tuple:
    """Read the actual embedded track tags without requiring any specific tag."""
    from mutagen import File as MutagenFile

    audio = MutagenFile(path, easy=False)
    if audio is None:
        return ("unreadable-audio-metadata",)
    tags = getattr(audio, "tags", None)
    if not tags:
        return ()
    ignored_artwork_keys = {
        "apic",
        "pic",
        "covr",
        "metadata_block_picture",
    }
    values = []
    for key, value in tags.items():
        tag_key = str(key).casefold()
        if tag_key.split(":", 1)[0] in ignored_artwork_keys:
            continue
        values.append((str(key), _tag_value_signature(value)))
    return tuple(sorted(values, key=lambda item: item[0].casefold()))


def _album_musicbrainz_tag_status(
    paths: list[Path] | tuple[Path, ...],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return tracks missing any MusicBrainz field and tracks we cannot inspect.

    No particular MusicBrainz field is required. Each audio file passes when
    its embedded tag map contains at least one key whose name includes
    "musicbrainz", regardless of the identifier type or value.
    """
    from mutagen import File as MutagenFile

    missing = []
    unreadable = []
    for path in paths:
        path = Path(path)
        try:
            audio = MutagenFile(path, easy=False)
        except Exception:
            unreadable.append(path.name)
            continue
        if audio is None:
            unreadable.append(path.name)
            continue
        tags = getattr(audio, "tags", None)
        has_musicbrainz = bool(
            tags and any("musicbrainz" in str(key).casefold() for key in tags)
        )
        if not has_musicbrainz:
            missing.append(path.name)
    return tuple(missing), tuple(unreadable)


def _album_file_snapshot(folder: Path) -> tuple:
    """Snapshot file changes and actual embedded metadata for every audio track."""
    snapshot = []
    audio_extensions = {".mp3", ".m4a", ".flac"}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            stat = path.stat()
            entry = [
                str(path.resolve()),
                stat.st_size,
                stat.st_mtime_ns,
                stat.st_ctime_ns,
            ]
            if path.suffix.casefold() in audio_extensions:
                try:
                    entry.append(_track_tag_snapshot(path))
                except Exception as error:
                    # A file may be temporarily unreadable while Lidarr is writing it.
                    # Its filesystem signature still participates in the quiet check.
                    entry.append(
                        ("metadata-read-error", type(error).__name__, str(error))
                    )
            snapshot.append(tuple(entry))
    if not snapshot:
        raise ValueError(f"No files were found in the imported album folder: {folder}")
    return tuple(snapshot)


def _wait_for_album_quiet_period(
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
    cancel_event=None,
) -> None:
    """Wait until album files and embedded track tags stop changing."""
    if start_delay < 0 or quiet_seconds <= 0 or poll_interval <= 0 or timeout <= 0:
        raise ValueError("Lidarr quiet-period timing values must be positive (delay may be zero).")
    deadline = monotonic() + timeout
    output_fn("Checking embedded track metadata and album files for changes...")
    sleep(min(start_delay, max(0.0, deadline - monotonic())))
    folder = album_folder or paths[0].parent
    previous_snapshot = None
    quiet_since = None
    while monotonic() < deadline:
        if cancel_event is not None and cancel_event.is_set():
            raise InterruptedError("Album processing was cancelled before tagging began.")
        snapshot = _album_file_snapshot(folder)
        now = monotonic()
        if previous_snapshot is None:
            previous_snapshot = snapshot
            quiet_since = now
            for entry in snapshot:
                if len(entry) > 4 and (
                    entry[4] == ("unreadable-audio-metadata",)
                    or (
                        isinstance(entry[4], tuple)
                        and entry[4]
                        and entry[4][0] == "metadata-read-error"
                    )
                ):
                    output_fn(
                        f"Could not inspect embedded tags in {Path(entry[0]).name}; "
                        "file size and timestamps will still be monitored."
                    )
            output_fn(
                f"Monitoring every track’s embedded metadata and album files; processing will begin after "
                f"{quiet_seconds:g} uninterrupted seconds."
            )
        elif snapshot != previous_snapshot:
            previous_snapshot = snapshot
            quiet_since = now
            output_fn(
                "Track metadata or album files changed; restarting the "
                f"{quiet_seconds:g}-second quiet period."
            )
        elif quiet_since is not None and now - quiet_since >= quiet_seconds:
            final_snapshot = _album_file_snapshot(folder)
            if final_snapshot == previous_snapshot:
                output_fn(
                    f"No track metadata or album files changed for {quiet_seconds:g} seconds; "
                    "Nova Tag processing may begin."
                )
                return
            previous_snapshot = final_snapshot
            quiet_since = now
        remaining = deadline - monotonic()
        if remaining <= 0:
            break
        sleep(min(poll_interval, remaining))
    raise TimeoutError(
        f"Album files did not remain unchanged for {quiet_seconds:g} seconds "
        f"within the {timeout:g}-second readiness window. No Nova Tag metadata changes were made."
    )

def _settle_settings(environment: dict[str, str]) -> tuple[float, float, float, float]:
    """Keep the album-wide 3-second quiet period fixed."""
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
    cancel_event=None,
    skip_quiet_period: bool = False,
    ready_callback=None,
    confirm_missing_musicbrainz_fn=None,
    conversion_quality: str = "alac",
):
    """Run the album quiet-period gate and shared review engine for an API import."""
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
    if skip_quiet_period:
        output_fn(
            "The three-second album quiet check already passed for this Lidarr import; "
            "it will not be repeated."
        )
    else:
        start_delay, quiet_seconds, poll_interval, timeout = _settle_settings({})
        _wait_for_album_quiet_period(
            paths,
            start_delay=start_delay,
            quiet_seconds=quiet_seconds,
            album_folder=folder,
            poll_interval=poll_interval,
            timeout=timeout,
            output_fn=output_fn,
            cancel_event=cancel_event,
        )
        if ready_callback is not None:
            ready_callback()
    if interactive and confirm_missing_musicbrainz_fn is not None:
        # Inspect every supported audio file in the album folder, not only the
        # subset of paths reported by an individual Lidarr import event.
        audio_extensions = {".mp3", ".m4a", ".flac"}
        album_audio_paths = sorted(
            path
            for path in folder.rglob("*")
            if path.is_file() and path.suffix.casefold() in audio_extensions
        )
        missing_tracks, unreadable_tracks = _album_musicbrainz_tag_status(
            album_audio_paths
        )
        if missing_tracks or unreadable_tracks:
            output_fn(
                "MusicBrainz tag verification: "
                f"{len(missing_tracks)} track(s) have no MusicBrainz fields."
            )
            if missing_tracks:
                output_fn(
                    "Tracks with no MusicBrainz fields: "
                    + ", ".join(missing_tracks)
                )
            if unreadable_tracks:
                output_fn(
                    "Tracks whose embedded tags could not be inspected: "
                    + ", ".join(unreadable_tracks)
                )
            message = (
                "MusicBrainz tags were not found in every audio file in this album. "
                "Ideally, every track should contain at least one MusicBrainz tag. "
                "The GUI log lists files with missing or unreadable tags. "
                "Do you want to continue with Apple Music processing?"
            )
            if missing_tracks:
                message += "\n\nNo MusicBrainz fields found:\n" + "\n".join(
                    missing_tracks
                )
            if unreadable_tracks:
                message += "\n\nCould not inspect:\n" + "\n".join(
                    unreadable_tracks
                )
            if not confirm_missing_musicbrainz_fn(message):
                raise InterruptedError(
                    "Processing was cancelled because some tracks have missing or "
                    "unreadable MusicBrainz tags."
                )
            output_fn(
                "User confirmed continuing despite missing or unreadable "
                "MusicBrainz tags."
            )
    _selected, result = review_album(
        folder,
        interactive=interactive,
        state_store=ProcessingStateStore(),
        output_fn=output_fn,
        select_candidate_fn=select_candidate_fn,
        progress_fn=progress_fn,
        cancel_event=cancel_event,
        conversion_quality=conversion_quality,
    )
    return result


def main(environment: dict[str, str] | None = None) -> int:
    """Run after Lidarr's album import, waiting for the album-wide quiet period."""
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
        _wait_for_album_quiet_period(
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
