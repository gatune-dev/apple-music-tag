# Nova Tag | Enhanced Apple Music Tagging — Album matching and edition-selection test plan

**Status:** Regression test matrix and product acceptance specification. It is not a standalone execution report and does not mean every listed edge case has passed. Current implementation and validation evidence are recorded in [PROJECT-STATUS.md](../PROJECT-STATUS.md); automated matching coverage lives under `tests/store/` and the review/command tests.
**Test data:** Synthetic local audio metadata and fixed Apple API response fixtures only.

## 1. Automatic-selection contract

An edition may be selected automatically only when the evidence is decisive:
- Exact normalized album title and album artist.
- Exact track count.
- Every local track matches one remote track at its exact disc/track position.
- No duplicate local or remote positions.
- All local tracks are accounted for.
- Candidate score meets the configured threshold and has the required margin over the next candidate.
- No unresolved conflict in mandatory album identity or track-position evidence.

Release year and durations are corroborating evidence; they must not override a title/artist/track mismatch. Ambiguous results require manual review and must not modify files.

## 2. Local metadata coverage

Current local inspection reads ALBUM and ALBUMARTIST tags, but ignores missing values when building a consistent non-empty value. This can let one populated track provide album identity for an otherwise incompletely tagged album. Mixed ALBUMARTIST and fallback ARTIST coverage is also not fully reconciled.

Add synthetic fixtures where:
- Every track has the same album title and album artist.
- One or more tracks lack ALBUM or ALBUMARTIST.
- Some tracks have ALBUMARTIST while others have only track ARTIST.
- Only one track has a release year; years conflict; dates are missing or malformed.
- A compilation legitimately has no ALBUMARTIST and different track artists.
- A subset of tracks contains a conflicting value.

Define explicit coverage counts for album title, album artist and year. Do not use partial coverage as if it were complete evidence. If identity coverage is insufficient for the automatic-selection gate, return NEEDS_REVIEW; do not silently infer that missing tags agree with the populated ones. Preserve the compilation exception as an explicit case.

## 3. Track title and featured-credit matching

The current matcher removes featured-artist suffixes from both local and Apple titles before comparing the title core. This is useful when local files omit a suffix that Apple provides, but it can also make two different featured credits look identical.

Use separate evidence:
- **Core title:** compare the title after removing an optional featured-credit suffix, while retaining meaningful distinctions such as Live, Remix, Radio Edit and version numbers.
- **Featured-credit evidence:** separately detect whether each side has an explicit featured credit and compare the credited names without splitting punctuation.

Required behaviour:
1. Neither side has a featured credit: normal core-title match.
2. Local title has no featured credit; Apple title has one: allow core-title matching, retain the full Apple title for tagging and report that Apple supplied the fuller title.
3. Both sides have the same featured credit: match.
4. Both sides have different explicit featured credits: do not treat them as equivalent; mark a material mismatch and require manual review or disqualify automatic selection.
5. Local title has a featured credit but Apple title does not: treat the missing credit as unresolved and require review unless another trusted structured source proves the Apple edition's credit is complete.
6. Featured artist names may contain punctuation or be identical across distinct IDs. Do not split punctuation or assume the same display text means the same identity.

The final TITLE written to the file must still use the full selected Apple title, including its featured suffix where present. Filename and embedded TITLE must derive from the same selected title and both be verified after save.

## 4. Position, count and duration cases

Test:
- Single-disc and multi-disc albums with correct positions.
- Missing, malformed, zero, duplicate and out-of-range disc/track positions.
- Duplicate local positions and duplicate Apple positions.
- Bonus tracks, hidden tracks, deluxe editions, EP/album variants and regional editions with different track counts.
- Matching titles at the wrong positions.
- Missing durations, zero durations, and duration differences around the configured tolerance.
- Two candidates with identical core track titles but different optional title annotations.
- Two candidates that tie or fall within the minimum score margin.

Any duplicate or incomplete position map must block automatic selection. Exact title/artist/track evidence outranks year/duration similarity.

## 5. Discovery and URL validation

Use fixed fixtures to cover:
- Artist catalogue lookup, album-term search, broad text search and reverse song search.
- Duplicate collection IDs across search sources.
- Missing or malformed candidate fields.
- Search result pagination/limits and candidate truncation.
- Official Apple Music album URLs with valid storefront/collection IDs.
- Rejection of non-HTTPS, non-Apple hosts, userinfo, explicit ports, artist/song URLs, malformed IDs and deceptive hostnames.
- Network timeout, oversized response, invalid JSON and redirect to an untrusted host.

Every network response must be bounded and validated before JSON parsing. Fixed API URLs and redirect targets must follow an explicit host policy.

## 6. End-to-end acceptance

For a synthetic album, record the candidate list, per-track comparison, album metadata coverage, core-title comparison, local tag coverage, score reasons and selected/cancelled/review-needed result. Assert that:
- Automatic selection occurs only when all mandatory gates pass.
- Incomplete local album identity coverage produces manual review; optional featured-suffix differences alone do not.
- Manual cancellation changes no files.
- Non-interactive Lidarr mode returns NEEDS_REVIEW and changes no files when a decision is required.
- The selected Apple title, structured artist identities and release metadata remain consistent through the later tagging/verification pipeline.


## 7. Confirmed current implementation gap

The source review confirms these are active implementation behaviours, not hypothetical cases:

- Local inspection collects only non-empty album title, album-artist and year values before checking consistency. Missing values are therefore ignored; a single populated track can supply the album identity used by the candidate scorer.
- If any track has an ALBUMARTIST value, the current inspection derives the album artist from that subset and does not reconcile it with tracks that have only track-level ARTIST values. This can conceal incomplete or mixed metadata coverage.
- The title normalizer removes explicit featured-credit suffixes from both local and Apple titles before scoring. The score therefore does not currently distinguish different named featured artists when the core title is the same.
- Duplicate local/Apple disc-track positions are already represented as an ambiguity flag and block confident selection. Keep that protection while adding the missing metadata-coverage and featured-credit gates.
- Existing local tests cover ordinary complete tags, conflicting album-artist values and compilation-style missing album artist. They do not yet exercise partially populated album identity, mixed ALBUMARTIST/ARTIST coverage, featured-credit mismatch or the complete end-to-end manual-review/no-write result for those cases.

The remaining repair is to add explicit local metadata-coverage state before the confident-candidate selector can return an automatic choice. A candidate must not pass merely because the non-empty subset happens to agree. No featured-credit comparison change is required for the intended core-title matching policy.
