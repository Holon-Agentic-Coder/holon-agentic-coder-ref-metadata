---
# holon-agentic-coder-ref-metadata-0838
title: "Flow driver records the batch readiness row itself when two or more PRs in one target are ready (CF-0162)"
status: completed
type: task
priority: high
tags:
  - harness
  - merge
created_at: 2026-12-08T12:44:13Z
updated_at: 2026-12-13T14:50:04Z
---

## Notes

Found by the 2026-12-08T12:40:36Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md`).

### Evidence

- `CF-0162` (`readiness-check`, now `17` of `164` ledger rows): HAC sweeps `#686 #687` (`11:28Z-11:30Z`) and
  `#683 #684 #685 #688` (`12:23:31Z-12:24:26Z`) merged with no `BATCH READY` row. `.agents/ledger/batch-readiness.jsonl`
  still has `37` rows; the last one is the `not-ready` row of `2026-12-07T23:51:41Z`.
- This is the tenth audit since `2026-12-07` that records merges without a row (see the notes on `0791`). The rule
  exists in `.agents/pr-merging.md` and now in `CF-0162`, but it depends on the coordinator remembering to run
  `pr_readiness.py <pr> <pr> ... --repo <owner>/<target>` once a second PR becomes ready.
- The gap was real in this window: `#683`, `#684` and `#685` were last synced with `origin/main` at `dc6692f90` and each
  waited `687-838 s` for merged-head CI on that base, then merged more than an hour later on top of `f9446c093` (`#686`)
  and `438fa532e` (`#687`). No CI run and no combined check ever covered the four PRs together before the merge; `main`
  was green afterwards (`4aa9dc527` `7/7`), so no harm was done.
- `0791` covers a different part: what `--verify-sweep` checks once somebody runs it. Nothing runs it.

### Proposed change

In `.agents/skills/holon_flow/scripts/run_holon_flow.py`, at the end of the `verify` step (the PR is `MERGEABLE` /
`CLEAN`, approved and calibrated): list the other open PRs of the same target that are ready (`pr_readiness.py` prints
`READY:` for them), and when there is at least one, run the batch form of `pr_readiness.py` for all of them plus the
flow's own PR, so the row lands in `batch-readiness.jsonl` without a coordinator step. The driver's final report quotes
the `BATCH READY:` or `batch not ready:` line. The combined check runs in its own scratch worktree, never in a `main`
worktree.

### Expected gain and cost

- Gain: every merge sweep has an auditable combined verdict; the `readiness-check` ledger category stops growing on this
  cause; `main_ci_check` stops warning after each sweep.
- Cost: one combined check per flow that finishes while another PR is ready (the suites run once on the merged tree; on
  HAC about the length of one unit run). It runs after the flow has reported, so it adds no wait to the flow's own two
  gates.

## Acceptance

- [x] When a flow's `verify` step passes and at least one other ready PR is open in the same target, a new row for the
      whole ready set is appended to `.agents/ledger/batch-readiness.jsonl` with no coordinator action.
- [x] The driver's final report carries the batch verdict line.
- [x] With no other ready PR the step is skipped and logged as skipped.
- [x] `uv run pytest` covers: two ready PRs (row written), one ready PR (skipped), a failing combined check (`not-ready`
      row and a non-ready report).

## Resolution

- Added `.agents/skills/holon_flow/scripts/flow_batch_readiness.py` (`record_batch_readiness`) reusing
  `pr_readiness.check_batch` and `batch_ledger.append` in a scratch worktree without touching any `main` worktree.
- Wired `verify:batch-readiness` into `.agents/skills/holon_flow/scripts/run_holon_flow.py`, surfacing
  `batch_readiness_status`, `batch_readiness_verdict`, `batch_readiness_prs`, and non-ready `next_action` in
  `build_flow_state`, documented it in `.agents/skills/holon_flow/SKILL.md`, and added unit tests in
  `tests/test_flow_batch_readiness.py`.
