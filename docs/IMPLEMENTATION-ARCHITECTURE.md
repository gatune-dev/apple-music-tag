# Nova Tag | Enhanced Apple Music Tagging — Implementation architecture blueprint

**Status:** Architecture proposal for the public project. It guides recovery and stabilization of the reviewed implementation in the public workspace.

## 1. Product boundaries

Nova Tag is a Windows-first desktop application for preparing and finalizing album folders before the user moves accepted albums into the main Navidrome library. A GUI and Lidarr custom-script adapter share one application engine and state store.

Deployment assumptions:
- One Windows PC, one current user.
- Lidarr is installed on that same PC and normally triggers Nova Tag after import.
- A lightweight OS-level per-album lock protects accidental overlapping GUI/Lidarr/timer/manual invocations.
- FFmpeg/FFprobe are Nova Tag-managed and installed on demand with user consent. Lidarr itself does not need FFmpeg.
- The app does not automatically move processed albums into the main Navidrome library.
- No automatic permanent backup library; use transaction-scoped rollback material only.

## 2. Layered architecture

### Domain layer — no filesystem, UI or network dependencies
- `Album`, `Track`, `ArtistIdentity`, `ArtistCredit`, `ReleaseCandidate`, `Genre`, `ArtworkAsset`.
- Artist identity and display credit are separate typed concepts. An artist identity has a stable MusicBrainz ID when available; display names and join phrases are preserved as supplied.
- A track's standard ARTIST output is derived by the conditional policy in [ARTIST-CREDIT-POLICY.md](ARTIST-CREDIT-POLICY.md), never by punctuation splitting.
- Metadata values carry provenance (existing file, Apple catalogue, MusicBrainz, user correction) and confidence/validation state where needed.
- Domain validation rejects ambiguous artist identity sets, duplicate track positions and conflicting required values before any file is modified.

### Application layer — orchestration/use cases
- `DiscoverAlbum`: inspect local files and construct a complete album inventory.
- `FindReleaseCandidates`: search Apple catalogue using multiple query strategies.
- `ScoreReleaseCandidates`: compare album identity, track positions, title cores, featured-credit evidence, durations and year.
- `ResolveArtistCredits`: reconcile Apple display text, existing ARTISTS and structured MusicBrainz credits using the conditional policy.
- `PrepareAlbumTransaction`: create a same-volume staging plan and journal.
- `ConvertAudio`: convert FLAC to ALAC in staging only.
- `WriteMetadata`: write all metadata to staged copies.
- `VerifyStagedAlbum`: reopen every staged file and compare required semantics through independent readers.
- `CommitAlbumTransaction`: publish all outputs through journaled filesystem operations.
- `RecoverAlbumTransaction`: inspect journal/fingerprints and deterministically resume or roll back.
- `RecordCompletion`: persist a versioned verification record with SHA-256 hashes only after committed files are reverified.

### Port/adapters layer
- Apple catalogue search/lookup adapter with strict URL, host, redirect, timeout and response-size policy.
- MusicBrainz release-credit adapter with request pacing, bounded responses, validated release IDs and verified local cache.
- MP3 adapter for ID3 read/write and post-save inspection.
- M4A adapter for MP4 read/write, complete atom inventory and duplicate-container detection.
- FFmpeg/FFprobe adapter with version/feature checks, bounded execution, cancellation and diagnostics.
- Image adapter for signature validation, safe decoding and dimension/pixel limits.
- SQLite state adapter for approvals, transaction journal and completion manifest.
- Windows file-lock adapter keyed by canonical album path.
- Tkinter desktop adapter and Lidarr custom-script adapter; neither contains tagging or transaction logic.

Adapters must be replaceable in tests. Network and process boundaries use explicit interfaces so failures can be injected deterministically.

## 3. Album transaction lifecycle

The implementation follows [PROCESSING-TRANSACTION-DESIGN.md](PROCESSING-TRANSACTION-DESIGN.md):
1. Discover and validate all local inputs.
2. Acquire the album lock.
3. Resolve and persist an approved edition if needed.
4. Build the complete output and filename plan; reject all collisions before staging.
5. Copy M4A/MP3 inputs and convert FLAC inputs into a transaction-owned same-volume staging directory.
6. Apply metadata and artwork to staged copies only.
7. Reopen and verify every staged file, including artist policy, lyrics, artwork decode and independent-reader output.
8. Persist PREPARED and a commit plan.
9. Commit with a durable journal, retaining originals in transaction rollback storage.
10. Reopen and verify every final path.
11. Persist COMMITTED/completion hashes and only then clean transaction rollback material.
12. On failure, roll back or enter RECOVERY_REQUIRED; never mark completion.

## 4. Artist-credit decision is a domain service

Implement the exact three-way decision from [ARTIST-CREDIT-POLICY.md](ARTIST-CREDIT-POLICY.md):
- Complete composite ARTIST: preserve exactly.
- Lead-only ARTIST plus multiple structured identities: emit separate ARTIST values in ARTISTS order.
- Ambiguous/incomplete relationship: require manual correction before any conversion or write.

The classifier must not split punctuation. It should use structured identity names and conservative ordered whole-name coverage; ambiguity fails closed. Preserve IDs and distinguish same-named identities with different IDs. If duplicate same-name credits lack IDs and cannot be distinguished, require review.

## 5. Packaging and state compatibility

- Product-facing identity is Nova Tag.
- If a rights-cleared source transfer is used, retain the legacy import namespace and existing state-path behaviour during initial stabilization unless a tested migration is separately approved.
- Preserve the existing `apit` import namespace and `APIT_DATA_DIR` state resolution during initial stabilization. Revisit any package/command rename only after the application is stable, with explicit compatibility and state-migration tests.
- Never delete or reset existing approvals, completion records, MusicBrainz cache or managed FFmpeg files as a side effect of a package rename.
- State migration must copy, reopen and validate SQLite contents and required files before changing the active path. Keep the old data intact until the new app proves the migrated state works.
- Bundle Python, application modules, dependencies and Tcl/Tk. FFmpeg/FFprobe remain managed optional dependencies installed when the user requests a feature that needs them.
- Preferred Windows packaging route to validate: PyInstaller `--onedir` for a self-contained application directory (including Tcl/Tk), wrapped in an Inno Setup per-user installer targeting `%LOCALAPPDATA%\Programs\NovaTag`. This avoids requiring system Python, Administrator rights or a developer-managed virtual environment on the user's PC. Keep the FFmpeg/FFprobe managed dependency separate from the application install and do not modify system PATH.
- The installed Lidarr adapter should invoke the packaged Nova Tag entry point rather than `.venv` or a system Python interpreter. Verify the actual Lidarr service identity can access that per-user installation before claiming integration support.
- Configure the installer for lowest privileges/per-user installation. Application upgrades must preserve user data and managed dependencies. Uninstall must remove application binaries and shortcuts but leave approvals, completion records, caches, configuration and managed FFmpeg intact unless the user separately requests data removal with explicit confirmation.

## 6. Implementation order and gates

1. **Rights/privacy gate:** establish whether source transfer is permitted; finish privacy review. Otherwise proceed from this independent architecture and public specifications.
2. **Domain contracts:** implement artist identity/display models, artist classifier, metadata precedence and album matching as pure functions with exhaustive tests.
3. **File interoperability:** create synthetic valid MP3/M4A fixtures; implement writers/readers and independent-reader tests before integrating the review workflow.
4. **Transaction engine:** implement journal, staging, rollback, recovery and same-volume Windows tests before any destructive finalizer path.
5. **Catalogue and enrichment:** implement bounded Apple/MusicBrainz adapters, candidate confidence, featured-credit mismatch detection and manual approval persistence.
6. **Conversion and artwork:** integrate managed FFmpeg, ALAC validation, static artwork and optional animated WebP with independent decoding.
7. **UI/integration:** connect GUI and Lidarr adapters to the same application use cases; verify the actual Windows launch identity and per-user access.
8. **Packaging/release:** bundle Python/Tcl-Tk/dependencies, test clean installation/upgrade/uninstall, then perform controlled Navidrome validation.

Do not reverse this order by shipping the GUI or installer around an unverified in-place writer.

## 7. Quality gates

- Every requirement has a unit or integration test.
- Every saved metadata field is reopened and checked from disk.
- Every required field is checked by at least one independent reader beyond Nova Tag's own parser.
- No ambiguous artist credit or edition match is silently accepted.
- No failed stage can modify originals or mark the album complete.
- Every commit/recovery boundary has failure injection.
- Logs are privacy-safe and useful enough to diagnose failures without exposing local paths, private metadata or secrets.
- Windows release claims require tests on the actual supported Windows filesystem and configured Lidarr launch context. Verify the service identity that runs the custom script; the intended deployment is the same current user, not a separate multi-user/service-account architecture. If Lidarr still runs under a restricted built-in service identity rather than the interactive user, resolve that execution-context mismatch before claiming integration support.
