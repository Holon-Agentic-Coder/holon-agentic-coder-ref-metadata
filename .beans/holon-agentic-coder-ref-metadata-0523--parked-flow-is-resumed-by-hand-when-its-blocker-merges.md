---
# holon-agentic-coder-ref-metadata-0523
title:
  "A flow parked at Stage 3 is resumed by hand when its blocker merges; record the blocker and resume on its state
  change"
status: completed
type: feature
priority: normal
tags:
  - flow
  - coordination
  - parked
  - holon-agentic-coder
created_at: 2026-11-26T13:40:00Z
updated_at: 2026-12-13T16:26:36Z
---

## Evidence

Self-improvement audit 2026-11-26T13:40Z, question (1).

- `module-budget-default-350` was refused at 13:18:56Z on PR #342 and exited (`Pipeline halted`, checkpoint kept,
  worktree present). `single-runner-per-checkpoint` has been parked since 09:35Z, relaunched twice by hand and refused
  again each time (10:56Z, 13:04Z). Nothing connects a parked flow to the event that frees it; the harness agent has to
  notice the merge, rerun `run_holon_flow.py --checkpoint` and often finds a different blocker.
- The wrapper already prints `gh event listen --resource <pr> --event ...state.changed.v1` hints; `gh event listen`
  exits on the first event, which fits a one-shot resume.

## Proposed change

- On a Stage 3 refusal the wrapper writes `todo/parked/<slug>.json` with the blocker (PR number or branch), the
  checkpoint path and the resume command, then exits.
- A small watcher (extends the merge-event hook of bean 0512) runs `gh event listen` on each blocker PR, and on merge or
  close relaunches the flow with `--checkpoint`, after the same `git fetch --prune` admission re-check of 0519. If the
  new refusal names another blocker, it updates the record and waits again. It honours the 4-flow cap.
- Parked flows are listed by `bean_progress` with their blocker.

## Expected gain

Removes the idle time between a blocker merging and a human relaunching (not measured; bean 0412 would record it) and
the repeated manual probes. Related: 0512, 0519, 0520, 0481, 0394.

## Notes

- 2026-12-08T11:46:18Z: Fifth-merge audit (2026-12-08T11-41-21Z): CF-0156. When registry TLS access returned, 0747 and
  0816 were resumed and 0814 (#681), parked on the same cause, was not until the maintainer asked. A recorded blocker
  per parked flow (this bean) would make "everything parked on X" one query; add that query to the proposed change.

## Resolution

Delivered in the harness:

- **Blocker persistence**: `run_holon_flow.py` (`build_flow_state` / `write_flow_state`) records `status: "parked"`,
  `blocking_prs`, `blocking_flows`, `worktree`, `intent_path`, `pid`, `parked_at`, and `next_action` in
  `.subagent/flow_<slug>_state.json`, alongside `admission.blocked_by` in `.holon/flow/checkpoint-<slug>.json`.
- **Automatic resume on blocker merge/close**: `.agents/scripts/slot_keeper_wake.py` + `.agents/scripts/slot_keeper.py`
  watch parked state files and checkpoints, hold while recorded `blocking_prs` or `blocking_flows` are still open/live,
  and relaunch with `--checkpoint` (prioritised ahead of new beans and honouring the concurrency cap and touch-set
  overlap holds) once blockers clear; subsequent refusals update the state file and wait on the new blocker.
- **Parked-on query (CF-0156)**: `.agents/scripts/launch_readiness_parked.py` (`parked_flows_on_blocker` and
  `--parked-on <X>`) queries `.subagent/flow_*_state.json` and `.holon/flow/checkpoint-*.json` by PR number, flow slug,
  or blocker cause substring.
- **Progress visibility**: `.agents/skills/bean_progress/scripts/bean_progress_stages.py` renders parked flows and their
  blockers (`Stage 3 (Blocked: ...)`).
- **Verification**: `uv run pytest tests/test_slot_keeper.py tests/test_flow_state_park.py tests/test_bean_progress.py`.
