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
from mutagen import File as MutagenFile


DEFAULT_START_DELAY_SECONDS = 0.0
DEFAULT_POST_TAG_QUIET_SECONDS = 3.0
DEFAULT_POLL_INTERVAL_SECONDS = 1.0
DEFAULT_STABILITY_TIMEOUT_SECONDS = 900.0
DEFAULT_MUSICBRAINZ_TAG_TIMEOUT_SECONDS = 120.0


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


def _musicbrainz_field_name(value: object) -> str:
    """Normalise FLAC, ID3 and MP4 MusicBrainz field names."""
    name = str(value).strip().casefold()
    for prefix in ("----:com.apple.itunes:", "txxx:"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    return "".join(character for character in name if character.isalnum())


def _tag_text_values(value: object) -> tuple[str, ...]:
    """Extract non-empty text from Mutagen FLAC, ID3 and MP4 tag values."""
    if hasattr(value, "text"):
        value = value.text
    if isinstance(value, (str, bytes, bytearray)):
        values = [value]
    elif isinstance(value, (list, tuple)):
        values = list(value)
    else:
        values = [value]
    result = []
    for item in values:
        if hasattr(item, "decode") and not isinstance(item, str):
            try:
                item = item.decode("utf-8", errors="replace")
            except TypeError:
                item = str(item)
        elif not isinstance(item, str):
            item = str(item)
        text = item.strip().strip(chr(0))
        if text:
            result.append(text)
    return tuple(result)


def _musicbrainz_ids_present(path: Path) -> bool:
    """Require album/release and track/release-track IDs on one audio file."""
    audio = MutagenFile(path, easy=False)
    tags = getattr(audio, "tags", None) if audio is not None else None
    if not tags:
        return False

    album_ids: list[str] = []
    track_ids: list[str] = []
    for key, value in tags.items():
        field = _musicbrainz_field_name(key)
        # ID3 TXXX frames expose their description separately from their key.
        description = getattr(value, "desc", None)
        if description:
            field = _musicbrainz_field_name(description)
        values = _tag_text_values(value)
        if field in {"musicbrainzalbumid", "musicbrainzreleaseid"}:
            album_ids.extend(values)
        elif field in {"musicbrainztrackid", "musicbrainzreleasetrackid"}:
            track_ids.extend(values)

    return bool(album_ids and track_ids)


def _missing_musicbrainz_tracks(
    paths: list[Path] | tuple[Path, ...],
) -> tuple[Path, ...]:
    """Return tracks lacking either a MusicBrainz album/release ID or track ID."""
    missing = []
    for path in paths:
        try:
            if not _musicbrainz_ids_present(Path(path)):
                missing.append(Path(path))
        except Exception:
            # An unreadable tag container is not evidence that required IDs exist.
            missing.append(Path(path))
    return tuple(missing)


def _wait_for_musicbrainz_tags(
    paths: list[Path] | tuple[Path, ...],
    *,
    timeout: float = DEFAULT_MUSICBRAINZ_TAG_TIMEOUT_SECONDS,
    poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    monotonic=time.monotonic,
    sleep=time.sleep,
    output_fn=print,
    cancel_event=None,
) -> None:
    """Wait a bounded time for Lidarr IDs, then report exactly which tracks are missing."""
    if timeout <= 0 or poll_interval <= 0:
        raise ValueError("MusicBrainz readiness timeout and poll interval must be positive.")
    deadline = monotonic() + timeout
    output_fn("Checking every imported track for MusicBrainz album/release and track IDs...")
    last_report = None
    last_report_at = None
    while True:
        if cancel_event is not None and cancel_event.is_set():
            raise InterruptedError(
                "Album processing was cancelled during MusicBrainz readiness checking."
            )
        missing = _missing_musicbrainz_tracks(paths)
        if not missing:
            output_fn("MusicBrainz album/release and track IDs are present on every imported track.")
            return
        now = monotonic()
        remaining = deadline - now
        if remaining <= 0:
            names = ", ".join(path.name for path in missing)
            raise TimeoutError(
                "MusicBrainz readiness timed out after "
                f"{timeout:g} seconds. Missing album/release or track IDs: {names}. "
                "No album files were changed."
            )
        report = tuple(path.name for path in missing)
        if (
            report != last_report
            or last_report_at is None
            or now - last_report_at >= 10
        ):
            output_fn(
                f"Waiting for MusicBrainz IDs on {len(missing)} track(s) "
                f"(readiness timeout in {remaining:.0f}s): " + ", ".join(report)
            )
            last_report = report
            last_report_at = now
        sleep(min(poll_interval, remaining))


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
    """Wait until every album file has remained unchanged for the quiet period."""
    if start_delay < 0 or quiet_seconds <= 0 or poll_interval <= 0 or timeout <= 0:
        raise ValueError("Lidarr quiet-period timing values must be positive (delay may be zero).")
    deadline = monotonic() + timeout
    output_fn("Waiting for the imported album files to settle before processing...")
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
            output_fn(
                f"Monitoring all album files for changes; processing will begin after "
                f"{quiet_seconds:g} uninterrupted seconds."
            )
        elif snapshot != previous_snapshot:
            previous_snapshot = snapshot
            quiet_since = now
            output_fn(
                "Album files changed; restarting the "
                f"{quiet_seconds:g}-second quiet period."
            )
        elif quiet_since is not None and now - quiet_since >= quiet_seconds:
            final_snapshot = _album_file_snapshot(folder)
            if final_snapshot == previous_snapshot:
                output_fn(
                    f"No album files changed for {quiet_seconds:g} seconds; "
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
    _wait_for_musicbrainz_tags(
        paths,
        timeout=DEFAULT_MUSICBRAINZ_TAG_TIMEOUT_SECONDS,
        poll_interval=DEFAULT_POLL_INTERVAL_SECONDS,
        output_fn=output_fn,
        cancel_event=cancel_event,
    )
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
    _selected, result = review_album(
        folder,
        interactive=interactive,
        state_store=ProcessingStateStore(),
        output_fn=output_fn,
        select_candidate_fn=select_candidate_fn,
        progress_fn=progress_fn,
        cancel_event=cancel_event,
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
        _wait_for_musicbrainz_tags(
            tracks,
            timeout=DEFAULT_MUSICBRAINZ_TAG_TIMEOUT_SECONDS,
            poll_interval=poll_interval,
            output_fn=print,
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
