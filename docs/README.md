# Documentation index

This folder contains supporting documentation and dated historical records.

## Current information

The repository root contains the only authoritative current project status:

- [Project status](../PROJECT-STATUS.md) — current features, implementation state, test/acceptance evidence, goals, barriers and development rules.
- [Repository README](../README.md) — concise product description and publication status.

Do not maintain competing current-status documents elsewhere in the repository. When current guidance changes, update the root status and this index as needed.

## Historical records

Completed milestones, superseded plans, old acceptance snapshots and retired instructions belong under [history](history/).

Use this naming convention:

`docs/history/YYYY-MM-DD-short-description.md`

The date is the date the milestone was completed or the record was superseded, not the date it was moved into the archive. Historical documents must clearly state that they are historical and must not present old goals, estimates, blockers or instructions as current.

## Organization rules

1. Keep only actively used guidance in the root or clearly named current-reference locations.
2. Move completed project snapshots and obsolete plans into the dated history folder.
3. Before archiving a document, preserve unique technical information that is still needed by moving it into the current authoritative document or a focused current reference.
4. Update links when moving or renaming files.
5. Do not delete historical records merely because they are outdated; archive them with their completion/supersession date.
