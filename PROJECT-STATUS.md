# Nova Tag — Project Status

**Last updated:** 2026-12-29  
**Project state:** Core workflow implemented and validated; portable Windows packaging remains outstanding  
**Active repository:** [gatune-dev/apple-music-tag](https://github.com/gatune-dev/apple-music-tag)  
**Active development branch:** `feature/lidarr-integration`  
**Latest validated code/test commit:** `9e1e56b` — Assert finalized filename in featured-artist review test  
**Latest user-reported automated test run:** **455 passed, 0 failed** (Windows, Python 3.13; 4.29 seconds)  
**Latest real-album acceptance:** **PASS** — JOYRYDE, *BRAVE*; Roger Montgomery added to both `ARTIST` and `ARTISTS` on tracks 7 and 15

Nova Tag's core Apple Music tagging workflow, static and animated artwork workflows, review process, and Lidarr integration are implemented. The artist-credit policy has now passed both the full automated test suite and a real-world album test. Static and animated artwork are user-confirmed working, and the Lidarr hand-off has been reported operational end-to-end. The remaining major project goal is to build and validate the portable Windows application.

## Current state at a glance

| Area | State | Notes |
|---|---|---|
| Apple Music metadata matching and tagging | Implemented; automated and real-album validation passed | The current Windows test run is 455/455. |
| Artist-credit normalization | Validated | *BRAVE* confirmed Roger Montgomery individually in both artist tags on tracks 7 and 15. |
| Static artwork | Complete; user-confirmed | Catalogue artwork retrieval and embedding work. |
| Animated artwork | Complete; user-confirmed | Conversion and playback work; prior Windows validation covered 1024×1024 animated WebP, 391 frames at 30 fps. |
| Manual desktop workflow | Implemented; working | GUI, review flow, processing logs and copy-log actions are implemented. |
| Lidarr integration | User-confirmed operational end-to-end | Event handling, queueing, recovery and imported-track readiness checks are implemented. |
| Automated regression suite | **455 passed** | User ran the full suite on the current branch head on 2026-12-29. |
| Portable Windows application | Not yet packaged and accepted | Packaging foundation exists; clean-folder and relocated-folder validation remain. |
| Release | Not ready | Do not call Nova Tag released or stable until portable acceptance is complete. |

## Current features

### Apple Music tagging and review

- Matches local albums to Apple Music catalogue editions and writes the selected metadata.
- Supports review before committing changes, with metadata readback/safety checks.
- Preserves richer existing artist and genre metadata where appropriate.
- Converts FLAC inputs to ALAC M4A before tagging.
- Applies explicit-content metadata from Apple Music.
- Supports static square artwork retrieval/embedding and animated artwork conversion/playback.
- Provides processing logs and copy-log actions.

### Artist-credit policy

The rule is implemented and now accepted on a real album:

- Preserve a combined `ARTIST` display when it already represents exactly the contributors individually present in `ARTISTS`.
- Never leave a contributor hidden: if a valid title credit identifies an artist missing from the tags, append that artist and write every contributor individually in both `ARTIST` and `ARTISTS`.
- If `ARTISTS` contains an additional contributor absent from `ARTIST`, normalize both tags to the complete individual contributor list.
- Preserve catalogue contributor order; append title-derived contributors after catalogue credits.
- Avoid duplicates while preserving distinct same-name artists when MusicBrainz IDs identify separate entities.
- Do not split actual artist names containing ampersands.
- Preserve MusicBrainz IDs only when their name/ID mapping is reliable; retain partial ID lists without shifting identities.
- Reject ambiguous or unmatched display credits safely before modifying source files.

**Real-world acceptance:** JOYRYDE — *BRAVE* completed successfully. Roger Montgomery was added to both `ARTIST` and `ARTISTS` on tracks 7 and 15. This confirms the title-derived featured-artist rule works on a real album.

### Lidarr integration

The user reports the integrated Lidarr workflow is operational end-to-end. Implemented capabilities include:

- Lidarr event handling and imported-track path validation;
- connection discovery/testing and GUI setup/diagnostics;
- a shared album-processing path for manual and Lidarr-triggered work;
- history polling, event deduplication and recovery;
- a durable FIFO queue for deferred imports;
- explicit per-album consent and separation of fresh imports from previously deferred work;
- cancellation and safe handling of interrupted processing;
- visible processing state and timestamped, copyable diagnostic logs;
- a MusicBrainz-tag readiness check for imported tracks.

**MusicBrainz readiness rule:** inspect every supported audio track for at least one embedded MusicBrainz tag field. If every track has one, continue immediately. If any track has no MusicBrainz field or cannot be inspected, wait exactly six seconds once and then continue. Do not require particular MusicBrainz identifiers, wait for a quiet period, or ask the user to approve missing tags.

Nova Tag must not move accepted albums into the main music library or change Lidarr monitoring state automatically.

## Automated validation

- **2026-12-29:** User pulled commit `9e1e56b` and ran:
  ```text
  455 passed in 4.29s
  ```
- The one failure from the preceding 454-pass run was a stale test expectation. Successful review correctly renames tracks from the updated Apple Music title; the test was corrected to assert the finalized filename.
- The current branch's complete Windows test suite is user-confirmed green.
- No separate GitHub Actions run was returned for the latest test-only commit. The 455-pass result is the user's local Windows run, not a CI claim.

## Current goals

1. Build the consolidated portable Windows application.
2. Test startup from a clean folder and from a different/relocated folder.
3. Validate manual tagging, review, artwork and Lidarr hand-off using the portable build.
4. Confirm bundled runtime/dependencies and operation outside the development environment.
5. Prepare release notes and checksums only after portable acceptance succeeds.

## Current barriers

- No known blocking defect remains in the artist-credit policy or the automated test suite.
- The portable Windows application has not yet been built and accepted from a clean/relocated environment.
- Do not prepare a release candidate until portable acceptance is complete.

## Related intake workflow — Soularr

The separate private repository [gatune-dev/soularr-private-repo](https://github.com/gatune-dev/soularr-private-repo) contains the current Soularr script. Its current source includes post-move cleanup for the slskd `Incomplete` tree:

- The Incomplete root is read from optional `[Slskd] incomplete_download_dir`; when omitted and the completed download path is named `Completed`, the sibling `Incomplete` directory is inferred.
- After every selected album file has been moved successfully into Lidarr's download folder, Soularr attempts to remove the matching empty per-user/remote-folder directory shells.
- Cleanup uses empty-directory removal only. Non-empty folders and unfinished files are deliberately preserved.
- Regression tests were added for empty-folder cleanup, preservation of non-empty folders and rejection of parent traversal (unittest regression commit `07c8ce0`).
- Runtime logging now explains when a non-empty Incomplete folder is deliberately retained because it may contain an unfinished or concurrent transfer (source commit `8e741a2`).
- **Status:** implementation and regression tests are present in the private repository; the user's next Windows run is still required to confirm actual cleanup behaviour in the live slskd setup.

The user's current paths are:
- slskd Incomplete: `E:\Navidrome\Tools\Lidarr\Incoming\Incomplete`
- slskd Completed: `E:\Navidrome\Tools\Lidarr\Incoming\Completed`
- Lidarr Music Control: `E:\Navidrome\Tools\Lidarr\Music Control`

## Development and safety rules

- Keep this file as the single authoritative, current Nova Tag status. The repository README is a concise project overview; `docs/README.md` defines the documentation structure. Put historical snapshots and superseded milestones under `docs/history/` using the date the milestone was completed or the record was superseded.
- Use `feature/lidarr-integration` for coordinated Nova Tag source work; do not silently switch repository accounts or workspaces.
- Keep routine development source-first. Do not rebuild or distribute the portable executable for every code change.
- Use copied/staged albums for testing. Do not alter or delete the user's original music as part of development or acceptance.
- Deferred Lidarr imports must remain idle until explicitly resumed. Cancellation must not silently restart processing.
- Nova Tag must not move albums into the main music library or change Lidarr monitoring state automatically.
- Distinguish implemented code, automated test coverage, user-confirmed real-world behaviour and final release acceptance.
