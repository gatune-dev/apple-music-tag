# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **62%**  
**Estimated remaining engineering effort:** **20–34 hours**, plus further user-side acceptance and any defects discovered during staging

## Overall progress

`[████████████▍░░░░░░░░]` 62%

The estimate reflects implementation maturity across the complete requested product, not the percentage of files written. Automated tests and successful packaging are useful evidence, but do not count as complete end-user acceptance.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Audio metadata tagging and Apple Music matching | 100% | **Finalised for the current project scope.** Do not treat metadata verification as an active development priority. Revisit only if a concrete new defect is demonstrated. |
| Animated Apple Music artwork | 95% | **Real Windows portable acceptance passed** on a copied 20-track album. Animated WebP was generated, inspected by the user and judged good quality; original MP4 retained. Further edge-case acceptance remains. |
| Windows portable packaging | 95% | Portable one-folder build launched successfully on the user's Windows PC, remained responsive, and completed a full copied-album processing run. It is not a single-file executable. |
| Standalone GUI workflow | 75% | Manual album selection and processing succeeded in the portable GUI. Usability polish remains; external command windows appeared during artwork processing and should be suppressed. |
| Lidarr integration engine | 65% | Event handling and metadata-settling logic exist; actual service identity, permissions and staging acceptance remain. |
| GUI-based Lidarr setup and management | 25% | Substantial work remains to make discovery, configuration, permissions, testing and operation comfortable from the main GUI. |
| Release readiness and final privacy review | 20% | Not release-ready. |

## Current milestone

**Move from manual portable acceptance to a fully user-friendly Lidarr workflow.**

The current feature branch has a successful Windows portable build. The artifact is a portable application folder containing `NovaTag.exe` and bundled dependencies; it is not a single-file executable.

The user has now validated the portable build on Windows:
- The GUI opened without an error and remained responsive.
- A copied 20-track album completed successfully through the GUI.
- All 20 tracks had metadata written and verified; embedded artwork and metadata checks completed.
- The Apple Music animated artwork retrieval/conversion completed.
- `cover-animated.webp` was generated and validated; the user inspected the result and confirmed acceptable visual quality.
- `cover-animated-original.mp4` was retained alongside the WebP.
- Album finalisation completed successfully.

The processing log showed the 100000px Apple catalogue artwork request failed with HTTP 400, then the 10000px fallback succeeded. This fallback was successful and did not prevent album completion.

**User-experience issue identified:** several Command Prompt windows appeared during animated-cover processing. Investigate subprocess launch paths and suppress child console windows in the Windows GUI/portable workflow while preserving useful diagnostics in the GUI log. Do not hide actual error reporting.

The animated WebP implementation includes:
- Conversion with a 20,000,000-byte (20 MB) hard ceiling.
- Retry strategy using increased encoder effort, reduced quality and reduced resolution when needed.
- A 640 px minimum short edge, unless the original source is already smaller; smaller sources are not upscaled.
- Validation of size, canvas dimensions, frame count, per-frame timing, duration, infinite looping, transparency and RIFF structure before installation.
- Preservation of the original MP4 and any previous valid WebP if conversion attempts fail.
- Automated FFmpeg integration tests for square and non-square output, plus retry, timeout, cleanup and preservation tests.

## Product direction

Nova Tag must be a straightforward Windows desktop application with two clear operating modes from its main GUI:

1. **Manual tagging:** the user selects an album folder, previews or processes it, and resolves any edition ambiguity in the GUI.
2. **Lidarr automation:** the user connects Nova Tag to their existing Lidarr installation from the GUI, tests the connection and permissions, and enables post-import automation without editing scripts or configuration files manually.

The application should discover Lidarr and relevant Windows service details automatically where possible. It must explain any specific permission or folder action that genuinely requires user intervention. Both modes must use the same processing engine and persistent approval/completion state.

The GUI must not silently move accepted albums into the main Navidrome library or change Lidarr monitoring state. Lidarr's import event is not proof that its metadata writes have finished; Nova Tag must wait for file stability before processing.

## Current implementation

- Desktop GUI and command-line entry points are present.
- Album discovery and Apple Music catalogue matching are implemented.
- Audio metadata reading and writing are considered finalised for the current scope.
- Artwork retrieval and animated artwork processing have passed one real Windows portable album run.
- A PyInstaller one-folder Windows portable build bundles FFmpeg/FFprobe and has passed both GUI startup and a full copied-album processing run on the user's PC.
- Frozen GUI startup locates bundled Tcl/Tk resources and places application state in `RuntimeData` beside the executable by default.
- Core MusicBrainz enrichment and Lidarr event-handling components are present.
- Lidarr event settling currently uses a configurable initial delay and continuous file-stability window.
- The existing Lidarr test event currently verifies runtime data-directory write access only; it is not proof that the actual Lidarr service identity can execute the portable app and process an album.
- End-user Lidarr setup and operation through the main GUI still require substantial implementation and acceptance.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- `Start_Nova_Tag.bat` remains the temporary one-click development launcher and stays in the official repository until the full portable release makes it unnecessary.

## Remaining objectives and estimated effort

| Objective | Estimated engineering effort |
|---|---:|
| Suppress child console windows and verify diagnostics remain visible in GUI | 1–2 hours |
| Additional animated-artwork edge cases on Windows (oversized retry, transparency, timing and failure preservation) | 1–3 hours |
| Complete standalone GUI acceptance and usability polish | 2–4 hours |
| Build GUI-based Lidarr discovery, connection, configuration and management | 8–12 hours |
| Validate actual Lidarr process identity, permissions, runtime availability, shared state and metadata-settling in staging | 5–8 hours |
| Clean-location portable acceptance and release/privacy checks | 3–5 hours |
| **Total** | **20–34 hours** |

Estimates are engineering time, not elapsed calendar time. They may change when staging exposes defects.

## Next objectives

1. **Lidarr GUI experience:** make the main window present two clear choices — manual album processing or Lidarr integration. Build the integration setup/management flow into the GUI rather than requiring users to edit scripts or configuration.
2. **Automatic discovery and diagnostics:** detect the Lidarr URL/API connection, service process identity, executable/runtime access, data directory and album-folder permissions. Present clear status and actionable guidance only when needed.
3. **Safe connection test:** distinguish a successful API connection from a successful custom-script/runtime/permissions test. Never report that album processing was validated when only a lightweight test ran.
4. **Lidarr staging acceptance:** use a disposable synthetic album and the actual configured Lidarr service identity. Verify the event payload, file-settling gate, shared state, idempotency, locks and error reporting.
5. **Windows usability polish:** suppress child console windows during GUI operations while retaining progress and errors in the main window; continue targeted animated-artwork edge-case checks.
6. **Release readiness:** clean-location portable acceptance, final privacy review and controlled staging checks.

## Safety and release status

Do not treat the current source snapshot or temporary CI artifact as a stable release. Do not run unattended processing against a personal music library during acceptance. Use copies and a staging location for tests.

Audio metadata tagging is considered finalised for the current scope. Do not reopen it as a priority based solely on earlier suspected defects; Lidarr interference was identified as the cause of the previously observed apparent tagging issue. Report and investigate only a concrete, reproducible new problem.

## Development and CI policy

Keep GitHub activity to the minimum needed. Workflows are configured for manual dispatch on the development branch to avoid automatic CI bursts. Do not trigger repeated workflow runs, broad scans or unnecessary pushes. Prefer local validation and consolidate changes before any necessary remote update.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
