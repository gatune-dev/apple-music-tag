# Project Status

**Project:** Nova Tag  
**Status:** Active development — single-EXE bootstrap and release workflow are present; release blocked pending a fresh GitHub test/build run and Windows extraction acceptance  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **67%**  
**Estimated remaining engineering effort:** **16–29 hours**, plus Windows acceptance and beta feedback

## Overall progress

`[█████████████▌░░░░░░]` 67%

Progress reflects implementation maturity across the complete requested product. Code added but not yet validated in the Windows portable application is not counted as accepted functionality.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Audio metadata tagging and Apple Music matching | 100% | **Finalised for the current project scope.** Not an active development priority; revisit only for a concrete new defect. |
| Animated Apple Music artwork | 95% | Real Windows portable acceptance passed on a copied 20-track album. Animated WebP quality was inspected and approved by the user; original MP4 retained. |
| Windows portable packaging | 90% | One-folder portable build launched and completed a full copied-album run on Windows. Single-EXE bootstrap and extraction tests are present in source, but this new packaging path has not yet passed a fresh GitHub run or Windows acceptance. |
| Standalone GUI workflow | 80% | Manual album workflow passed a real portable test. Two-mode home screen implemented; console suppression awaits rebuilt-app confirmation. |
| Lidarr integration engine | 70% | Event adapter, file-settling logic and portable headless invocation path implemented. Actual service identity, permissions and real staging acceptance remain. |
| GUI-based Lidarr setup and management | 40% | Two-mode navigation, standard local config discovery, authenticated API test and managed script-path handoff implemented. Full setup wizard and automation controls remain. |
| Release readiness | 25% | Release workflow and EXE packaging are prepared, but the latest source commit has no GitHub checks; a fresh Windows test/build and extracted-app acceptance are still required. |

## Current milestone

**Prepare the first public portable beta while continuing the user-friendly Lidarr integration.**

The portable build has passed initial real-world Windows acceptance:
- GUI opened without error and remained responsive.
- A copied 20-track album completed successfully.
- Metadata was written and verified for all 20 tracks.
- Embedded artwork and metadata checks completed.
- Animated Apple Music artwork was retrieved and converted.
- `cover-animated.webp` was generated and validated; the user inspected it and confirmed acceptable visual quality.
- `cover-animated-original.mp4` was retained.
- Album finalisation completed successfully.

The processing log showed the 100000px Apple catalogue artwork request failed with HTTP 400, then the 10000px fallback succeeded. This successful fallback did not prevent album completion.

## Recent implementation changes — pending portable revalidation

### Windows child-process handling
A shared process-launch helper adds Windows `CREATE_NO_WINDOW` to FFmpeg, FFprobe and dependency-detection subprocess calls. Captured output remains available to the GUI log. Explicit creation flags are preserved. Unit tests cover the Windows flag and preservation of caller-supplied flags.

This is not yet a user-accepted fix. Rebuild and re-test the portable app to confirm no Command Prompt windows appear and useful diagnostics remain visible.

### Two-mode GUI and initial Lidarr connection
The GUI opens with two clear choices:
1. **Manual album tagging** — retains the existing preview/process workflow.
2. **Lidarr integration** — opens a discovery and connection screen.

The Lidarr screen:
- Searches standard Windows Lidarr configuration locations.
- Reads the configured port, URL base and API key from the local Lidarr config file.
- Never displays the API key.
- Tests the authenticated `/api/v1/system/status` endpoint asynchronously, keeping the GUI responsive.
- Distinguishes configuration discovery from a successful API connection and reports useful results.
- Shows the managed custom-script path in a portable build and provides a button to copy it for Lidarr's Settings > Connect > Custom Script page.

Unit tests cover configuration discovery, malformed/missing configuration, API-key header use, status parsing and rejected API keys.

### Portable headless Lidarr invocation
The portable build generates a managed `Lidarr Custom Script.bat` beside `NovaTag.exe`. The launcher calls the packaged executable with `--lidarr-event`, rather than depending on a system Python installation or development virtual environment. The executable dispatches the event to the existing Lidarr adapter without opening the GUI and appends stdout/stderr diagnostics to `RuntimeData/lidarr-integration.log`.

This removes the development-only `.venv` assumption from the portable integration path. It still needs a rebuilt portable artifact and an actual Lidarr invocation test under the configured Lidarr process identity.

**Important limitation:** the current GUI connection screen does not yet register the custom script through Lidarr or configure all automation settings. Copying the managed script path is an interim guided handoff, not full setup completion. Service identity and album-folder permissions are not yet proven.

## First public beta distribution

A dedicated Windows beta-release workflow has been prepared. It is intentionally triggered only by:
- A manual workflow dispatch for a temporary build artifact; or
- A version tag matching `v*-beta.*`, which builds, runs the test suite, packages the one-folder portable application inside a single self-extracting Windows EXE, calculates its SHA-256 digest for the release notes, and publishes a GitHub prerelease. When run from a new empty folder, the launcher creates `NovaTag.exe`, `_internal`, `Dependencies`, `RuntimeData`, `PORTABLE-README.txt` and the Lidarr script beside the downloaded launcher, then starts the application. No ZIP download or manual extraction is required.

The intended release asset is one versioned `.exe` only. It embeds the portable application payload and extracts the application folders beside itself on first launch. Source review confirms the bootstrap rejects absolute/traversal paths and refuses to overwrite existing files; its automated tests cover traversal rejection, expected extraction layout and overwrite refusal. These are source-level findings, not a substitute for executing the Windows workflow and testing the actual EXE. A single executable is simpler to distribute; download speed still depends on GitHub and network conditions.

The existing tag `v0.1.0-beta.1` points to the initial packaging-workflow commit. Its first workflow run (52157876030) failed during the test-suite step, so the build and publishing steps were skipped. The two reported test issues (a helper accidentally collected as a pytest test, and a UTF-8 fixture read using the Windows default encoding) have been corrected in the development branch. However, the current branch head `c1af93c3fb1ea9a2516cf6ff709d3e0dc1fc6beb` has zero GitHub check runs and no status checks; the earlier green CI results belong to an older commit and do not validate the current bootstrap. A new manual workflow run and Windows extraction acceptance are required. Static source review of the bootstrap, build script, dependency resolution and workflow found the expected path-traversal rejection, overwrite refusal, staged extraction, executable check, bundled FFmpeg lookup and EXE-only artifact packaging; these checks do not replace execution of the workflow. Do not move the existing tag; use a new beta tag after the corrected source is validated. The existing GitHub Release has no assets and an empty description, and is not a completed beta release.

## Product direction

Nova Tag must remain a straightforward Windows desktop application with two user-facing operating modes:

1. **Manual tagging:** select an album folder, preview the match, process it, and resolve any edition ambiguity in the GUI.
2. **Lidarr automation:** discover/connect to Lidarr, test access, configure the integration, inspect permissions and enable post-import automation without manual code or configuration editing.

The application should discover Windows service details and paths automatically wherever possible, guiding the user only when a specific permission or folder action genuinely requires intervention. Both modes must use the same processing engine and persistent approval/completion state.

The GUI must never move accepted albums into the main Navidrome library or change Lidarr monitoring state automatically. The Lidarr import event is not proof that metadata writes have finished; Nova Tag must wait for file stability before processing.

## Existing implementation

- Desktop GUI and CLI entry points.
- Apple Music catalogue matching, review and approval.
- Audio metadata writing and verification finalised for current scope.
- Animated artwork conversion with a 20 MB hard ceiling, retry strategy, 640 px minimum short edge unless source is smaller, and validation of size, dimensions, frames, timing, duration, looping, transparency and RIFF structure.
- Preservation of the original MP4 and any previous valid WebP on conversion failure.
- FFmpeg integration tests for square/non-square output, retry, timeout, cleanup and preservation.
- PyInstaller one-folder Windows portable build bundling application runtime and FFmpeg/FFprobe.
- Frozen GUI startup discovers bundled Tcl/Tk and stores portable state in `RuntimeData` beside the executable by default.
- Shared GUI/Lidarr album review engine and processing-state store.
- Lidarr custom-script adapter with event parsing, conservative file-settling gate, non-interactive review and distinct NEEDS_REVIEW result.
- GUI-based initial Lidarr discovery and authenticated API connection test.
- Portable headless event dispatch and generated custom-script launcher.
- Windows subprocess console suppression helper.
- Dedicated Windows beta release workflow for a single self-extracting EXE, with SHA-256 recorded in release notes. The bootstrap extraction logic and safety tests are implemented; fresh Windows validation is pending.
- `Start_Nova_Tag.bat` remains in the official repository until the full portable release makes it unnecessary.

## Remaining objectives and estimated effort

| Objective | Estimated engineering effort |
|---|---:|
| Build and verify first public beta EXE; confirm extraction, console suppression and checksum | 1–2 hours |
| Additional animated-artwork edge cases on Windows | 1–3 hours |
| Finish manual GUI usability and acceptance | 1–2 hours |
| Lidarr setup wizard: manual fallback, secure key handling, connection persistence and status | 3–5 hours |
| Register/configure custom script from GUI and validate required Lidarr settings | 2–4 hours |
| Discover actual service identity, permissions, executable/runtime and shared data access | 3–5 hours |
| Real Lidarr staging test: event payload, file stability, idempotency, locking and safe failure | 3–5 hours |
| Clean-location portable acceptance, beta feedback and release/privacy checks | 2–4 hours |
| **Total** | **16–29 hours** |

Estimates are engineering time, not elapsed calendar time. They may change as Windows staging exposes defects.

## Next objectives

1. Run the beta workflow manually on the current feature branch, inspect the test/build result and validate the downloaded EXE from a clean empty folder. Do not retarget the existing `v0.1.0-beta.1` tag; after merging validated code to `main`, publish using a new beta tag.
2. Complete Lidarr setup: manual connection fallback when auto-discovery cannot read a nonstandard configuration; persist connection settings safely; never expose or log the API key.
3. Implement GUI-managed custom-script registration/configuration with clear validation and rollback, or a guided handoff where the Lidarr API does not safely support registration.
4. Discover the actual Lidarr service/process identity and check access to the portable executable, runtime, application data and imported album folders.
5. Distinguish API connection, script invocation, runtime/permission test and actual album-processing validation. A lightweight Test event must never be reported as proof of end-to-end processing.
6. Validate a real Lidarr import using a disposable synthetic album and the actual configured process identity.
7. Rebuild the portable application and verify that child console windows no longer appear while progress and errors remain visible in the main GUI.
8. Complete controlled release and privacy checks.

## Safety and release status

Do not treat the current source snapshot or temporary CI artifact as a stable release. The first beta is for controlled testing only. Do not run unattended processing against a personal music library during acceptance. Use copies and a staging location.

Audio metadata tagging is finalised for the current scope. Do not reopen it as a priority based on the earlier suspected issue; Lidarr interference was identified as the cause of the apparent tagging problem. Investigate only a concrete, reproducible new defect.

## Development and CI policy

Keep GitHub activity to the minimum needed. Development workflows are configured for manual dispatch on the feature branch to reduce automatic CI activity. The beta release workflow runs only on an explicit version tag or manual dispatch. The beta workflow was also added to the default `main` branch so GitHub exposes its `workflow_dispatch` control. Select `feature/animated-webp-size-limit` as the run branch to test the current candidate. The connected GitHub tools available here cannot submit the dispatch itself, so the run must be started in the Actions UI. Do not trigger repeated runs, broad scans or unnecessary pushes. Prefer targeted local validation and consolidate changes before remote updates.

## Development notes

This is the public-facing project status. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs and private development history do not belong in this repository.
