# Project Status

## Windows validation — artist-tag writer/readback safeguard

- User pulled commit `fcba2df` and ran the complete suite on Windows 11 / Python 3.13: **450 passed, 10 skipped, 0 failed** in 2.64 seconds.
- The explicit invariant requiring standard `ARTIST` and structured `ARTISTS` contributor values to match exactly in content and order is covered by the passing suite.
- This remains automated verification; a real album write/readback and live Lidarr consent acceptance are separate end-to-end milestones. No CI workflow was triggered.

## Latest artist-tag writer/readback safeguard

- Reviewed the final metadata write and independent readback paths. MP3 writes multi-value standard `ARTIST` frames and the `ARTISTS` TXXX field; M4A writes multi-value `©ART` values and a single freeform `ARTISTS` atom containing each contributor as a separate data value.
- Both MP3 and M4A readback verifiers already reopen the saved file and compare every value in both fields. Added an explicit pre-write/readback model invariant: the expected `ARTIST` values and `ARTISTS` values must be identical and in the same order. A mismatch now fails verification rather than allowing inconsistent tags to be reported as successful.
- FLAC inputs are converted to ALAC M4A before tagging; the M4A writer and independent atom readback verifier therefore cover the resulting file. FLAC is not tagged in place.
- Added regression coverage for matching ordered lists, missing contributors, and order mismatches. Local Windows validation is pending. No CI workflow was triggered.

## Latest Windows validation — 2026-12-28

- User pulled commit `5ea9f7a` and ran the complete suite on Windows 11 / Python 3.13: **449 passed, 10 skipped, 0 failed** in 2.57 seconds.
- This validates the current artist-credit reconciliation, complete individual contributor tagging policy tests, and context-aware Lidarr consent/approved-FIFO queue regression tests.
- No GitHub Actions workflow was triggered. Real-album artist tagging and the two live Lidarr consent paths remain to be accepted separately; no album test is being requested as part of this test-suite milestone.

## Latest test correction — approved FIFO worker assertion

- The user's Windows run after the previous correction reported 448 passed, 10 skipped and one failed.
- The remaining failure was a stale GUI source assertion expecting the worker to test whether the raw pending queue was empty. The worker now derives its next jobs from the explicitly approved-folder set using `order_approved_imports_fifo`.
- Updated the regression assertion to verify the approved FIFO selection and empty-approved-set exit path instead. No production code change was required.
- Committed on `feature/lidarr-integration`; the full Windows suite needs one final rerun. No GitHub Actions workflow was triggered.

## Latest correction — artist joiner and Lidarr consent regression tests

- Fixed the featured-artist normalizer so it removes the literal words `feat`, `featuring` and `ft` before comparing compact artist identities. The previous over-escaped regular expression left `feat` in the comparison string and incorrectly rejected `Chase & Status feat. Suku`.
- Reviewed the four Lidarr GUI test failures against the current implementation. The consent code had intentionally moved from a global granted/denied flag to per-album approved-folder tracking, so those tests were asserting obsolete internal variable names rather than the required user behaviour.
- Updated the GUI regression tests to check the current per-album approval model: restored jobs receive their own consent prompt; declining leaves them pending; cancellation clears approval; and the worker only starts when there are explicitly approved folders.
- The current implementation preserves the agreed distinction: a fresh import discovered during the first poll of a Lidarr-launched session is auto-approved on its own; a new import arriving while Nova Tag is already open prompts Process now / Add to queue; older deferred jobs remain separate.
- Changes are committed on `feature/lidarr-integration`. Windows full-suite validation is pending. No GitHub Actions workflow was triggered.

## Latest implementation — complete individual contributor tags

- Updated artist-credit reconciliation so an existing display credit may match an ordered subset of the structured MusicBrainz artist identities. This handles cases such as `Sustance & Visages` when MusicBrainz identifies `Sustance`, `Visages`, and an additional collaborator `Phoebe Freya`.
- Matching is against complete known artist names after removing presentation separators; ampersands inside an actual artist name (for example `Chase & Status`) are not blindly split.
- Every structured contributing artist is now assigned as an individual value to both `ARTIST` and `ARTISTS`. A collaborator present in `ARTISTS` but omitted from the original display `ARTIST` is therefore included in both output fields.
- Ambiguous repeated identities with the same credited name still require a display credit that distinguishes each occurrence. Unmatched display names still stop the write before any source file is modified.
- Added regression coverage for partial display credits with additional contributors, full composite expansion, ampersands inside artist names, same-name distinct MusicBrainz identities, and genuinely unmatched display credits.
- Changes are committed on `feature/lidarr-integration`; local Windows validation is pending. No GitHub Actions were triggered.

## Latest implementation — context-aware Lidarr processing consent

- Corrected the consent model to distinguish a fresh Lidarr-triggered launch from a new import arriving in an already-open Nova Tag session.
- If Nova Tag is closed and Lidarr launches it with `--lidarr-wake`, only genuinely new imports discovered by the first successful history poll are automatically approved and processed. Previously deferred jobs remain separate and are never swept into that automatic run.
- If Nova Tag is already open when a new import arrives, the GUI asks whether to process that new album now or add it to the queue. Choosing No leaves it deferred.
- The Resume action approves only the albums already in the deferred queue at the time it is pressed; it does not grant blanket consent for future imports.
- Added testable consent-policy and approved-queue helpers, with regression tests for first-poll-only automatic approval and isolation of older deferred albums.
- Source changes are committed on `feature/lidarr-integration` (consent implementation commits `13c38f4`, `c32e313`, `bd3d638`, `cdd1362`, `d19ab61`; regression tests `fc0106b`). The latest consent changes still require the user's local test run. No GitHub Actions workflow was triggered.

## Latest implementation — durable Lidarr queue and Home panel theme

- Fixed the Home-screen startup regression in commit `4a217c8`: the deferred Resume button is now configured only after its widget is created.
- Added a dedicated, versioned pending-queue store at `lidarr-pending-queue.json` in the application data directory. Writes use a temporary file, flush/fsync and atomic replacement; malformed or unsupported records are ignored safely.
- Deferred albums are restored in FIFO order on startup and remain idle pending explicit user consent. New discoveries and merged event IDs are persisted; a job is removed from the deferred store only when it leaves the pending queue for active processing. Cancellation puts it back into durable storage. Persistence errors are surfaced in the GUI diagnostics.
- The persisted queue is independent of Lidarr's polling cursor/event deduplication state. This prevents a user-deferred album from depending solely on the next history poll to reappear.
- Restyled the Home-screen pending panel, label frame, status text, list selection and Resume button to use Nova Tag's dark theme.
- Added focused tests for queue round-trip/FIFO ordering, clearing completed pending state, corrupt-file handling and invalid-record tolerance.
- This implementation batch is committed on `feature/lidarr-integration` (final GUI implementation commit `4c786e5`). The user subsequently ran the full suite after this queue persistence/theme batch: **444 passed, 10 skipped, 0 failed** in 2.61 seconds. The newer context-aware consent changes are not yet locally validated. No GitHub Actions workflow was triggered.


**Project:** Nova Tag  
**Status:** Near completion — tagging and artwork workflows are complete; Lidarr integration is the final major development milestone  
**Last updated:** 2026-12-28  
**Estimated overall implementation progress:** **94%**  
**Estimated remaining engineering effort:** **5–9 hours**, plus user-led Windows/Lidarr acceptance

## Latest validation milestone — Apple Music cache and full regression suite

- User ran the focused Apple Music/store suite on Windows/Python 3.13: **91 passed, 2 skipped**.
- User ran the complete suite after the queue persistence/theme batch: **444 passed, 10 skipped, 0 failed** in 2.61 seconds.
- The preceding 439/10/1 run had one brittle GUI source assertion; the test was corrected to assert the actual event-to-control lifecycle. No production behaviour needed changing for that test-only issue.
- The 444/10 result validates the durable-queue and panel-theme batch as of commit `4c786e5`; the newer context-aware consent changes are not yet locally validated.
- No GitHub Actions run was triggered.

## Latest validation milestone — 2026-12-28

- User pulled commit `7b50f9b` and ran the complete Windows/Python 3.13 test suite: **432 passed, 10 skipped, 0 failed** in 2.26 seconds. This includes the focused Lidarr tests and the rest of the repository regression suite. The one Windows newline-normalisation test issue was fixed in the test fixture using explicit byte writes; production log-reading behaviour was unchanged.
- No GitHub Actions workflow was triggered. The local full-suite result is the current validation baseline.
- User confirmed the startup consent prompt appeared for Lidarr album 1029 and selected **No**. Nova Tag did not start processing. This verifies the explicit-consent gate on the live Windows installation.
- The Home screen includes a deferred-import panel showing artist, album and Lidarr album ID, plus a dedicated Resume button. The latest batch adds durable persistence so deferred records survive a normal application restart; both Resume controls continue to use the same FIFO queue and consent flag.
- Clarified the MusicBrainz log: the `11 of 12 tracks` figure counts tracks for which MusicBrainz returned structured individual artist-credit data. It is not a scan of embedded MusicBrainz tags and does not mean one file is missing tags.

## Latest Lidarr readiness, consent and cancellation work — 2026-12-28

- User-confirmed source-mode wake acceptance remains valid: Lidarr can wake the running app or launch it through the logged-in user's scheduled task. The portable EXE must still be validated separately.
- The first live album attempt exposed a false readiness prerequisite: the integration waited for MusicBrainz album and track IDs on every file. This contradicted the agreed rule and could block processing indefinitely even when the album files had settled.
- Improved the readiness gate again: Nova Tag now snapshots the complete album folder, including nested files and artwork, and reads the actual embedded metadata from every MP3, M4A and FLAC track using Mutagen. The signature includes all ordinary tag fields, including any MusicBrainz fields that happen to be present, but requires none of them. A change to embedded track metadata or the file itself resets the quiet timer; after **3 uninterrupted seconds with no observed metadata/file changes**, processing proceeds. A 15-minute safety timeout remains only for folders that continue changing.
- Added regression coverage proving that multiple MusicBrainz fields are accepted without a completeness check, albums with no MusicBrainz fields proceed, actual tag-signature changes are detected even when the file's stat values are unchanged, changes restart the timer, and cancellation interrupts the wait.
- Previously deferred/recovered imports require explicit user consent and remain separate from new imports. If Nova Tag is closed and Lidarr launches it for a fresh import, that new import is automatically processed. If Nova Tag is already open, the GUI asks whether to process the new album now or add it to the queue. Choosing No defers it; Resume applies only to the albums already pending at that moment.
- Added a Cancel processing button for manual and Lidarr album jobs. Cancellation is checked during readiness, album review and staged publishing. FLAC conversion now uses a cancellable hidden FFmpeg process; cancelling removes temporary/validated partial outputs and retains original FLAC sources. During staged metadata publication, the existing rollback restores originals if cancellation is requested.
- All Lidarr jobs remain serialized through one FIFO worker. A cancelled Lidarr import is held for an explicit resume decision on a later launch; it is not automatically restarted in the current session.
- The first validation attempt caught a stale GUI source assertion and a temporary syntax issue; both were corrected. GitHub Actions run #146 passed the full unit and integration suites on Python 3.12, 3.13, 3.14 and 3.15, including the consent, cancellation, quiet-period and cancellable-process regression tests.
- FLAC conversion remains unaccepted on a real Windows album until the user sees the conversion stage and confirms validated ALAC M4A outputs and final metadata writes. Do not infer success from the new cancellation implementation.
- Portable integration still requires final EXE build and clean-folder/relocation acceptance. The BAT launcher is staged under the dedicated `%PROGRAMDATA%\\NovaTagLidarr` folder, independent of the portable EXE location; the scheduled task targets the portable EXE itself.
- Preserve the current Lidarr staging files. The next Windows test must verify both consent paths: closed-app Lidarr launch automatically starts only the fresh import; an import arriving while Nova Tag is already open prompts Process now / Add to queue. Previously deferred albums must remain idle unless explicitly resumed.

## Overall progress

`[███████████████████░]` 94%

The percentage reflects the complete requested product, not just code written. Tagging, static artwork and animated WebP conversion are treated as completed because the user has confirmed they work successfully. Remaining work is concentrated on Lidarr integration, final portable acceptance and release preparation.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Apple Music metadata tagging | 100% | **Complete.** Real albums processed successfully; metadata writes and verification passed. A 12-track run preserved featured artists and genres; a separate 20-track portable run verified all 20 tracks. |
| Static cover retrieval and embedding | 100% | **Complete.** Artwork retrieval, fallback handling and embedding have succeeded in real album processing. |
| Animated cover conversion (WebP) | 100% | **Complete.** User confirms conversion now works 100%. Windows playback verified at 1024×1024, 391 frames and 30 fps. Original MP4 is retained. The conversion pipeline enforces its 20 MB ceiling and validates output. |
| Manual album GUI | 95% | **Functionally complete.** Real copied-album processing succeeded. Timestamped selectable log and Copy log action are implemented; the latest source changes still need a quick local GUI check. |
| Lidarr integration engine | 95% source implementation | Direct API history polling, import recovery/deduplication, the 3-second full-folder quiet period based on embedded tag signatures and file changes (without a MusicBrainz prerequisite), explicit queue consent, cancellable processing, visible progress, one serialized worker and timestamp-based FIFO queue are implemented. The three-second readiness result is persisted before review; cancellation leaves the album visibly pending, pauses automatic queue execution, and requires the user to press Resume. Resumption preserves FIFO order and skips an already-completed quiet check. The earlier quiet-period, consent and cancellation implementation passed the user's complete local test suite (432 passed, 10 skipped); the durable-queue/theme batch later passed 444 tests with 10 skips. The newest context-aware consent change still needs local validation and Windows acceptance. |
| GUI-based Lidarr setup and management | 100% source-mode wake path | User confirmed both running-app wake and closed-app launch from Lidarr Test. LocalService-to-interactive-session handoff works. Portable EXE acceptance remains outstanding. |
| Portable Windows packaging | 92% | Existing one-folder portable and single-EXE bootstrap checks passed. The Lidarr Custom Script is bundled, frozen task registration targets the portable EXE with `--lidarr-wake`, and the service launcher is staged in ProgramData independently of the EXE folder. Final build, clean-folder and relocation acceptance remain. |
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
- Apple Music lookups now use a persistent per-user cache under `AppleMusicCache`: exact request URL identity for successful catalogue JSON, and resource URL identity for downloaded metadata/static artwork bytes. Cache writes are atomic, corrupt or mismatched entries are ignored, and entries expire after 30 days, matching the MusicBrainz cache lifetime. Static catalogue artwork is reused by URL; validated animated MP4 masters are cached by storefront and Apple collection ID and reused before requesting a new motion stream. Existing legacy motion masters are migrated into the new cache after validation. Only successful non-empty responses are saved; failures are not cached as successful results.
- Added `tests/store/test_apple_music_cache.py` for URL identity, successful-response reuse, failed-request exclusion, static artwork reuse, animated-master identity and 30-day expiry. Existing download and motion-artwork tests now isolate the persistent cache. The artist-credit coverage log now explicitly states that its count is not an embedded-tag check. The user subsequently validated the Apple Music cache changes with 91 focused passes and included them in the 440-pass full-suite run.
- Direct API monitoring is the default while Nova Tag is open. It polls Lidarr's `/api/v1/history/since` endpoint every 30 seconds, filters successful import events, groups track-import events by album, checks Lidarr's `statistics.trackFileCount` against `statistics.trackCount` to avoid starting with a partial import, cross-checks the returned path count against Lidarr's track-file count, and resolves the album's current audio paths through `/api/v1/trackfile?albumId=...`. A persistent high-water mark and event-ID set prevent duplicate handling; successful, manual-review and failed outcomes are acknowledged. A failed album is terminal for that import event and is never automatically retried; the GUI states this explicitly. Artist-credit validation failures identify the affected source track filename as well as its track number. FLAC inspection/conversion failures identify the exact source filename, remove partial M4A outputs from that failed album conversion attempt, and retain every original FLAC. Deferred pending albums are now stored separately and restored across application restarts; active jobs remain recoverable through the unacknowledged Lidarr history event.
- Both polling and the wake trigger feed one GUI processing queue. A single worker handles one album at a time; imports are ordered by the first successful track-import timestamp. Manual and automatic processing are serialized. Each album uses the full-folder 3-second quiet period before the shared review engine is allowed to write metadata. Completion of that gate is persisted against the Lidarr event IDs before review starts, so cancellation and restart do not repeat the quiet period; terminal acknowledgement clears the readiness marker. MusicBrainz IDs are not a prerequisite. Readiness timeouts, processing failures and unexpected exceptions are terminal for the current import event. The event is acknowledged after the attempt so polling cannot create an automatic retry loop or restart the three-second readiness gate.
- Automatic Lidarr processing brings the standard album-processing view to the foreground, fills in the imported folder, shows a live progress indicator and streams the same processing messages into the processing log. Terminal states are explicit: completed, manual edition review required, or failed with diagnostics. Automatic progress and logs are also mirrored into the Lidarr integration log.
- The managed Custom Script is now a wake-only launcher. It calls `schtasks.exe /run /tn "\\NovaTagProcessLidarrImport"`; it does not read or modify music files and does not run the album processor as `LocalService`.
- GUI setup creates a Task Scheduler task that runs visibly in the logged-in Windows user's session. Its task security descriptor grants `NT AUTHORITY\\LOCAL SERVICE` read/execute permission on this one task only. The launched process uses a named mutex/event so an existing GUI receives the wake request instead of opening a duplicate. If the user is logged out, direct API polling catches up when Nova Tag is next opened.
- The GUI monitors Lidarr's Debug and Error log API for Custom Script stdout/stderr and appends newly detected records to the visible integration log. No separate integration backup log is created. Legacy timestamped backups, if present, remain subject to the existing startup-only 30-day cleanup policy.
- User-confirmed Remove integration action. It deletes only the exact `Nova Tag (managed)` Custom Script entry and Nova Tag's own scheduled task; other Lidarr notifications and music files are untouched.
- Readiness gate: does not require any MusicBrainz tag or other specific tag to be present. It snapshots every regular album file recursively (audio, artwork and nested files) and reads every track's embedded metadata through Mutagen. Changes to tag values, file size/timestamps, additions or removals reset the timer. If a track's tags cannot be parsed, the GUI reports that and continues monitoring that file's size/timestamps rather than treating missing MusicBrainz fields as a failure. After 3 uninterrupted seconds without an observed metadata/file change, processing proceeds.
- After readiness, Nova Tag checks every supported audio file in the complete album folder for at least one embedded MusicBrainz field of any type. No particular identifier is required. If any file has no MusicBrainz field, its filename is written to the GUI log and a modal **Continue / Cancel** confirmation asks whether to proceed. Files whose tags cannot be read are listed separately and included in the same confirmation. Continue proceeds; Cancel stops the attempt and leaves the import available for explicit resume. If every file has at least one MusicBrainz field, no popup is shown.
- Lidarr connection, setup and script diagnostics are written directly into the visible GUI log; Copy log copies that complete display. No broad music-folder or runtime permissions are granted to the Lidarr service account.
- The Lidarr integration page is contained in a scrollable view so its script path, setup explanation and controls remain reachable on short windows; standard button spacing is retained.
- Manual album window diagnostic log with timestamps and Copy log action.
- Shared timestamp formatter; multiline tracebacks are timestamped line by line. Clipboard failures are reported visibly. API keys are excluded from Lidarr logs.

### Still to validate or complete
- Automated validation before the latest queue persistence/theme batch: user ran the full suite with 440 passed and 10 skipped. The user confirmed the dark Home panel now looks correct and ran the full suite with 444 passed, 10 skipped. The earlier album had been deferred before durable persistence existed, so it was not recoverable. The newer consent-policy changes still require local validation.
- Install and test the managed integration. Confirm the space-free launcher is created with LocalService read/execute-only access, Lidarr's `LocalService` identity can trigger only the Nova Tag scheduled task, the task wakes the existing GUI without opening a duplicate, and the GUI displays the Custom Script's Debug/Error output.
- Verify Task Scheduler's current-user interactive-session behavior on the actual Windows installation, including the expected catch-up behavior after Nova Tag is closed and reopened.
- Run the updated focused monitor/scheduler/connection/integration and GUI code-integrity tests, including the embedded-tag-signature three-second gate, first-import timestamp/FIFO ordering, visible processing, the distinction between closed-app Lidarr wake auto-processing, already-open GUI consent prompts, deferred-queue isolation, cancellation and manual/automatic serialization; then run the repository's full Python tests, lint/type/style checks and packaging/code-integrity validations.
- Confirm the history API event shape and track-file lookup on Lidarr 3.1.6.5079; verify event grouping, persistent deduplication, FIFO ordering across multiple imports, retry after a readiness timeout and recovery after an interrupted run.
- Verify that the automatic processing view is raised and focused, that selection dialogs are visible, and that logs/progress/terminal states are understandable without opening the integration diagnostics page.
- On a disposable album, confirm the FLAC conversion stage actually runs, every FLAC produces a validated ALAC M4A, metadata writes are verified on every output, and any conversion/tagging error is shown instead of being mistaken for completion. Failures must name affected tracks, state the cause, stop, and never automatically retry.
- Confirm that every audio file is checked for any MusicBrainz field, without requiring a specific field; albums with all files tagged proceed without a popup, while any missing/unreadable file is named in the GUI log and triggers Continue / Cancel. Verify Continue, Cancel/pending resume, embedded-tag changes even without stat changes, and artwork/file changes restarting the timer. Once the quiet period has passed for an import event, later processing failures must not restart it.
- Only after these checks pass, run one real test album through Lidarr using a disposable/staged copy. Verify event handling, processing, GUI diagnostics, repeat-event behavior and safe failure/review outcomes.
- Do not move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically.

**Consent rule:** a fresh import that launches a closed Nova Tag instance via Lidarr is automatically processed. A fresh import arriving while Nova Tag is already open prompts **Process now / Add to queue**. Previously deferred or cancelled albums always require explicit resume consent. Confirm the three-second quiet gate and cancellation behaviour before another real album acceptance run.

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
| Validate direct history polling, recovery, FIFO queue ordering and visible GUI processing | 1–2 hours |
| Validate managed registration/removal and LocalService scheduled-task trigger | 0.5–1.5 hours |
| Verify interactive task launch, single-instance wake and user-session file access | 0.5–1.5 hours |
| Real Lidarr staging test: event payload, file settling, processing, repeat events, logging and safe outcomes | 2–3 hours |
| Resolve any issues found during the real Lidarr test and update guidance | 1–2 hours |
| One consolidated portable build, clean-folder launch and final Windows acceptance | 1–2 hours |
| Final release notes, checksum and controlled beta preparation | 0.5–1 hour |
| **Total** | **5–9 hours** |

These are engineering estimates, not elapsed calendar time. User-led testing and any delays caused by Windows service permissions are additional elapsed time; substantial defects may change the estimate.

## Next objectives

1. Pull the latest source and run the focused deferred-queue tests plus the full suite. Confirm the deferred album survives a restart and is restored in the Home panel.
2. Confirm the dark-themed panel displays the album and the Resume control is visible/enabled; do not click Resume until explicitly ready to process.
3. Keep the existing successful Lidarr API, Custom Script and wake-task checks as accepted; next focus on event-history recovery, duplicate suppression and the full-folder three-second readiness gate.
4. Verify event history and track-file lookup on the actual Lidarr instance, including duplicate suppression and restart recovery.
5. On a disposable copy, confirm that the readiness monitor observes actual embedded metadata changes and proceeds after 3 seconds of stability without requiring any particular MusicBrainz fields.
6. Only after all checks pass, explicitly invite the user to run one disposable test album through Lidarr.
7. Review the GUI log and confirm end-to-end event handling, processing and safe outcomes.
8. Fix any concrete integration issues, then perform one consolidated portable build, clean-folder Windows acceptance, checksum verification and controlled beta release.

## Testing and CI status

- Previous Python unit/integration matrix and Windows portable build/startup smoke test passed on the feature implementation.
- Real Windows album processing passed for a copied 20-track album.
- Animated WebP Windows playback and output validation passed; user confirms the feature now works fully.
- The user ran the complete Windows/Python 3.13 test suite after the GUI startup fix: **440 passed, 10 skipped, 0 failed** in 2.68 seconds. The new deferred-queue persistence tests and dark-panel GUI changes are committed but await the next local run. This includes coverage for direct history polling, album track-file resolution, cursor persistence/acknowledgement/retry, scheduled-task registration/removal, the shared import-processing adapter, terminal failure handling, per-track diagnostics, partial-conversion cleanup, persisted one-time readiness, explicit cancellation-resume, cancellable network lookups, embedded-tag-signature readiness and the missing-MusicBrainz Continue / Cancel flow. GUI cancellation feedback now interrupts the waiting worker promptly during Apple catalogue discovery, metadata/artwork downloads and MusicBrainz enrichment; the underlying read-only request may finish in its daemon lookup thread. FFmpeg conversion uses its cancellable subprocess path. Windows acceptance is still required. Static review found and corrected a failure-recovery defect: non-timeout processing errors previously left an event in the in-memory in-flight set. The monitor retry test now exercises poll → in-flight deduplication → retry → rediscovery. No GitHub Actions run is attached to the latest commit; the local checkout is required to execute pytest and Windows-specific acceptance.
- No new CI run is required for this status update or branch promotion. GitHub Actions is now manual-dispatch only; source commits no longer start a workflow automatically. Prefer focused local validation and run the matrix only at a consolidated milestone. The available manual-dispatch connector action is not exposed here, so the corrected test will be validated with the next user-side/local test pass rather than another automatic push run.

## Product and safety requirements

Nova Tag remains a straightforward Windows desktop application with two user-facing modes:
1. **Manual tagging:** select an album folder, preview the match, process it and resolve edition ambiguity in the GUI.
2. **Lidarr integration:** discover/connect to Lidarr, configure and validate the integration, inspect permissions and enable post-import processing without manual code or configuration editing.

The application should discover Windows service details and paths automatically wherever possible, guiding the user only when a specific permission or folder action genuinely requires intervention. Lidarr runs only the wake task as LocalService; album processing runs in the logged-in user's session. Both modes use the same processing engine and persistent approval/completion state.

The GUI must never move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically. A Lidarr import event is not proof that metadata writes have finished; Nova Tag must wait until the complete album folder has remained unchanged for 3 seconds before processing. MusicBrainz identifiers are not a prerequisite.

## Licence

The public repository is licensed under the **MIT License**. Commercial and noncommercial use, modification, redistribution, sublicensing and sale are permitted, subject to preserving the copyright and permission notice.

## Development and CI policy

Keep GitHub activity to the minimum needed. Batch source updates, avoid unnecessary workflow runs and large artifact downloads, and do not rebuild the portable EXE during routine source development. Run focused tests locally and reserve the consolidated Windows build for final acceptance.



## GUI startup syntax regression (2026-12-28)

- Fixed a malformed line in `src/apit/gui.py` that concatenated the controls-frame creation, packing call, and Preview button creation, preventing Nova Tag from launching.
- Added `tests/test_gui_syntax.py` to parse the GUI module as Python during the test suite, so a syntax error in this entry point is caught before release.
- User-reported Windows launch failure is not considered resolved until the user pulls the fix and confirms the GUI opens.
- Local Windows validation pending; no GitHub Actions workflow was triggered.


## Zero-skip test policy (2026-12-28)

- Removed the opt-in integration-test gate: tests marked `integration` now run during the normal `python -m pytest` invocation.
- Replaced FFmpeg/FFprobe PATH-only lookup in media integration tests with Nova Tag's managed dependency resolver. Missing required media tools now fail with an actionable installation message instead of skipping real conversion/readback coverage.
- Removed the Windows symlink-privilege-dependent test; deterministic reparse-point detection remains covered through a mocked Windows reparse-point attribute, so the security behavior is tested on all Windows configurations without requiring Developer Mode or elevated privileges.
- Added a pytest session guard that turns any unexpected skipped test into a failing test-suite result and prints the skipped test IDs.
- Reviewed the test tree for skip markers and skip calls; no intentional skip branches remain in the test suite. External Apple/iTunes integration checks now run as part of the default suite and will report network/API problems as failures rather than silently being excluded.
- Local Windows validation is pending. Do not treat this change as verified until the user pulls it and receives a result of zero skipped tests. No GitHub Actions workflow was triggered.


## Zero-skip test validation follow-up (2026-12-28)

- User ran the standard Windows/Python 3.13 suite after the zero-skip changes: **459 passed, 1 failed, 0 skipped**. GUI `py_compile` also passed.
- The sole failure was a stale FFprobe assertion in the real M4A round-trip test. The test assumed FFprobe always returns only the first value of a multi-value MP4 atom; the user's installed FFprobe correctly returned both values joined with semicolons. The independent atom-level assertions already verify the full ordered values.
- Updated the FFprobe assertion to accept both documented output shapes (first value only or semicolon-joined values), retaining the strict atom-level verification of every artist and genre value. Commit: `b58d08f`.
- Awaiting one rerun of the full local suite. No GitHub Actions workflow was triggered.


## Zero-skip test suite verified (2026-12-28)

- User reran the standard Windows/Python 3.13 test suite after the FFprobe compatibility correction: **460 passed, 0 failed, 0 skipped** in 3.60 seconds.
- The GUI source syntax compilation had also passed in the preceding user run.
- Next acceptance step: launch `Start_Nova_Tag.bat` and confirm the GUI opens without a traceback. After that, manually process the current Avicii staging/test album as planned. Do not start the next Lidarr-triggered automatic album test until the manual album run is reviewed.
- No GitHub Actions workflow was triggered.


## First live GUI album acceptance passed (2026-12-28)

- User launched `Start_Nova_Tag.bat`; the GUI ran a complete manual album-processing job for `Sustance — Perceived Connections` (12 tracks) from `E:\\Navidrome\\Music Control\\Sustance\\2023 - Perceived Connections`.
- Apple Music edition matching selected the USA 2023 edition with a 100.0/100 score; all 12 track titles/positions and comparable durations matched.
- All 12 FLAC tracks converted to ALAC M4A. Conversion outputs passed validation; the application then deleted the original FLAC files, as recorded in the run log.
- Metadata was applied to temporary copies, verified, and published. The application reported successful verification of metadata, artist tags, explicitness and embedded artwork on all 12 M4A tracks. Album finalization completed and filenames were updated.
- MusicBrainz returned fewer individual artists for track 3 than the existing metadata; the richer existing artist list was retained. The Nova Tag artist policy expanded structured artist credits on six tracks.
- Apple Music static artwork was retrieved successfully using the 10,000px request after the 100,000px request returned HTTP 400. No animated artwork was available for this edition; static embedded artwork remained.
- User-visible run ended with `Album processing completed successfully`; manual log was copied to clipboard.
- Remaining acceptance: user review of the resulting album, then a separate genuine Lidarr-triggered import to verify the automatic wake/queue flow. No Actions run.


## Apple Music cache log-noise reduction (2026-12-28)

- Reduced the repetitive successful Apple Music catalogue cache-hit message from INFO to DEBUG. Cache behaviour, cache keys, expiry and error reporting are unchanged.
- The conversion-quality selector remains planned but is not yet implemented. It must not be treated as available until the GUI preference, persistent setting, AAC encoder path, codec validation, manual/Lidarr propagation and tests are committed together.
- No GitHub Actions workflow was triggered.


## Conversion Quality selector implementation (2026-12-28)

- Added the GUI **Conversion Quality** dropdown with **AAC M4A 400 kbps** as the default and **ALAC M4A** as the lossless alternative.
- The selected value is saved under the application's per-user data directory in conversion-quality.json and restored on the next launch. Invalid or missing settings safely fall back to AAC 400 kbps.
- The same selection is captured and passed into both manual album processing and the Lidarr import worker. Existing M4A files are not re-encoded; the setting affects FLAC conversion only.
- Extended the existing FLAC conversion path rather than creating a second pipeline. AAC uses FFmpeg's AAC encoder at 400 kbps; ALAC retains the existing lossless encoder.
- FFprobe now checks the actual output codec against the selected quality (AAC or ALAC), in addition to the existing duration, sample-rate, channel-count and embedded-cover checks. The existing album-wide validation gate remains in place: no FLAC source is deleted until every converted track has validated.
- Added tests for AAC command settings, AAC codec validation/source retention on mismatch, and saved preference default/load/save/fallback behaviour.
- The code has been committed to feature/lidarr-integration. Local Windows validation is pending; do not treat the feature as accepted until the user pulls it, runs the full zero-skip test suite, and confirms the GUI displays and remembers the selection. Then perform one disposable album acceptance for each output quality before the next Lidarr-triggered album test.
- No GitHub Actions workflow was triggered.

