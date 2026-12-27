# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27  
**Estimated overall implementation progress:** approximately 55%  
**Estimated remaining engineering effort:** approximately 30–45 hours, excluding external acceptance testing and any newly discovered defects

## Purpose

Nova Tag is a Windows desktop application for reviewing and applying Apple Music catalogue metadata to music albums. It is intended to provide a straightforward standalone workflow and an optional Lidarr post-import integration, using the same processing engine.

## Current milestone

**Portable Windows build and animated-artwork size-control implementation are in place on the current feature branch.** The current branch's CI has passed:
- Prek checks.
- Unit and integration test suites on Python 3.12, 3.13, 3.14 and 3.15, including the real FFmpeg animated-WebP encoder integration test.
- Windows one-folder portable build, including bundled FFmpeg/FFprobe and a GUI startup smoke test.

These CI results validate the current implementation and build pipeline; they do not replace acceptance testing on a clean Windows PC or with real Apple Motion artwork.

## Current implementation

- Desktop GUI and command-line entry points are present.
- Album discovery and Apple Music catalogue matching are implemented.
- MP3 and MP4/M4A metadata reading and writing are implemented.
- Structured metadata handling, artwork retrieval, and animated artwork processing are present.
- Animated WebP conversion starts lossy at quality 80 and retries with increased encoder effort, lower quality and reduced resolution as needed.
- The animated WebP hard ceiling is 20,000,000 bytes. The short edge is never reduced below 640 px unless the original source is already smaller; smaller sources are not upscaled.
- Animated WebP candidates are checked for size, canvas dimensions, frame count, per-frame timing, duration, infinite looping, transparency and RIFF structure before installation. Failed candidates are temporary and do not replace existing valid artwork; the original MP4 is retained.
- FFmpeg dependency discovery checks dependencies bundled inside or beside a frozen portable app before checking the per-user managed install and system PATH.
- A PyInstaller one-folder build spec, pinned build tool, and Windows build workflow are present. The Windows CI build has produced the GUI executable, bundled FFmpeg/FFprobe and passed a startup smoke test.
- Frozen GUI startup locates bundled Tcl/Tk resources and places application state in `RuntimeData` beside the executable by default.
- Automated coverage includes retry and cleanup behaviour, the 640 px short-edge floor, odd-aspect-ratio dimension rounding, timeout handling, preservation of previous output and original MP4, and a real FFmpeg encoder integration test.
- Core MusicBrainz enrichment and Lidarr event-handling components are present. End-user Lidarr setup and operation through the main GUI still require completion and acceptance.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- Windows launch scripts and dependency configuration are included.

These are implementation statements, not a claim that every feature has passed end-to-end acceptance testing.

## Remaining objectives

1. Complete controlled Windows acceptance testing of animated WebP with real Apple Motion artwork, including oversized-output retries, transparency, timing, failure handling and the final bundled FFmpeg/FFprobe.
2. Independently verify metadata writes against real serialized MP3 and MP4/M4A files, using an independent reader and keeping live-library writes disabled until verification passes.
3. Complete controlled Windows acceptance testing of the standalone GUI workflow.
4. Complete GUI-based Lidarr setup and management so end users do not need scripts, Python, or development tools.
5. Validate Lidarr event handling, process identity, permissions, runtime availability, and metadata-settling behaviour in a controlled staging environment.
6. Download and test the Windows build artifact on a clean Windows machine; verify GUI startup, RuntimeData, and bundled FFmpeg/Tcl/Tk outside the CI runner.
7. Perform final release-readiness and privacy checks.

## Next objective

Complete a controlled Windows acceptance run of animated WebP using a real Apple Motion asset and the bundled portable FFmpeg/FFprobe. Keep live-library writes disabled. After that, prioritise independent metadata round-trip verification before expanding unattended processing.

## Safety and release status

Do not treat the current source snapshot as a stable release or use it for unattended processing of a personal music library. Keep live-library writes disabled until the required independent verification and Windows acceptance checks pass.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
