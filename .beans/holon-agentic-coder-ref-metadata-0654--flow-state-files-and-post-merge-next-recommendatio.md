---
# holon-agentic-coder-ref-metadata-0654
title: "Flow state files and post-merge next recommendations are derived from live PR and checkpoint state"
status: completed
type: bug
priority: high
tags:
  - harness
created_at: 2026-12-01T04:01:11Z
updated_at: 2026-12-13T15:23:43Z
---

## Notes

### Evidence (fifth-merge audit, 2026-12-01)

- The coordinator reports that `post-pr-merge` "next" recommendations after the 02:24Z to 03:51Z merges named beans to
  resume whose pull requests had already merged.
- `.subagent/flow_*_state.json` at 03:56Z disagrees with GitHub:
  - `flow_coherence-bookkeeping-gate_state.json`: `pr_number: null`, `stage_reached: execute`; PR #96 is open and Stage
    4 is at iteration 11.
  - `flow_stage5-evaluator-plan-ev-sync_state.json`: `status: failed`, `stage_reached: plan`; PR #464 is open and the
    review container is running.
  - `flow_coherence-wire-log-rotation_state.json`: `status: failed`, `stage_reached: plan`; PR #101 is open and in
    review.
  - `flow_coherence-mypy-src-gate_state.json`: `merge_state: no PR opened`; PR #100 is open.
- The state file is written once when a wrapper exits and is not rewritten by a resume that uses another log name, so
  every reader of it (post-merge backfill, `bean_progress`, the audit) sees the last failure, not the present.
- Bean notes (`parked <date>`) are the other input to the recommendation and are edited by hand.

### Proposed Change

1. `run_holon_flow.py` rewrites `.subagent/flow_<slug>_state.json` at every launch and resume (status `running`, with
   the pid, log path and start time) and again at exit; the PR number is read from `gh pr list --head` on the flow
   branch, never from log prose.
2. `post-pr-merge` Step 6 builds its recommendation from live data: `gh pr list --state merged` and `--state open` for
   both target repositories, the checkpoint of each flow worktree, and running containers; a bean whose PR is merged is
   never recommended, and each recommendation states the evidence line it rests on.
3. A check script fails when a state file names no PR while an open PR exists for the same slug.

### Expected gain and cost

- Gain: no wasted relaunch or resume of a merged or running flow (one wrong resume costs 8 to 30 min of
  claude-fable-5-2), and slot backfill decisions the coordinator does not have to re-verify by hand. Cost: changes to
  one wrapper and one skill, plus tests.

## Acceptance Criteria

- [x] After a resume, the state file shows `running` with the live PR number within one minute of launch.
- [x] `post-pr-merge` never recommends a bean whose PR is merged; a test feeds it a merged PR and a stale bean note.
- [x] A state file with `pr_number: null` while an open PR exists for the slug fails the check.

## Resolution

Completed via harness changes:

- Added `.agents/skills/holon_flow/scripts/flow_state.py` (`find_live_branch_pr`, `build_running_state`,
  `write_running_state`) and wired `.agents/skills/holon_flow/scripts/run_holon_flow.py` to write
  `.subagent/flow_<slug>_state.json` with `status: "running"`, `pid`, `log_path`, `start_time`, and live `pr_number`
  (from `gh pr list` on the flow branch) at launch/resume and on stage transitions, preserving `live_pr` on non-zero
  exit.
- Added `.agents/skills/post_pr_merge/scripts/post_merge_next.py` and updated `.agents/skills/post_pr_merge/SKILL.md`
  Step 6 to derive next/resume recommendations from live `gh pr list --state merged` and `--state open`, worktree
  checkpoints, and running containers, excluding beans with merged PRs despite stale bean notes and recording explicit
  `evidence:` lines.
- Added `.agents/scripts/check_flow_states.py` to fail when any `.subagent/flow_*_state.json` has `pr_number: null`
  while an open PR exists for its slug.
- Added unit tests in `tests/test_flow_state_and_post_merge_next.py`.
