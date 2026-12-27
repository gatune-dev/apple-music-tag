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
- MusicBrainz enrichment and Lidarr integration are implemented.
- Review/approval state and processing-state persistence are present.
- Automated unit and integration test suites are included.
- Windows launch scripts and dependency configuration are included.

These are implementation statements, not a claim that every feature has passed end-to-end acceptance testing.

## Validation still required

- Re-run the complete quality and test workflow on this public repository.
- Verify metadata writes independently against real serialized MP3 and MP4/M4A files.
- Complete controlled Windows acceptance testing for the standalone GUI workflow.
- Validate animated WebP output for size, animation, timing, looping, transparency, and failure handling.
- Validate Lidarr event handling, process identity, permissions, runtime availability, and metadata-settling behaviour in a controlled staging environment.
- Complete portable packaging so end users do not need to install Python or development tools.
- Perform final release-readiness and privacy checks.

## Safety and release status

Do not treat the current source snapshot as a stable release or use it for unattended processing of a personal music library. Keep live-library writes disabled until the required independent verification and Windows acceptance checks pass.

## Licence

The public repository is licensed under the **MIT License**. Commercial and noncommercial use, modification, redistribution, sublicensing and sale are permitted, subject to preserving the copyright and permission notice.

## Development notes

This status file is the public-facing project summary. Private machine paths, personal library examples, account identifiers, credentials, diagnostic logs, and private development history do not belong in this repository.
