# Nova Tag — Project Status

**Last updated:** 2026-12-29  
**Project state:** Core workflows implemented; automated suite green; real-world artist-credit acceptance confirmed; final portable release validation remains  
**Repository:** [gatune-dev/apple-music-tag](https://github.com/gatune-dev/apple-music-tag)  
**Active branch:** `feature/lidarr-integration`  
**Latest verified source/test commit:** `9e1e56b`  
**Latest user-reported automated test:** `455 passed in 4.29s`

This file is the single authoritative description of the current project. Superseded plans and snapshots belong under `docs/history/`; do not leave completed work listed as an active goal.

## Current features and status

| Area | Current status | Evidence / remaining work |
|---|---|---|
| Apple Music catalogue matching and tagging | Implemented and working | Real albums have been processed successfully; metadata is written and verified. |
| Artist-credit normalization | Implemented; real-world acceptance confirmed | The BRAVE album by JOYRYDE was successfully fixed. Roger Montgomery was added individually to both `ARTIST` and `ARTISTS` on tracks 7 and 15. |
| Static cover retrieval and embedding | Complete; user-confirmed | Retrieval, fallback handling and embedding have succeeded in real album processing. |
| Animated cover conversion | Complete; user-confirmed | Animated WebP conversion and playback work. Previous Windows validation covered 1024×1024, 391 frames at 30 fps; original MP4 is retained. |
| Manual desktop workflow | Implemented and operational | Album selection/review/processing, timestamped logs and copy-log actions are implemented. |
| Lidarr integration | Operational; user-confirmed | Event handling, file-settling/readiness checks, shared processing, queue/recovery handling and diagnostics are implemented. User has reported successful real-world operation. |
| Portable Windows packaging | Build foundation implemented; final acceptance pending | A consolidated release build and clean-folder/relocated-folder acceptance remain. |
| Release readiness | Not yet complete | Do not call this a stable release until the final portable acceptance and release preparation are complete. |

## Artist-credit policy — current expected behaviour

The policy is implemented and has passed both the automated suite and the user's BRAVE real-album test.

- A complete combined `ARTIST` display is preserved when it represents exactly the contributors already listed individually in `ARTISTS`.
- No contributor may be hidden: if a title credit identifies an artist missing from the tags, append that artist and write every contributor individually in both `ARTIST` and `ARTISTS`.
- If `ARTISTS` contains an additional contributor absent from `ARTIST`, normalize both tags to the complete individual contributor list.
- Preserve catalogue contributor order; append title-derived contributors after catalogue artists and avoid duplicates.
- Preserve distinct same-name artists when MusicBrainz IDs identify separate entities.
- Do not split actual artist names containing ampersands.
- Keep MusicBrainz IDs aligned with their artist names. Partial or malformed ID lists are retained rather than independently deduplicated or shifted.
- Ambiguous or unmatched display credits must fail safely before source files are modified.

Supported title-credit parsing includes featured/featuring credits and supported remix-title forms. Regression tests cover the normalization rules, parsing, ordering, duplicates, ambiguity and MusicBrainz ID alignment.

**Real-world confirmation:** JOYRYDE — *BRAVE*: Roger Montgomery was correctly added to both `ARTIST` and `ARTISTS` for tracks 7 and 15. The user confirmed the result is working as intended.

## Automated testing

<badge color="success">455 passed · 0 failed</badge>

The user pulled commit `9e1e56b` on `feature/lidarr-integration` and ran:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
```

Result: **455 passed in 4.29 seconds**.

This is a user-confirmed Windows test run against the current branch commit. It verifies the automated suite; it is recorded separately from real-album acceptance and final release acceptance.

## Lidarr workflow and safety

The implemented integration includes:

- Lidarr event handling and imported-track path validation.
- Connection discovery/testing and GUI setup diagnostics.
- Shared album processing for manual and Lidarr-triggered work.
- File-settling and MusicBrainz-tag readiness checks.
- Event/history polling, deduplication and recovery.
- A durable FIFO queue for deferred imports.
- Explicit per-album consent and separation of fresh imports from previously deferred work.
- Cancellation and safe handling of interrupted processing.
- Visible processing state and timestamped, copyable diagnostic logs.

The MusicBrainz readiness check inspects every supported audio track for at least one embedded MusicBrainz tag field. If every track has one, processing continues immediately. If any track has none or cannot be inspected, it waits exactly six seconds once and then continues. It does not require specific identifiers or a quiet-period delay.

Nova Tag must not move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically. Use copied/staged albums for tests; never use development tests to modify original library files.

## Adjacent intake workflow — Soularr

Soularr is maintained separately in the private repository [gatune-dev/soularr-private-repo](https://github.com/gatune-dev/soularr-private-repo), not in this Nova Tag codebase.

A cleanup change has been committed to Soularr's `main` branch:

- Commits: `550d688` and `b15294e`.
- After all selected album files have been moved successfully to Lidarr's download folder, Soularr attempts to remove the corresponding empty folder shells left in slskd's `Incomplete` tree.
- It infers a sibling folder named `Incomplete` when the configured slskd download directory is named `Completed`.
- An explicit `[Slskd] incomplete_download_dir` setting can override that inference.
- Cleanup uses empty-directory removal only. It never recursively deletes files, so non-empty folders containing unfinished or other transfers are preserved.

**Validation state:** implementation committed; user-side pull/run and confirmation are still pending. Do not mark this cleanup as accepted until the user verifies it on Windows.

## Remaining goals

1. Produce one consolidated portable Windows build after source development is complete.
2. Test startup from a clean folder and a different/relocated folder.
3. Validate manual tagging and the Lidarr handoff using the portable build.
4. Confirm bundled runtime/dependencies and integration paths work outside the development environment.
5. Prepare release notes and checksums after acceptance succeeds.

## Current barriers and validation gaps

- Final portable build and clean-folder/relocated-folder acceptance have not been completed.
- The Soularr Incomplete-folder cleanup has not yet been tested by the user; its current status is implementation committed, not behaviour confirmed.
- No fresh CI result is being claimed for the latest Nova Tag commit. The verified automated result is the user's Windows run above.

There is no outstanding known blocker in the artist-credit implementation: automated tests and the BRAVE real-album test both succeeded.

## Development workflow and project controls

- Keep `feature/lidarr-integration` as the active Nova Tag development branch.
- Keep routine work source-first; do not rebuild or distribute the portable executable for every code change.
- Keep this root file current and move superseded status snapshots/plans into `docs/history/`.
- Distinguish implementation, automated test coverage, user-confirmed behaviour and final release acceptance.
- Avoid unnecessary GitHub Actions runs and large artifact downloads.
- Do not modify the user's original music as part of development or acceptance.
