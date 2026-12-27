# Project Status

**Project:** Nova Tag  
**Status:** Active development — not a stable release  
**Last updated:** 2026-12-27

## Purpose

Nova Tag is a Windows desktop application for reviewing and applying Apple Music catalogue metadata to music albums. It is intended to provide a straightforward standalone workflow and an optional Lidarr post-import integration, using the same processing engine.

## Current implementation

- Desktop GUI and command-line entry points are present.
- Album discovery and Apple Music catalogue matching are implemented.
- MP3 and MP4/M4A metadata reading and writing are implemented.
- Structured metadata handling, artwork retrieval, and animated artwork processing are present.
- The animated WebP size-control work is implemented on the current feature branch: lossy quality-80 first pass, progressive compression/quality/resolution retries, a hard 20 MiB limit, and validation of WebP canvas, frame count, per-frame timing, infinite looping, transparency, and RIFF structure.
- FFmpeg dependency discovery now checks dependencies bundled inside or beside a frozen portable app before checking the per-user managed install and system PATH.
- Automated coverage includes retry and cleanup behaviour, the 640 px short-edge floor, preservation of previous output and original MP4, and a real FFmpeg encoder integration test.
- MusicBrainz enrichment and Lidarr integration are implemented.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- Windows launch scripts and dependency configuration are included.

These are implementation statements, not a claim that every feature has passed end-to-end acceptance testing.

## Validation still required

- Keep the complete quality and test workflow green as changes continue.
- Verify metadata writes independently against real serialized MP3 and MP4/M4A files.
- Complete controlled Windows acceptance testing for the standalone GUI workflow and Lidarr integration.
- Complete Windows acceptance testing of animated WebP using the final bundled FFmpeg/FFprobe build, including real Apple Motion artwork and oversized/failure cases.
- Select and implement the final Windows portable packaging/build system, place FFmpeg under the supported `Dependencies/ffmpeg/bin` bundle layout, and verify the resulting app on a clean Windows machine.
- Validate Lidarr event handling, process identity, permissions, runtime availability, and metadata-settling behaviour in a controlled staging environment.
- Complete portable packaging so end users do not need to install Python or development tools.
- Perform final release-readiness and privacy checks.

## Safety and release status

Do not treat the current source snapshot as a stable release or use it for unattended processing of a personal music library. Keep live-library writes disabled until the required independent verification and Windows acceptance checks pass.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
