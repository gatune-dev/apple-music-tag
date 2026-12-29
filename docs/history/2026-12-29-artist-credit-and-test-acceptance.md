# Historical milestone — 2026-12-29

This note records the validation items that were open in the previous project status and are now completed. It is historical context, not a list of current goals.

## Artist-credit rule acceptance

**Previously open:** Confirm the implemented title-derived artist-credit rule on a real album.

**Resolution:** On 2026-12-29, the user processed JOYRYDE — *BRAVE* successfully. Roger Montgomery was added individually to both `ARTIST` and `ARTISTS` on tracks 7 and 15. The real-album test confirmed the intended behaviour.

## Full Windows test suite

**Previously open:** Pull the corrected filename assertion and rerun the complete test suite.

**Resolution:** The user pulled commit `9e1e56b` on `feature/lidarr-integration` and ran:

```text
455 passed in 4.29s
```

The previous single failure was a stale assertion expecting the original filename after a successful review. The test now checks the finalized filename derived from the updated Apple Music title and verifies that the old filename is absent.

## Status transition

These items are now recorded as completed in the root `PROJECT-STATUS.md`. The current remaining major goal is portable Windows packaging and acceptance testing.
