---
# holon-agentic-coder-ref-metadata-0739
title: "Flow Stage 5 does not detect a PR merged mid-calibration and pushes onto the merged branch"
status: todo
type: task
priority: normal
created_at: 2026-12-05T11:50:39Z
updated_at: 2026-12-05T11:50:39Z
---

## Notes

Seen on coherence PR #124 (flow `coh-split-ab-test-command`): the maintainer squash-merged the PR at 11:47:04Z on head
`e4216b1` while Stage 5 was starting. The calibrate conflict gate then merged origin/main (already holding #124) into
the execution branch and pushed `110556f` and the carry-over ledger commit `39747cf` onto the merged branch at
11:47:09Z, waited 3 min and refused with "CI on merged head ... is unknown (no check run on the head could be read)".
The real cause (PR already merged) is not named; the review ledger rows (`261c7cb`) and the calibration report never
reach main.

## Acceptance

- Stage 5 (and the review loop's ledger commit) checks the PR state first; a MERGED PR stops with a clear "PR merged
  before calibration" status, pushes nothing to its branch, and the wrapper state records it.
- A follow-up path exists to land the missing review ledger rows and calibration report on main for such a PR.

## Resolution
