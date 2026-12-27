# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **65%**  
**Estimated remaining engineering effort:** **17–30 hours**, plus Windows acceptance and any defects found during staging

## Overall progress

`[█████████████░░░░░░░]` 65%

Progress reflects implementation maturity across the complete requested product. Code added but not yet validated in the Windows portable application is not counted as accepted functionality.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Audio metadata tagging and Apple Music matching | 100% | **Finalised for the current project scope.** Not an active development priority; revisit only for a concrete new defect. |
| Animated Apple Music artwork | 95% | Real Windows portable acceptance passed on a copied 20-track album. Animated WebP quality was inspected and approved by the user; original MP4 retained. |
| Windows portable packaging | 95% | One-folder portable build launched and completed a full copied-album run on the user's Windows PC. Not a single-file executable. |
| Standalone GUI workflow | 80% | Manual album workflow passed a real portable test. GUI now has an initial two-mode home screen; console suppression implementation awaits Windows revalidation. |
| Lidarr integration engine | 70% | Event adapter, file-settling logic and portable headless invocation path are implemented. Actual service identity, permissions and real staging acceptance remain. |
| GUI-based Lidarr setup and management | 40% | Two-mode navigation, standard local config discovery, authenticated API test and managed script-path handoff are implemented. Full script registration, service diagnostics, settings persistence and automation controls remain. |
| Release readiness and final privacy review | 20% | Not release-ready. |

## Current milestone

**Build a genuinely user-friendly Lidarr connection and automation experience inside the main GUI.**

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
The GUI now opens with two clear choices:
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
The portable build now generates a managed `Lidarr Custom Script.bat` beside `NovaTag.exe`. The launcher calls the packaged executable with `--lidarr-event`, rather than depending on a system Python installation or the development virtual environment. The executable dispatches the event to the existing Lidarr adapter without opening the GUI and appends stdout/stderr diagnostics to `RuntimeData/lidarr-integration.log`.

This removes the development-only `.venv` assumption from the portable integration path. It still needs a rebuilt portable artifact and an actual Lidarr invocation test under the configured Lidarr process identity.

**Important limitation:** the current GUI connection screen does not yet register the custom script through Lidarr or configure all automation settings. Copying the managed script path is an interim guided handoff, not full setup completion. Service identity and album-folder permissions are not yet proven.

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
- `Start_Nova_Tag.bat` remains in the official repository until the full portable release makes it unnecessary.

## Remaining objectives and estimated effort

| Objective | Estimated engineering effort |
|---|---:|
| Rebuild portable app and verify console suppression, headless launcher and GUI diagnostics | 1–2 hours |
| Additional animated-artwork edge cases on Windows | 1–3 hours |
| Finish manual GUI usability and acceptance | 1–2 hours |
| Lidarr setup wizard: manual fallback, secure key handling, connection persistence and status | 3–5 hours |
| Register/configure custom script from GUI and validate required Lidarr settings | 2–4 hours |
| Discover actual service identity, permissions, executable/runtime and shared data access | 3–5 hours |
| Real Lidarr staging test: event payload, file stability, idempotency, locking and safe failure | 3–5 hours |
| Clean-location portable acceptance and release/privacy checks | 2–4 hours |
| **Total** | **17–30 hours** |

Estimates are engineering time, not elapsed calendar time. They may change as Windows staging exposes defects.

## Next objectives

1. Complete Lidarr setup: manual connection fallback when auto-discovery cannot read a nonstandard configuration; persist connection settings safely; never expose or log the API key.
2. Implement GUI-managed custom-script registration/configuration with clear validation and rollback, or a guided handoff where the Lidarr API does not safely support registration.
3. Discover the actual Lidarr service/process identity and check access to the portable executable, runtime, application data and imported album folders.
4. Distinguish API connection, script invocation, runtime/permission test and actual album-processing validation. A lightweight Test event must never be reported as proof of end-to-end processing.
5. Validate a real Lidarr import using a disposable synthetic album and the actual configured process identity.
6. Rebuild the portable application and verify that child console windows no longer appear while progress and errors remain visible in the main GUI.
7. Complete controlled release and privacy checks.

## Safety and release status

Do not treat the current source snapshot or temporary CI artifact as a stable release. Do not run unattended processing against a personal music library during acceptance. Use copies and a staging location.

Audio metadata tagging is finalised for the current scope. Do not reopen it as a priority based on the earlier suspected issue; Lidarr interference was identified as the cause of the apparent tagging problem. Investigate only a concrete, reproducible new defect.

## Development and CI policy

Keep GitHub activity to the minimum needed. Development workflows are configured for manual dispatch on the feature branch to reduce automatic CI activity. Do not trigger repeated runs, broad scans or unnecessary pushes. Prefer targeted local validation and consolidate changes before remote updates.

## Development notes

This is the public-facing project status. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs and private development history do not belong in this repository.
