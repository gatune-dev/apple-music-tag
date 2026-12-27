# Project Status

**Project:** Nova Tag  
**Status:** Near completion — tagging and artwork workflows are complete; Lidarr integration is the final major development milestone  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **88%**  
**Estimated remaining engineering effort:** **6–11 hours**, plus user-led Windows/Lidarr acceptance

## Overall progress

`[██████████████████░░]` 88%

The percentage reflects the complete requested product, not just code written. Tagging, static artwork and animated WebP conversion are treated as completed because the user has confirmed they work successfully. Remaining work is concentrated on Lidarr integration, final portable acceptance and release preparation.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Apple Music metadata tagging | 100% | **Complete.** Real albums processed successfully; metadata writes and verification passed. A 12-track run preserved featured artists and genres; a separate 20-track portable run verified all 20 tracks. |
| Static cover retrieval and embedding | 100% | **Complete.** Artwork retrieval, fallback handling and embedding have succeeded in real album processing. |
| Animated cover conversion (WebP) | 100% | **Complete.** User confirms conversion now works 100%. Windows playback verified at 1024×1024, 391 frames and 30 fps. Original MP4 is retained. The conversion pipeline enforces its 20 MB ceiling and validates output. |
| Manual album GUI | 95% | **Functionally complete.** Real copied-album processing succeeded. Timestamped selectable log and Copy log action are implemented; the latest source changes still need a quick local GUI check. |
| Lidarr integration engine | 82% | Event adapter, event parsing and headless invocation are implemented. The pre-processing gate now inspects every imported audio file for MusicBrainz Album/Release ID and Track ID tags. Only after every track has both identifiers does it monitor the complete album folder for 3 uninterrupted seconds without changes before processing. Actual Lidarr-triggered processing remains unvalidated. |
| GUI-based Lidarr setup and management | 84% | Discovery and authenticated API connection are verified on Lidarr 3.1.6.5079. GUI supports API-managed registration, Lidarr's script test and user-confirmed removal of only Nova Tag's managed Custom Script entry. Windows service-context validation remains pending. |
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
- GUI-managed, duplicate-safe Custom Script registration through Lidarr's notification API; enables Release Import and Upgrade only on Nova Tag's clearly named managed entry. Registration uses Lidarr's actual controller behaviour: a new entry is created disabled, then enabled with `forceSave=true` (which skips the update-time test), and only then is the explicit Test endpoint invoked. This prevents the create endpoint from running the script before its registration exists.
- GUI action that asks Lidarr to execute the Custom Script Test event under its service identity. If the test fails, Nova Tag retrieves the recent Custom Script Debug/Error records through Lidarr's authenticated `/api/v1/log` endpoint and displays them in the GUI, instead of relying only on a backup file that may never be created. A failed test also disables the managed notification automatically, preventing it from running against live album imports while the issue is investigated.
- User-confirmed Remove integration action. It finds and deletes only the exact `Nova Tag (managed)` Custom Script entry; other Lidarr notifications and music files are untouched.
- MusicBrainz readiness gate: checks every imported audio file for MusicBrainz Album/Release ID and Track ID tags. Once all tracks are tagged, snapshots every regular album file recursively and requires 3 uninterrupted seconds without additions, removals or modifications; any change restarts the quiet period. Missing tags or a timeout safely prevent processing.
- Lidarr connection, setup and script diagnostics are written directly into the visible GUI log; Copy log copies that complete display. The Custom Script creates a timestamp-first backup only in `%ProgramData%/Nova Tag/logs`, named `YYYYMMDD_HHMMSS_mmm_Lidarr-Custom-Script.log`, so service stdout/stderr can be imported into the GUI. At GUI startup, Nova Tag prepares this app-owned folder and grants the Lidarr `LocalService` identity Modify access only to that logs folder; failures are shown in the GUI. At application startup, Nova Tag deletes only its timestamped backup logs older than 30 days. No background cleanup task is used.
- The Lidarr integration page is contained in a scrollable view so its script path, setup explanation and controls remain reachable on short windows; standard button spacing is retained.
- Manual album window diagnostic log with timestamps and Copy log action.
- Shared timestamp formatter; multiline tracebacks are timestamped line by line. Clipboard failures are reported visibly. API keys are excluded from Lidarr logs.

### Still to validate or complete
- Pull and launch the updated source, confirm the GUI reports that the LocalService backup-log folder is prepared, then retry the safe Custom Script test once. Service-side output is imported into the visible GUI log. A timestamp-first backup is retained under `%ProgramData%/Nova Tag/logs`; expired backups are deleted at GUI startup after 30 days.
- Confirm MusicBrainz ID detection on every track and the 3-second post-tag quiet period on a disposable copy, including changes to a track and a non-audio album file.
- Confirm whether the service identity can read the staging folders and share the required Nova Tag processing state safely.
- Validate API-managed Custom Script registration against the user's Lidarr instance, including schema compatibility, idempotent update behavior and the service-context script test.
- Verify the actual Lidarr process/service identity and its permissions to read imported albums, execute the integration entry point and access Nova Tag runtime/data folders.
- Run a real test album through Lidarr using a disposable/staged copy. Verify event payload handling, file settling, processing, logging, repeat-event behavior and safe failure/review outcomes.
- Do not move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically.

**The user should not run the real Lidarr test album until the source pull and quick GUI check are complete and the integration test is explicitly cleared.**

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
| Pull latest source and verify GUI diagnostics + timestamped backup retention | 0.5–1 hour |
| Finish Lidarr setup flow and safely persist connection details | 1–2 hours |
| Validate managed registration/removal and service-context test | 0.5–1.5 hours |
| Verify service identity, executable/runtime access and folder permissions | 1–2 hours |
| Real Lidarr staging test: event payload, file settling, processing, repeat events, logging and safe outcomes | 2–3 hours |
| Resolve any issues found during the real Lidarr test and update guidance | 1–2 hours |
| One consolidated portable build, clean-folder launch and final Windows acceptance | 1–2 hours |
| Final release notes, checksum and controlled beta preparation | 0.5–1 hour |
| **Total** | **6–11 hours** |

These are engineering estimates, not elapsed calendar time. User-led testing and any delays caused by Windows service permissions are additional elapsed time; substantial defects may change the estimate.

## Next objectives

1. Pull the latest `feature/lidarr-integration` update and launch `Start_Nova_Tag.bat`; confirm that Custom Script output is imported into the visible Lidarr GUI log and included by Copy log. Confirm old timestamped backups are cleaned at startup.
2. Verify the manual and Lidarr windows both open, and both Copy log buttons copy their complete visible logs.
3. The user has verified the authenticated API response: Lidarr 3.1.6.5079, instance Lidarr.
4. Review the native Lidarr diagnostics captured in the GUI. If the script test still fails, copy the complete GUI Lidarr log; do not run an album test yet.
5. Confirm the service-context test and MusicBrainz-tag verification plus 3-second album-wide quiet period before inviting a disposable album test.
6. Once ready, explicitly invite the user to run one disposable test album through Lidarr.
7. Review the copied logs and confirm end-to-end event handling, file settling, processing and safe outcomes.
8. Fix any concrete integration issues, then perform one consolidated portable build, clean-folder Windows acceptance, checksum verification and controlled beta release.

## Testing and CI status

- Previous Python unit/integration matrix and Windows portable build/startup smoke test passed on the feature implementation.
- Real Windows album processing passed for a copied 20-track album.
- Animated WebP Windows playback and output validation passed; user confirms the feature now works fully.
- The user previously ran the focused Lidarr integration suite successfully (12 passed). New regression tests cover timestamp-first backup discovery, 30-day cleanup, GUI log formatting, and retrieval of Lidarr's native script diagnostics. The latest registration/diagnostics and scrollable-layout changes have not yet been run on the user's Windows checkout.
- No new CI run is required for this status update or branch promotion. Prefer focused local validation and avoid unnecessary GitHub Actions runs or artifact downloads.

## Product and safety requirements

Nova Tag remains a straightforward Windows desktop application with two user-facing modes:
1. **Manual tagging:** select an album folder, preview the match, process it and resolve edition ambiguity in the GUI.
2. **Lidarr integration:** discover/connect to Lidarr, configure and validate the integration, inspect permissions and enable post-import processing without manual code or configuration editing.

The application should discover Windows service details and paths automatically wherever possible, guiding the user only when a specific permission or folder action genuinely requires intervention. Both modes use the same processing engine and persistent approval/completion state.

The GUI must never move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically. A Lidarr import event is not proof that metadata writes have finished; Nova Tag must verify MusicBrainz album/release and track identifiers on every imported audio file, then wait 3 seconds without further album-file changes before processing.

## Licence and documentation

The public repository is licensed under the **MIT License**. Commercial and noncommercial use, modification, redistribution, sublicensing and sale are permitted, subject to preserving the copyright and permission notice.

## Development and CI policy

Keep GitHub activity to the minimum needed. Batch source updates, avoid unnecessary workflow runs and large artifact downloads, and do not rebuild the portable EXE during routine source development. Run focused tests locally and reserve the consolidated Windows build for final acceptance.

## Development notes

This is the public-facing project status. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs and private development history do not belong in this repository.
