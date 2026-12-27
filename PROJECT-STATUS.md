# Project Status

**Project:** Nova Tag  
**Status:** Near completion — tagging and artwork workflows are complete; Lidarr integration is the final major development milestone  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **90%**  
**Estimated remaining engineering effort:** **5–9 hours**, plus user-led Windows/Lidarr acceptance

## Latest Lidarr validation — 2026-12-27

- User-confirmed source-mode acceptance: Lidarr's Test action successfully wakes an already-running Nova Tag instance.
- User-confirmed closed-app acceptance: with Nova Tag closed, pressing Test in Lidarr immediately launches Nova Tag through the logged-in user's scheduled task. This validates the LocalService-to-interactive-session handoff.
- The focused Windows Lidarr test suite passed: **43 passed**.
- The Lidarr integration page no longer displays the script path, the script-path copy button, or the explanatory paragraph beneath the setup controls.
- Portable requirement: the final portable EXE must be self-contained for this integration. The PyInstaller spec now bundles `Lidarr Custom Script.bat`; frozen-mode Task Scheduler registration already targets `sys.executable` with `--lidarr-wake`, so the task launches the portable EXE rather than the source-mode Python/BAT workflow. Final portable build, clean-folder/relocation and closed-app wake acceptance remain outstanding.
- Do not begin album processing until the user confirms the chosen disposable test album and says they are ready.

## Overall progress

`[██████████████████░░]` 90%

The percentage reflects the complete requested product, not just code written. Tagging, static artwork and animated WebP conversion are treated as completed because the user has confirmed they work successfully. Remaining work is concentrated on Lidarr integration, final portable acceptance and release preparation.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Apple Music metadata tagging | 100% | **Complete.** Real albums processed successfully; metadata writes and verification passed. A 12-track run preserved featured artists and genres; a separate 20-track portable run verified all 20 tracks. |
| Static cover retrieval and embedding | 100% | **Complete.** Artwork retrieval, fallback handling and embedding have succeeded in real album processing. |
| Animated cover conversion (WebP) | 100% | **Complete.** User confirms conversion now works 100%. Windows playback verified at 1024×1024, 391 frames and 30 fps. Original MP4 is retained. The conversion pipeline enforces its 20 MB ceiling and validates output. |
| Manual album GUI | 95% | **Functionally complete.** Real copied-album processing succeeded. Timestamped selectable log and Copy log action are implemented; the latest source changes still need a quick local GUI check. |
| Lidarr integration engine | 90% | Direct API history polling, imported album/track-file resolution, persistent event deduplication, a single import queue and the existing MusicBrainz/3-second quiet-period gate are implemented. The engine is wired into the GUI; Windows/Lidarr acceptance remains pending. |
| GUI-based Lidarr setup and management | 90% | The GUI now starts direct monitoring after connection, registers a user-session Task Scheduler wake task with a narrowly scoped LocalService task ACL, supports single-instance wake signalling, and imports Lidarr Debug/Error script output into the GUI. The actual Windows service-trigger test remains pending. Initial registration uses a harmless temporary preflight script because Lidarr automatically executes scripts during POST validation. Its Windows batch line endings are explicitly CRLF. Further source inspection of the exact installed Lidarr 3.1.6.5079 release found that its Windows process launcher builds `cmd.exe /c {path}` without quoting `.bat` paths; the user's `E:\\Navidrome\\Tools\\Nova Tag` location therefore breaks command parsing even with valid CRLF. The GUI now stages the launcher in a sibling `NovaTagLidarr` folder with no spaces and grants `NT AUTHORITY\\LocalService` read/execute access to that dedicated folder only. The diagnostic collector also captures relevant `cmd.exe` stdout/stderr, which its earlier CustomScript-only filter missed. These fixes are committed but still require local Windows/Lidarr validation. A focused Windows test exposed a test-only newline-translation issue: `Path.read_text()` normalises CRLF to LF, so the CRLF assertion now checks raw bytes instead. The production preflight script already writes explicit CRLF. The focused suite is awaiting rerun. |
| Portable Windows packaging | 90% | One-folder portable build passed a real 20-track album test. The single-EXE bootstrap, extraction safeguards, Windows build workflow and CI smoke test have passed. Final consolidated build and clean-folder acceptance are deferred until Lidarr is stable. |
| Release readiness | 75% | Public repository has been consolidated on `main`; the completed implementation is promoted. Remaining work is Lidarr acceptance, one final portable build, clean-location testing and controlled beta release. |

## Completed real-world milestones

### Metadata tagging
- Apple Music matching and metadata writing work successfully.
- A real 12-track album completed with all 12 tracks verified; featured artists and genres were preserved.
- A separate 20-track portable-app run wrote and verified metadata for all 20 tracks.
- The earlier 100/100 release-matching run completed, with album finalisation successful.
- Audio tagging is finalised for the current scope. Reopen it only for a new, concrete and reproducible defect.

### Static and animated artwork
- Static Apple Music artwork retrieval and embedding work successfully.
- An oversized 100000px Apple catalogue artwork request returned HTTP 400; the 10000px fallback succeeded and did not prevent album completion.
- Animated WebP conversion is complete and user-confirmed working.
- Windows playback was verified for a 1024×1024 animated WebP with 391 frames at 30 fps.
- The original MP4 is retained. Existing valid artwork is preserved if a conversion attempt fails.
- The converter applies the 20 MB output ceiling, retry/quality/resolution strategy and structural validation for dimensions, frames, timing, looping and transparency.

### Manual processing and portable application
- The GUI opened successfully and remained responsive during a copied 20-track album run.
- Metadata, embedded artwork, animated cover generation and album finalisation all succeeded.
- A one-folder Windows portable build passed that real-album test.
- The Windows build pipeline, bundled FFmpeg/FFprobe, frozen GUI startup smoke test and self-extracting bootstrap tests passed.
- The final consolidated portable release build is intentionally deferred; routine development remains source-first.

## Current milestone — finish Lidarr integration

The remaining major product goal is a reliable, GUI-managed Lidarr workflow that can process an imported album without requiring the user to edit scripts or configuration manually.

### Already implemented
- Lidarr event adapter and event parsing.
- Conservative file-settling checks before processing.
- Shared album processing/review engine.
- Headless event invocation path for the portable application.
- Discovery of standard Windows Lidarr configuration locations.
- Reading the configured port, URL base and API key without displaying the key.
- Authenticated API status test, with asynchronous GUI behavior and useful connection diagnostics.
- GUI-managed, duplicate-safe Custom Script registration through Lidarr's notification API; enables Release Import and Upgrade only on Nova Tag's clearly named managed entry. Lidarr executes the Custom Script during initial POST validation even when the submitted entry is disabled. New registrations use a short-lived harmless success batch file for that unavoidable validation, then replace its path with the real wake script via PUT. The temporary file is removed immediately after POST. The launcher is staged in a dedicated sibling `NovaTagLidarr` folder without spaces because Lidarr 3.1.6.5079 invokes `.bat` files through unquoted `cmd.exe /c {path}`. Only `NT AUTHORITY\\LocalService` read/execute permission is granted on that dedicated launcher folder. Setup failures retrieve Lidarr's Debug/Error logs, including relevant `cmd.exe` output.
- Direct API monitoring is the default while Nova Tag is open. It polls Lidarr's `/api/v1/history/since` endpoint every 30 seconds, filters successful import events, groups track-import events by album, checks Lidarr's `statistics.trackFileCount` against `statistics.trackCount` to avoid starting with a partial import, cross-checks the returned path count against Lidarr's track-file count, and resolves the album's current audio paths through `/api/v1/trackfile?albumId=...`. A persistent high-water mark and event-ID set prevent duplicate handling; successful and manual-review outcomes are acknowledged; explicit failure results and unexpected processing exceptions release the event for retry on a later poll. Interrupted imports can also be recovered after restart.
- Both polling and the wake trigger feed one GUI processing queue. Each album uses the existing MusicBrainz ID verification and full-folder 3-second quiet period before the shared review engine is allowed to write metadata. Readiness timeouts, explicit processing failures and unexpected exceptions release the event for another poll rather than leaving it stuck in memory.
- The managed Custom Script is now a wake-only launcher. It calls `schtasks.exe /run /tn "\\NovaTagProcessLidarrImport"`; it does not read or modify music files and does not run the album processor as `LocalService`.
- GUI setup creates a Task Scheduler task that runs visibly in the logged-in Windows user's session. Its task security descriptor grants `NT AUTHORITY\\LOCAL SERVICE` read/execute permission on this one task only. The launched process uses a named mutex/event so an existing GUI receives the wake request instead of opening a duplicate. If the user is logged out, direct API polling catches up when Nova Tag is next opened.
- The GUI monitors Lidarr's Debug and Error log API for Custom Script stdout/stderr and appends newly detected records to the visible integration log. No separate integration backup log is created. Legacy timestamped backups, if present, remain subject to the existing startup-only 30-day cleanup policy.
- User-confirmed Remove integration action. It deletes only the exact `Nova Tag (managed)` Custom Script entry and Nova Tag's own scheduled task; other Lidarr notifications and music files are untouched.
- MusicBrainz readiness gate: checks every imported audio file for MusicBrainz Album/Release ID and Track ID tags. Once all tracks are tagged, snapshots every regular album file recursively and requires 3 uninterrupted seconds without additions, removals or modifications; any change restarts the quiet period. Missing tags or a timeout safely prevent processing.
- Lidarr connection, setup and script diagnostics are written directly into the visible GUI log; Copy log copies that complete display. No broad music-folder or runtime permissions are granted to the Lidarr service account.
- The Lidarr integration page is contained in a scrollable view so its script path, setup explanation and controls remain reachable on short windows; standard button spacing is retained.
- Manual album window diagnostic log with timestamps and Copy log action.
- Shared timestamp formatter; multiline tracebacks are timestamped line by line. Clipboard failures are reported visibly. API keys are excluded from Lidarr logs.

### Still to validate or complete
- Pull the updated source and run the focused Lidarr monitor, scheduler, connection and integration tests; launch Nova Tag and confirm automatic Lidarr discovery/API monitoring starts in the GUI.
- Install and test the managed integration. Confirm the space-free launcher is created with LocalService read/execute-only access, Lidarr's `LocalService` identity can trigger only the Nova Tag scheduled task, the task wakes the existing GUI without opening a duplicate, and the GUI displays the Custom Script's Debug/Error output.
- Verify Task Scheduler's current-user interactive-session behavior on the actual Windows installation, including the expected catch-up behavior after Nova Tag is closed and reopened.
- Confirm the history API event shape and track-file lookup on Lidarr 3.1.6.5079; verify event grouping, persistent deduplication, retry after a readiness timeout and recovery after an interrupted run.
- Confirm MusicBrainz ID detection on every track and the 3-second post-tag quiet period on a disposable copy, including changes to a track and a non-audio album file.
- Only after these checks pass, run one real test album through Lidarr using a disposable/staged copy. Verify event handling, processing, GUI diagnostics, repeat-event behavior and safe failure/review outcomes.
- Do not move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically.

**The user should not run a real Lidarr test album until the corrected registration preflight passes, the scheduled-task service trigger and API monitoring are explicitly validated.**

## Development workflow — source first

The coordinated development branch is now `feature/lidarr-integration`, created from the updated `main`. The previous `feature/animated-webp-size-limit` branch has completed its purpose; animated WebP is no longer an active development task.

Routine development and acceptance testing use the main local project folder (`E:\\Navidrome\\Tools\\Nova Tag`) and its existing Python virtual environment. Pull completed changes with Git and launch the source GUI using `Start_Nova_Tag.bat`, which invokes `.venv\\Scripts\\python.exe -m apit.gui`. Do not build, upload or download a portable EXE for each code change.

Keep temporary test data and previews inside the existing Git-ignored `Local-Only` area. Do not alter or delete user music; use copied albums and staging paths for integration tests.

The portable build remains a final deliverable. Once Lidarr works reliably from source, perform one consolidated portable build and final Windows acceptance. The intended release asset naming convention is `Nova Tag [version] Portable.exe`, for example `Nova Tag 0.1.0-beta.2 Portable.exe`.

## Current source and repository state

- Public repository: `gatune-dev/apple-music-tag`.
- The completed tagging, artwork, animated WebP, portable-build and current GUI-log implementation has been merged into `main`.
- Merge commit: `c8c9faad1da4d4d641de4c059ec3834e89a7af37`.
- Active development branch: `feature/lidarr-integration`, created from the updated `main`.
- The source-first GUI launcher and copyable timestamped logs are included.
- The portable Lidarr custom-script launcher remains separate from the source GUI launcher.

## Remaining objectives and estimated effort

| Remaining objective | Estimated engineering effort |
|---|---:|
| Pull latest source and run focused monitor/scheduler/GUI checks | 0.5–1 hour |
| Validate direct history polling, event recovery and GUI queue behavior | 1–2 hours |
| Validate managed registration/removal and LocalService scheduled-task trigger | 0.5–1.5 hours |
| Verify interactive task launch, single-instance wake and user-session file access | 0.5–1.5 hours |
| Real Lidarr staging test: event payload, file settling, processing, repeat events, logging and safe outcomes | 2–3 hours |
| Resolve any issues found during the real Lidarr test and update guidance | 1–2 hours |
| One consolidated portable build, clean-folder launch and final Windows acceptance | 1–2 hours |
| Final release notes, checksum and controlled beta preparation | 0.5–1 hour |
| **Total** | **5–9 hours** |

These are engineering estimates, not elapsed calendar time. User-led testing and any delays caused by Windows service permissions are additional elapsed time; substantial defects may change the estimate.

## Next objectives

1. Pull the latest `feature/lidarr-integration` update and run the focused monitor/scheduler/integration tests. Confirm the new retry regression test passes.
2. Launch `Start_Nova_Tag.bat`; confirm automatic authenticated Lidarr connection and the 30-second history/log polling status in the GUI.
3. Use **Install and test integration**. Confirm the scheduled task registers, the Lidarr service can trigger it, the existing GUI receives the wake signal, and Debug/Error output appears in the GUI.
4. Verify event history and track-file lookup on the actual Lidarr instance, including duplicate suppression and restart recovery.
5. Confirm MusicBrainz tags on every imported track and the 3-second album-wide quiet period on a disposable copy.
6. Only after all checks pass, explicitly invite the user to run one disposable test album through Lidarr.
7. Review the GUI log and confirm end-to-end event handling, processing and safe outcomes.
8. Fix any concrete integration issues, then perform one consolidated portable build, clean-folder Windows acceptance, checksum verification and controlled beta release.

## Testing and CI status

- Previous Python unit/integration matrix and Windows portable build/startup smoke test passed on the feature implementation.
- Real Windows album processing passed for a copied 20-track album.
- Animated WebP Windows playback and output validation passed; user confirms the feature now works fully.
- The user previously ran the earlier focused Lidarr integration suite successfully (12 passed). New tests now cover direct history polling, album track-file resolution, cursor persistence/acknowledgement/retry, scheduled-task registration/removal and the shared import-processing adapter. These new tests and the latest GUI wiring have not yet been executed. Static review found and corrected a failure-recovery defect: non-timeout processing errors previously left an event in the in-memory in-flight set. The monitor retry test now exercises poll → in-flight deduplication → retry → rediscovery. No GitHub Actions run is attached to the latest commit; the local checkout is required to execute pytest and Windows-specific acceptance.
- No new CI run is required for this status update or branch promotion. Prefer focused local validation and avoid unnecessary GitHub Actions runs or artifact downloads.

## Product and safety requirements

Nova Tag remains a straightforward Windows desktop application with two user-facing modes:
1. **Manual tagging:** select an album folder, preview the match, process it and resolve edition ambiguity in the GUI.
2. **Lidarr integration:** discover/connect to Lidarr, configure and validate the integration, inspect permissions and enable post-import processing without manual code or configuration editing.

The application should discover Windows service details and paths automatically wherever possible, guiding the user only when a specific permission or folder action genuinely requires intervention. Lidarr runs only the wake task as LocalService; album processing runs in the logged-in user's session. Both modes use the same processing engine and persistent approval/completion state.

The GUI must never move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically. A Lidarr import event is not proof that metadata writes have finished; Nova Tag must verify MusicBrainz album/release and track identifiers on every imported audio file, then wait 3 seconds without further album-file changes before processing.

## Licence and documentation

The public repository is licensed under the **MIT License**. Commercial and noncommercial use, modification, redistribution, sublicensing and sale are permitted, subject to preserving the copyright and permission notice.

## Development and CI policy

Keep GitHub activity to the minimum needed. Batch source updates, avoid unnecessary workflow runs and large artifact downloads, and do not rebuild the portable EXE during routine source development. Run focused tests locally and reserve the consolidated Windows build for final acceptance.

## Development notes

This is the public-facing project status. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs and private development history do not belong in this repository.
