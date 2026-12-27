# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** **55%**  
**Estimated remaining engineering effort:** **28–45 hours**, plus time for user-side Windows acceptance tests and any newly discovered defects

## Overall progress

`[███████████░░░░░░░░░] 55%`

The estimate reflects implementation maturity across the complete requested product, not the percentage of files written. Automated tests and CI are useful evidence, but do not count as real Windows or personal-library acceptance.

## Milestones

| Milestone | Progress | Current state |
|---|---:|---|
| Core metadata engine and Apple Music matching | 75% | Implemented; independent real-file verification remains |
| Animated Apple Music artwork | 85% | Retrieval/conversion and automated validation implemented; real Apple Motion acceptance remains |
| Windows portable packaging | 85% | CI artifact built; clean-PC acceptance remains |
| Standalone GUI workflow | 65% | Main workflow exists; Windows acceptance and usability polish remain |
| Lidarr integration engine | 65% | Event handling and settling logic exist; staging acceptance remains |
| GUI-based Lidarr setup and management | 25% | Still a substantial outstanding milestone |
| Release readiness and final privacy review | 20% | Not release-ready |

## Current milestone

**Portable Windows build and animated-artwork size-control implementation are in place on the current feature branch.** The latest feature-branch commit (`4ea799cb`) passed:
- Prek checks.
- Unit and integration test suites on Python 3.12, 3.13, 3.14 and 3.15, including real FFmpeg animated-WebP encoder integration tests for square and non-square output.
- Windows one-folder portable build, including bundled FFmpeg/FFprobe and a GUI startup smoke test.
- Git-ignore validation changes for local-only preview and safe-copy folders.

A Windows portable artifact is available from the successful CI run for a limited time. It is a CI build, not yet a release candidate. The artifact still needs clean-PC acceptance.

These CI results validate the implementation and build pipeline; they do not replace acceptance testing with real Apple Motion artwork or on a clean Windows PC.

## Current implementation

- Desktop GUI and command-line entry points are present.
- Album discovery and Apple Music catalogue matching are implemented.
- MP3 and MP4/M4A metadata reading and writing are implemented.
- Structured metadata handling, artwork retrieval, and animated artwork processing are present.
- Animated WebP conversion starts lossy at quality 80 and retries with increased encoder effort, lower quality and reduced resolution as needed.
- The animated WebP hard ceiling is **20,000,000 bytes (20 MB)**. The short edge is never reduced below 640 px unless the original source is already smaller; smaller sources are not upscaled.
- Animated WebP candidates are checked for size, canvas dimensions, frame count, per-frame timing, duration, infinite looping, transparency and RIFF structure before installation. Failed candidates are temporary and do not replace existing valid artwork; the original MP4 is retained.
- FFmpeg dependency discovery checks dependencies bundled inside or beside a frozen portable app before checking the per-user managed install and system PATH.
- A PyInstaller one-folder build spec, pinned build tool, and Windows build workflow are present. The Windows CI build has produced the GUI executable, bundled FFmpeg/FFprobe and passed a startup smoke test.
- Frozen GUI startup locates bundled Tcl/Tk resources and places application state in `RuntimeData` beside the executable by default.
- Automated coverage includes retry and cleanup behaviour, the 640 px short-edge floor, odd-aspect-ratio dimension rounding, timeout handling, preservation of previous output and original MP4, and real FFmpeg encoder integration tests.
- Core MusicBrainz enrichment and Lidarr event-handling components are present. End-user Lidarr setup and operation through the main GUI still require completion and acceptance.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- Windows launch scripts and dependency configuration are included. `Start_Nova_Tag.bat` is the current one-click development launcher and remains part of the official repository until the full portable release makes it unnecessary.

These are implementation statements, not a claim that every feature has passed end-to-end acceptance testing.

## Remaining objectives and estimated effort

| Objective | Estimated engineering effort |
|---|---:|
| Validate real Apple Motion artwork, oversized retries, transparency, timing and failure handling on Windows | 2–4 hours |
| Independently verify metadata writes against real serialized MP3 and MP4/M4A files | 6–9 hours |
| Complete standalone GUI Windows acceptance and usability fixes | 3–5 hours |
| Complete GUI-based Lidarr setup and management | 9–13 hours |
| Validate Lidarr event handling, process identity, permissions, runtime availability and metadata-settling in staging | 5–8 hours |
| Clean-PC portable build acceptance and release/privacy checks | 3–6 hours |
| **Total** | **28–45 hours** |

Estimates are engineering time, not elapsed calendar time. They may change when acceptance testing exposes defects.

## Next objective

1. Complete a safe in-place transition of the existing Windows project folder to the new public repository, preserving the prior Git history locally and keeping temporary copies inside ignored Local-Only folders.
2. Run the portable build and animated-artwork acceptance test on Windows with a real Apple Motion asset. Keep live-library writes disabled.
3. Prioritise independent metadata round-trip verification before enabling any unattended processing.
4. Continue with GUI-based Lidarr setup and controlled staging validation.

## Safety and release status

Do not treat the current source snapshot as a stable release or use it for unattended processing of a personal music library. Keep live-library writes disabled until the required independent verification and Windows acceptance checks pass.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
