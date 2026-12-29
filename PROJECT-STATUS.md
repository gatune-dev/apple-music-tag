# Nova Tag — Project Status

**Last updated:** 2026-12-29  
**Project state:** Final source-code work and focused acceptance testing  
**Active repository:** [gatune-dev/apple-music-tag](https://github.com/gatune-dev/apple-music-tag)  
**Active development branch:** `feature/lidarr-integration`  
**Latest reviewed commit:** `0dc5ad9` — Restore MusicBrainz tag status regression coverage

Nova Tag is approaching completion. The core tagging workflow and both artwork workflows are working. Lidarr integration is mostly implemented. The current focus is to finish and validate the remaining source-code changes, test the newest artist-credit rule, and then produce and validate the final portable Windows application.

## Current state at a glance

| Area | State | Notes |
|---|---|---|
| Apple Music metadata matching and tagging | Complete for current scope | Real album processing and metadata verification have succeeded. |
| Static artwork | Complete | Artwork retrieval and embedding have been fixed and confirmed working. |
| Animated artwork | Complete | Animated artwork conversion and playback have been fixed and confirmed working. |
| Manual desktop workflow | Working; final source checks ongoing | The GUI, album review flow, processing logs and copy-log actions are implemented. |
| Lidarr integration | Mostly complete in source | Event handling, connection/setup work, queue management, consent safeguards and processing are implemented. Remaining work is focused validation and any issues found during it. |
| New artist-credit rule | Implemented; real-world test pending | Explicit artists found in track titles are added to the contributor tags. This is the next tagging behaviour to test. |
| Portable Windows application | Existing packaging foundation; final build pending | Finish source work first, then make and test one consolidated portable build. |
| Release | Not ready | Do not describe the project as released or stable until final Windows and portable acceptance is complete. |

## Completed and confirmed

### Metadata tagging

- Apple Music catalogue matching and metadata writing have completed successfully on real albums.
- Metadata is verified after writing; the writer/readback safeguard checks that the standard `ARTIST` values and structured `ARTISTS` contributor values agree in both content and order.
- Existing richer artist and genre metadata is preserved where appropriate.
- FLAC inputs are converted to ALAC M4A before tagging; the M4A writer and readback verification handle the resulting files.
- The current artist-credit policy represents every contributing artist individually in both `ARTIST` and `ARTISTS`, while preserving a complete combined `ARTIST` display when it already represents all contributors.
- A complete Windows test run was reported by the user as **450 passed, 10 skipped, 0 failed** on commit `fcba2df` (Windows 11, Python 3.13). This is the latest confirmed full-suite result currently recorded. Later changes have been committed since that run, so it must not be presented as validation of the latest commit.

### Static and animated artwork

- Static Apple Music artwork retrieval and embedding are fixed and user-confirmed working.
- Animated artwork conversion is fixed and user-confirmed working.
- The animated artwork pipeline retains the original source artwork and validates the generated output. Previous Windows playback validation covered a 1024×1024 animated WebP with 391 frames at 30 fps.
- Artwork is no longer an active development blocker.

## Current work

### 1. Finish and test the new track-title artist-credit rule

The tagging code now extracts explicit contributing artists from track titles, including:

- `feat.`, `featuring` and `ft.` credits;
- remix credits such as `Artist Name Remix`.

The extracted names are appended after existing structured catalogue artist credits and are not added again when already present. The contributor list is then used to populate the individual artist values consistently. A complete combined `ARTIST` display is preserved when it already contains every contributor.

Regression tests cover featured-artist extraction, remix-artist extraction, ordering after catalogue credits, duplicate prevention, preservation of a complete combined display, and validation of the resulting contributor model.

**Current acceptance state:** the implementation and regression tests are in the source branch. The next step is to run the updated test suite and then verify the behaviour on a real track/album, including the known example of a featured artist in a track title. Do not mark this rule fully accepted until that test is complete.

### 2. Finish Lidarr integration

Lidarr integration is mostly implemented in the active source branch. The code includes:

- Lidarr event handling and imported-track path validation;
- connection discovery/testing and the GUI setup/diagnostic flow;
- a shared album-processing path for manual and Lidarr-triggered work;
- history polling, event deduplication and recovery of imported albums;
- a durable FIFO queue for deferred imports;
- explicit per-album consent, including separation of fresh imports from previously deferred work;
- cancellation and safe handling of interrupted processing;
- visible processing state and timestamped, copyable diagnostic logs;
- a MusicBrainz-tag readiness check for imported tracks.

**Current MusicBrainz readiness rule:** inspect every supported audio track for at least one embedded MusicBrainz tag field. If every track has one, continue immediately. If any track has no MusicBrainz field or cannot be inspected, wait exactly six seconds once and then continue. Do not require particular MusicBrainz identifiers, wait for a quiet period, or ask the user to approve missing tags.

The remaining Lidarr work is focused acceptance of the integrated source workflow and correction of any issues exposed by those tests. In particular, verify the live connection/setup path, fresh-import handling, already-open application behaviour, deferred queue and explicit Resume behaviour, cancellation, and safe processing outcomes. Do not automatically move accepted albums into the main music library or change Lidarr monitoring state.

### 3. Finish source code before the portable build

Development is currently source-first. Complete the remaining code changes and focused tests before producing the final portable application.

The repository already contains the Windows packaging/build workflow and portable launcher work. The final portable build is deliberately deferred until the source implementation is ready. After that:

1. Build the consolidated portable Windows application once.
2. Test startup from a clean folder and a different/relocated folder.
3. Validate the manual workflow and Lidarr integration from the portable build.
4. Confirm bundled runtime/dependencies and the Lidarr handoff work without relying on the development environment.
5. Prepare release notes and checksums only after acceptance succeeds.

## Latest test and commit information

- Latest recorded full Windows suite result: **450 passed, 10 skipped, 0 failed**, on commit `fcba2df`. This result predates subsequent commits.
- Commit `0dc5ad9` restores regression coverage for the per-track MusicBrainz readiness check, including missing tags, arbitrary MusicBrainz fields, unreadable tracks and runtime write access.
- The newest artist-title extraction and Lidarr readiness changes need a fresh local test run. No claim is made here that the latest branch head has passed the full suite.
- The active branch at the time of this update is `feature/lidarr-integration`; the latest reviewed commit is `0dc5ad9`.

## Immediate next steps

1. Run the full Windows test suite against the latest source.
2. Test the new track-title artist-credit rule on a real album and inspect the resulting `ARTIST` and `ARTISTS` values.
3. Finish the remaining source-level Lidarr checks and perform the agreed Windows acceptance tests.
4. Fix and retest any concrete issues found.
5. Once source work is complete, build and validate the final portable Windows application.
6. Only then prepare a beta/release candidate.

## Development and safety rules

- Keep this file as the single authoritative, current project status. Put historical snapshots under `docs/history/`.
- Use `feature/lidarr-integration` for the current coordinated source work; do not silently switch repository accounts or development workspaces.
- Keep routine development source-first. Do not rebuild or distribute the portable executable for every code change.
- Use copied/staged albums for testing. Do not alter or delete the user's original music as part of development or acceptance.
- Deferred Lidarr imports must remain idle until explicitly resumed. Cancellation must not silently restart processing.
- Nova Tag must not move albums into the main music library or change Lidarr monitoring state automatically.
- Distinguish clearly between implemented code, automated test coverage, user-confirmed real-world behaviour, and final release acceptance.
