---
# holon-agentic-coder-ref-metadata-0813
title: "Auto-continue on resourcing CI/test failures and clear stale On-hold PR comments on resume"
status: in-progress
type: feature
priority: high
tags:
  - flow
  - ci
  - holon-agentic-coder
created_at: 2026-12-07T20:45:07Z
updated_at: 2026-12-08T10:57:19Z
---

## Notes

Logged per maintainer directive (2026-12-08) after `PR #664` (`0802`) and `PR #672` (`0747` Slice 5a) showed stale
`"On hold"` comments from earlier `1800 s` `PENDING_CI` / `macos-latest` runner capacity waits even after resuming and
passing 3/3 `APPROVED` + `18/18` CI + Stage 5 calibration.

- Tests or CI failing/stalling due to resource/capacity constraints (`PENDING_CI`, pre-step capacity cancels, transient
  runner OOM/timeout) must be diagnosed and retried/continued automatically instead of halting the flow and reverting
  the PR to draft.
- Real code/test defects must stay in the Stage 4 resolver loop to fix cleanly; halting/reverting to draft is reserved
  for genuine design/approach blocks or unrecoverable scope violations.
- When a previously held/draft PR resumes and completes (or un-drafts), Stage 4/5 (`flow/github/pr_halt.py`) must
  automatically post a clear `"Hold cleared — Ready for merge"` comment superseding the old `"On hold"` notice.
- 2026-12-07T20:57:42Z: Fifth-merge audit (`docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md`): across 9 merged PRs
  (`#668`–`#678`), `21/579` (`3.6%`) check runs were `cancelled` (`0` real failures), almost all `unit (macos-latest)`
  pre-step capacity cancels (`runner_name=""`, `steps: []`). Because `flow/review/ci_noise_rerun.py:rerun_noise_once`
  caps reruns at 1 per commit SHA, repeated macOS capacity cancels on `#675` (`17:29Z`), `#676` (`17:32Z`, `18:12Z`),
  `#677` (`17:15Z`, `18:06Z`, `18:43Z`), and `#678` (`18:18Z`, `18:57Z`) tripped
  `CI noise on <sha> still red after its rerun: sent to the resolver`, inflating Stage 4 to `70.7m` (`#675`), `97.9m`
  (`#676`), `126.0m` (`#678`), and `140.7m` (`#677`).
- 2026-12-07T21:08:53Z: Split parallel execution slices into child beans 0815 (Stage 4 capacity-cancel/infra rerun
  budget) and 0816 (clear draft + post hold-cleared comment on approved completion).
- 2026-12-08T02:37:37Z: Child bean 0815 merged via PR #680 (merge f238db02).
- 2026-12-08T10:52:53Z: PR #682 (child 0816) is approved, calibrated and awaiting maintainer merge. Acceptance check
  against 0815 (#680, merged) + 0816 (#682): item 2 (hold cleared: un-draft plus superseding comment) is fully met once
  #682 merges; item 3 (hermetic tests) met for the capacity-cancel/infra rerun budget and for hold clearing. Item 1 is
  only partly met: bounded reruns cover NOISE_CANCELLED/NOISE_INFRA and PENDING_CI is continuable inside the review
  loop, but hold_halted_pr still reverts to draft on every non-approved exit with no root-cause classification, so a
  CI-wait budget expiry or runner OOM/timeout that ends the flow would still halt and draft (not verified by a run; read
  from pr_halt.py and loop_state.py on main f238db02). Keep 0813 in-progress until the maintainer decides whether that
  residue needs a third child slice.
- 2026-12-08T10:57:19Z: Child 0816 merged via PR #682 (merge dc6692f9; main CI green). Acceptance item 2 (hold cleared)
  is now met on main. Acceptance item 1 (root-cause classification: hold_halted_pr still drafts on every non-approved
  exit) remains open pending a maintainer decision on a third child slice; 0813 stays in-progress.

## Acceptance

- Engine classifies test and CI failures by root cause: resourcing/capacity/queue delays auto-continue/retry instead of
  halting and reverting to draft, while code/test defects stay in the resolver loop and only design/approach blocks or
  unrecoverable scope violations halt.
- Resuming a previously held/draft PR through approval/calibration automatically clears draft state and posts a
  superseding `"Hold cleared — Ready for merge"` PR comment so stale `"On hold"` comments never persist.
- Hermetic unit tests cover both root-cause classification/continuation and hold-cleared PR posting; `uv run pytest` and
  `uv run task lint` pass.

## Resolution
