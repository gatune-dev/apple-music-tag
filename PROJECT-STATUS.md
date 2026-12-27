# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **58%**  
**Estimated remaining engineering effort:** **24–38 hours**, plus user-side Windows acceptance and any defects discovered during real-world testing

## Overall progress

`[███████████▋░░░░░░░░]` 58%

The estimate reflects implementation maturity across the complete requested product, not the percentage of files written. Automated tests and successful packaging are useful evidence, but do not count as real Windows or personal-library acceptance.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Audio metadata tagging and Apple Music matching | 100% | **Finalised for the current project scope.** Do not treat metadata verification as an active development priority. Revisit only if a concrete new defect is demonstrated. |
| Animated Apple Music artwork | 85% | Retrieval/conversion and automated validation implemented; real Apple Motion acceptance on Windows remains. |
| Windows portable packaging | 90% | Portable one-folder build produced successfully with bundled dependencies and GUI startup smoke test; user-side Windows acceptance remains. |
| Standalone GUI workflow | 65% | Main workflow exists; Windows acceptance and usability polish remain. |
| Lidarr integration engine | 65% | Event handling and settling logic exist; staging acceptance remains. |
| GUI-based Lidarr setup and management | 25% | Substantial work remains to make discovery, configuration, permissions, testing and operation comfortable from the main GUI. |
| Release readiness and final privacy review | 20% | Not release-ready. |

## Current milestone

**Windows portable validation and animated-artwork acceptance.**

The current feature branch has a successful Windows portable build. The artifact is named `NovaTag-Windows-Portable`, is approximately 144 MB, and contains a portable application folder with `NovaTag.exe` and bundled dependencies. It is not a single-file executable and is not a stable release.

The successful build completed its GUI startup smoke test. The artifact is temporary and expires on **2027-01-03**. User-side validation is still required.

The animated WebP implementation currently includes:
- Conversion with a 20,000,000-byte (20 MB) hard ceiling.
- Retry strategy using increased encoder effort, reduced quality and reduced resolution when needed.
- A 640 px minimum short edge, unless the original source is already smaller; smaller sources are not upscaled.
- Validation of size, canvas dimensions, frame count, per-frame timing, duration, infinite looping, transparency and RIFF structure before installation.
- Preservation of the original MP4 and any previous valid WebP if conversion attempts fail.
- Automated FFmpeg integration tests for square and non-square output, plus retry, timeout, cleanup and preservation tests.

These automated checks do not replace testing with real Apple Motion artwork on the user's Windows PC.

## Current implementation

- Desktop GUI and command-line entry points are present.
- Album discovery and Apple Music catalogue matching are implemented.
- Audio metadata reading and writing are considered finalised for the current scope.
- Artwork retrieval and animated artwork processing are implemented, subject to real-world Windows acceptance.
- A PyInstaller one-folder Windows portable build bundles FFmpeg/FFprobe and has passed a GUI startup smoke test.
- Frozen GUI startup locates bundled Tcl/Tk resources and places application state in `RuntimeData` beside the executable by default.
- Core MusicBrainz enrichment and Lidarr event-handling components are present.
- End-user Lidarr setup and operation through the main GUI still require completion and acceptance.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- `Start_Nova_Tag.bat` remains the temporary one-click development launcher and stays in the official repository until the full portable release makes it unnecessary.

## Remaining objectives and estimated effort

| Objective | Estimated engineering effort |
|---|---:|
| Windows acceptance of portable GUI and dependencies | 1–2 hours |
| Validate real Apple Motion artwork, oversized retries, transparency, timing and failure handling on Windows | 2–4 hours |
| Complete standalone GUI Windows acceptance and usability fixes | 3–5 hours |
| Complete GUI-based Lidarr setup and management | 8–12 hours |
| Validate Lidarr event handling, process identity, permissions, runtime availability and metadata-settling in staging | 5–8 hours |
| Clean-PC portable build acceptance and release/privacy checks | 3–7 hours |
| **Total** | **22–38 hours** |

Estimates are engineering time, not elapsed calendar time. They may change when acceptance testing exposes defects.

## Next objectives

1. **Windows validation:** run the existing portable build in the ignored local preview folder, confirm GUI navigation, bundled FFmpeg/FFprobe discovery, normal shutdown and basic usability.
2. **Animated artwork acceptance:** use a copy of a real Apple Motion video asset outside the live music library. Validate retrieval/input, animated WebP output, 20 MB ceiling, transparency, timing, retries and failure preservation.
3. **Lidarr integration:** complete the GUI-based setup and management experience, including automatic discovery, service identity, folder access, permissions, configuration and a clear test result.
4. **Portable application usability:** address issues found during Windows acceptance, then validate the packaged application from a clean location.
5. **Release readiness:** perform final privacy, packaging and controlled staging checks.

## Safety and release status

Do not treat the current source snapshot or temporary CI artifact as a stable release. Do not run unattended processing against a personal music library during acceptance. Use copies and a staging location for tests.

Audio metadata tagging is considered finalised for the current scope. Do not reopen it as a priority based solely on earlier suspected defects; Lidarr interference was identified as the cause of the previously observed apparent tagging issue. Report and investigate only a concrete, reproducible new problem.

## Development and CI policy

Keep GitHub activity to the minimum needed. Workflows are configured for manual dispatch on the development branch to avoid automatic CI bursts. Do not trigger repeated workflow runs, broad scans or unnecessary pushes. Prefer local validation and consolidate changes before any necessary remote update.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
