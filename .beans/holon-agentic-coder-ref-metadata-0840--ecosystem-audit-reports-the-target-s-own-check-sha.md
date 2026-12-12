---
# holon-agentic-coder-ref-metadata-0840
title: "ecosystem_audit reports the target's own check_shallow_wrappers count so no agent re-measures it by hand"
status: completed
type: task
priority: normal
tags:
  - harness
  - audit
created_at: 2026-12-08T12:44:14Z
updated_at: 2026-12-08T23:21:21Z
---

## Notes

Found by the 2026-12-08T12:40:36Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md`).

### Evidence

- Two wrapper counts are in use and they differ. The audit script's AST metric reports `215` shallow wrappers (`4.8%`)
  on HAC `origin/main@4aa9dc527`. The target's own ratchet script, `scripts/check_shallow_wrappers.py`, reported
  `249 / 4552` (`5.47%`) before slice 14 and `245` after it (bean `0713`, notes of `2026-12-08T11:09:22Z` and
  `11:49:44Z`). Bean `0713` and its `<3%` target are tracked against the second number, which the audit does not report.
- Both recorded main-worktree measurement breaches were an agent fetching exactly that second number by hand: `CF-0153`
  (the audit of `2026-12-07T20:51:56Z`) and `CF-0163` (the post-merge run for `#683 #684 #685 #688`).

### Proposed change

In `.agents/skills/ecosystem_audit/scripts/measure_codebase.py` (or beside it): when the target has
`scripts/check_shallow_wrappers.py`, run it inside the audit's own throwaway detached worktree and record its count,
function total and ratio in the JSON snapshot and in the Markdown report next to the AST figure, labelled as the
target's ratchet figure. Report `NOT_MEASURED` with the reason when the script is absent or fails. Post-merge and bean
notes then quote the latest snapshot.

### Expected gain and cost

- Gain: the scorecard for aspect 2 and bean `0713` use one number; the reason for the `CF-0153` / `CF-0163` breaches
  goes away.
- Cost: a few seconds per audit run; one test with a fixture repository.

## Acceptance

- [x] The audit JSON snapshot and Markdown report carry the target's own shallow-wrapper count, function total and ratio
      for every repository that ships `scripts/check_shallow_wrappers.py`, measured in the script's throwaway worktree.
- [x] A repository without the script, or a failing run, is reported as `NOT_MEASURED` with the reason.
- [x] `uv run pytest` covers both cases.

## Resolution

`measure_codebase.py` runs the target's own `scripts/check_shallow_wrappers.py --json` inside the audit's throwaway
detached worktree and records `codebase.target_shallow_wrapper_ratchet` (`wrapper_count`, `total_functions`,
`wrapper_ratio`, `ratchet_passed`) in the JSON snapshot; the Markdown report prints it in a snapshot row next to the
audit's AST figure and in the Aspect 2 signals. A repository without the script, a run that fails, times out or returns
no counts is `NOT_MEASURED` with the reason, listed under the explicit gaps. The skill and
`.agents/self-improvement-audit.md` say to quote the snapshot figure and never re-measure by hand. Tests in
`tests/test_ecosystem_audit.py` cover the shipping, absent and failing cases. Live run on HAC `origin/main`:
`250/4595 (5.44%)` against the AST figure `217 (4.8%)`; COH ships no such script and reports `NOT_MEASURED`.
