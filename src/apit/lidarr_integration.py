"""Lidarr post-import adapter for Apit - Nova Tagger."""

from __future__ import annotations

from collections.abc import Mapping
import os
from pathlib import Path
import sys
import tempfile
import time

from apit.command_result import CommandResult
from apit.commands.review import review_album
from apit.store.processing_state import ProcessingStateStore


DEFAULT_START_DELAY_SECONDS = 60.0
DEFAULT_STABLE_SECONDS = 30.0
DEFAULT_POLL_INTERVAL_SECONDS = 5.0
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
    """Return file identity, size and timestamps used to detect ongoing tag writes."""
    snapshot = []
    for path in paths:
        stat = path.stat()
        snapshot.append(
            (str(path.resolve()), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        )
    return tuple(sorted(snapshot))


def _wait_for_tracks_to_settle(
    paths: list[Path],
    *,
    start_delay: float = DEFAULT_START_DELAY_SECONDS,
    stable_seconds: float = DEFAULT_STABLE_SECONDS,
    poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
    timeout: float = DEFAULT_STABILITY_TIMEOUT_SECONDS,
    monotonic=time.monotonic,
    sleep=time.sleep,
    output_fn=print,
) -> None:
    """Wait through a grace period, then require every imported track to stay unchanged."""
    if start_delay < 0 or stable_seconds <= 0 or poll_interval <= 0 or timeout <= 0:
        raise ValueError(
            "Lidarr settle timing values must be positive (delay may be zero)."
        )
    deadline = monotonic() + timeout
    output_fn(
        f"Waiting {start_delay:g}s after Lidarr import before checking for metadata writes..."
    )
    sleep(min(start_delay, max(0.0, deadline - monotonic())))
    if monotonic() >= deadline:
        raise TimeoutError("Timed out during the initial Lidarr metadata-settle delay.")

    previous = _track_snapshot(paths)
    stable_since = monotonic()
    output_fn(
        f"Checking {len(paths)} imported track(s) for {stable_seconds:g}s of uninterrupted file stability..."
    )
    while True:
        now = monotonic()
        if now - stable_since >= stable_seconds:
            output_fn("Imported tracks are stable; Nova Tag processing may begin.")
            return
        remaining = deadline - now
        if remaining <= 0:
            raise TimeoutError(
                f"Imported tracks did not remain stable for {stable_seconds:g}s "
                f"within the {timeout:g}s timeout. No metadata changes were made by Nova Tag."
            )
        sleep(min(poll_interval, remaining))
        current = _track_snapshot(paths)
        now = monotonic()
        if current != previous:
            previous = current
            stable_since = now
            output_fn("Lidarr track files changed; restarting the stability timer.")


def _settle_settings(environment: dict[str, str]) -> tuple[float, float, float, float]:
    names_and_defaults = (
        ("apit_lidarr_start_delay_seconds", DEFAULT_START_DELAY_SECONDS),
        ("apit_lidarr_stable_seconds", DEFAULT_STABLE_SECONDS),
        ("apit_lidarr_poll_interval_seconds", DEFAULT_POLL_INTERVAL_SECONDS),
        ("apit_lidarr_stability_timeout_seconds", DEFAULT_STABILITY_TIMEOUT_SECONDS),
    )
    values = []
    for name, default in names_and_defaults:
        try:
            value = float(environment.get(name, default))
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid numeric Lidarr setting {name}.") from error
        values.append(value)
    if values[0] < 0 or any(value <= 0 for value in values[1:]):
        raise ValueError(
            "Lidarr settle settings must be positive; start delay may be zero."
        )
    return (values[0], values[1], values[2], values[3])


def _test_runtime_access() -> None:
    from apit.store.dependencies import app_data_directory

    directory = app_data_directory()
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="lidarr-write-test-", dir=directory, delete=True
    ):
        pass


def main(environment: dict[str, str] | None = None) -> int:
    """Run after Lidarr's album import, waiting for its tag writes to settle first."""
    source_environment = os.environ if environment is None else environment
    environment = _normalise_environment(source_environment)
    event = environment.get("lidarr_eventtype", "").casefold()
    if event == "test":
        try:
            _test_runtime_access()
        except OSError as error:
            print(
                f"Nova Tagger runtime directory is not writable: {error}",
                file=sys.stderr,
            )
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
        _wait_for_tracks_to_settle(
            tracks,
            start_delay=start_delay,
            stable_seconds=stable_seconds,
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
