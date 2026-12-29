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


def _wait_for_musicbrainz_tags_or_delay(
    paths: list[Path] | tuple[Path, ...],
    *,
    album_folder: Path | None = None,
    delay_seconds: float = 6.0,
    sleep=time.sleep,
    output_fn=print,
    cancel_event=None,
) -> None:
    """Proceed immediately when all tracks have MusicBrainz tags; otherwise wait once."""
    if delay_seconds < 0:
        raise ValueError("MusicBrainz fallback delay cannot be negative.")
    folder = album_folder or Path(paths[0]).parent
    audio_extensions = {".mp3", ".m4a", ".flac"}
    album_paths = sorted(
        path for path in folder.rglob("*")
        if path.is_file() and path.suffix.casefold() in audio_extensions
    )
    if not album_paths:
        raise ValueError(f"No audio tracks were found in the imported album folder: {folder}")
    missing, unreadable = _album_musicbrainz_tag_status(album_paths)
    if not missing and not unreadable:
        output_fn("MusicBrainz tag check passed for every track; starting Nova Tag immediately.")
        return
    if missing:
        output_fn("Tracks without MusicBrainz tags: " + ", ".join(missing))
    if unreadable:
        output_fn("Tracks whose tags could not be inspected: " + ", ".join(unreadable))
    output_fn(
        f"MusicBrainz tags are not yet present/readable on every track; "
        f"waiting {delay_seconds:g} seconds once before processing."
    )
    if cancel_event is not None and cancel_event.is_set():
        raise InterruptedError("Album processing was cancelled before the fallback wait.")
    sleep(delay_seconds)
    if cancel_event is not None and cancel_event.is_set():
        raise InterruptedError("Album processing was cancelled during the fallback wait.")
    output_fn("Six-second MusicBrainz fallback wait finished; continuing with Nova Tag.")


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
    """Run the MusicBrainz readiness check and shared review engine for a Lidarr import."""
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
    _wait_for_musicbrainz_tags_or_delay(
        paths,
        album_folder=folder,
        output_fn=output_fn,
        cancel_event=cancel_event,
    )
    if ready_callback is not None:
        ready_callback()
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
    """Run after Lidarr import, using the MusicBrainz-tag check and short fallback wait."""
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
        _wait_for_musicbrainz_tags_or_delay(
            tracks,
            album_folder=folder,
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
