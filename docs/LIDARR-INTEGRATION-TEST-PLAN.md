# Nova Tag | Enhanced Apple Music Tagging — Lidarr integration test plan

**Status:** Integration hardening in progress. Do not enable the custom script for live imports until Windows staging and actual Lidarr process-identity tests pass.

## 1. Deployment contract

- Lidarr and Nova Tag run on the same Windows PC in the intended current-user context.
- Lidarr invokes the Nova Tag integration after import; it does not need FFmpeg installed or configured.
- Nova Tag owns FFmpeg/FFprobe detection and on-demand installation with user approval.
- The GUI and Lidarr adapter call the same application service and persistent approval/completion store.
- The integration never moves accepted albums into the main Navidrome library or changes Lidarr monitoring state automatically.
- The app must not assume a multi-PC or general multi-user deployment.

## 2. Preventing Lidarr/Nova Tag write overlap

Lidarr's AlbumDownload event is the trigger, not proof that every metadata write has finished. Before calling the album-review/finalisation engine, the adapter applies a conservative settle gate:

1. Wait 60 seconds after the event.
2. Observe every imported audio file's size, modified timestamp and creation/change timestamp.
3. Require all imported tracks to remain unchanged for 30 continuous seconds. Poll every 5 seconds; any detected change restarts the quiet-period timer.
4. Stop without modifying media if the tracks cannot settle within 15 minutes.
5. Timing is configurable through `APIT_LIDARR_START_DELAY_SECONDS`, `APIT_LIDARR_STABLE_SECONDS`, `APIT_LIDARR_POLL_INTERVAL_SECONDS` and `APIT_LIDARR_STABILITY_TIMEOUT_SECONDS`. The start delay may be zero; stable period, polling interval and timeout must be positive.

The default is intentionally conservative. The quiet-period check detects continuing writes; the initial grace period protects against work that begins shortly after the event. It is a practical filesystem-settling safeguard, not a guarantee against a separate writer starting arbitrarily later. Keep Lidarr's **Tag Audio Files with Metadata** setting at **For new downloads only** so it does not keep rewriting files after import. Do not configure another post-import metadata writer to run concurrently.

A timeout or inaccessible/changed file stops the run before Nova Tag's review engine is called. Never proceed merely because the fixed delay elapsed.

## 3. Process identity and permissions

Run the test from the actual configured Lidarr service:
- Record the effective Windows account for the Lidarr process and child script.
- Verify read/write access to the staging album folder and Nova Tag's data directory.
- Verify access to the packaged executable, embedded Python/runtime, Tcl/Tk if the GUI is invoked, and managed FFmpeg/FFprobe.
- Verify that approval/completion state and the MusicBrainz cache are shared with the GUI when both are intended to run as the same user.
- Verify that the process can write transaction staging/rollback files on the same volume as the album.
- If the service runs under a restricted built-in service identity or another account, do not silently create a second data store or broaden the product into a multi-user design. Resolve the service execution context explicitly before claiming support.

The current Lidarr Test event's data-directory write check is insufficient. A successful test must also prove the executable/runtime can start and access a disposable synthetic album under the real process identity.

## 4. Environment and event parsing

Use synthetic paths and controlled environment variables to cover:
- AlbumDownload event with one album folder and multiple track paths.
- Windows environment-variable names (case-insensitive lookup, including uppercase keys when copied into a normal Python dictionary).
- Pipe-delimited paths, Unicode characters, spaces, ampersands and apostrophes.
- Missing/empty event variable, malformed values, nonexistent files, inaccessible files and unsupported extensions.
- Paths spanning multiple parent folders; reject ambiguous events without modifying anything.
- Duplicate paths and repeated event delivery.
- Test event versus actual AlbumDownload event; test event must not claim that media processing was validated.
- Path values containing unsupported delimiters or malformed quoting.
- Settle timer starts after the event, resets when any imported track changes, and times out without invoking album processing.

## 5. Non-interactive review behaviour

- No approved edition and decisive automatic match: proceed only if every matching gate passes.
- Ambiguous edition: return NEEDS_REVIEW, show actionable guidance and modify no files.
- Previously approved edition still present and all local evidence unchanged: restore approval and revalidate every track/position.
- Approved collection ID no longer appears in candidate results: do not use stale approval; return NEEDS_REVIEW.
- Manual URL approval from GUI: persist the selected collection ID for later retries.
- User cancellation: no media changes and no false completion record.
- Invalid Apple response, MusicBrainz outage or missing structured artist credits: preserve originals and return a clear result.

## 6. Idempotency and recovery

- Repeated Lidarr event for an unchanged, verified album should not reprocess it.
- Same-size/same-mtime content mutation must invalidate completion using SHA-256 fingerprints.
- Two simultaneous invocations for the same album must serialize on the per-album OS lock.
- Different albums must process independently.
- Process termination at every transaction phase must recover deterministically.
- A failed SQLite completion write must not produce a success log or SUCCESS result.
- Retry after failure must not collide with staged or partially committed outputs.
- No Lidarr event may mark the album complete before final paths and durable state are verified.

## 7. Release acceptance

- GUI and Lidarr produce the same metadata and transaction results for the same synthetic album.
- Actual process identity, permissions and data-directory sharing are verified.
- No dependency on Lidarr's FFmpeg installation or system PATH exists.
- NEEDS_REVIEW and failure exit codes are handled distinctly by Lidarr.
- Test event is accurately described as a runtime/permission test, not a media-processing proof.
- No automatic move to the main Navidrome library or Lidarr unmonitor action occurs.
- A real Lidarr import confirms its MusicBrainz writes have settled before Nova Tag starts, and no later Lidarr tag rewrite occurs.
