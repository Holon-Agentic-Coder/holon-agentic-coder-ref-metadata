---
# holon-agentic-coder-ref-metadata-0390
title: "Two runners can drive the same flow checkpoint at once; nothing locks a flow or a bean against a second launch"
status: completed
type: bug
priority: high
tags:
  - holon-flow
  - harness
  - holon-agentic-coder
  - concurrency
created_at: 2026-11-23T15:20:54Z
updated_at: 2026-12-13T16:53:49Z
---

## Problem

On 2026-11-23 two sessions picked up Bean 0382 within 20 seconds of each other (14:28 UTC): one Claude Code session and
one Antigravity session that backfilled a free slot. Two flows were launched for the same bean, then two runners drove
the **same** intent and checkpoint (`fable-model-registry-entry`): both dispatched Stage 2, and the run halted with
`Plan stage failed: ambiguous P-branches under I-1795444112-fable-model-registry-entry: 2 appeared during dispatch`. The
resulting pull request (#267) carries two plan files. One runner was also killed from outside (exit 144) and left no
reason in its log.

## Cause

- **Harness:** the bean was claimed only by setting `status: in-progress`, which both sessions did at the same moment;
  `.agents/coordination.md` "Task Locking" names no atomic claim, and `run_holon_flow.py` does not check whether a flow
  for the same bean or slug is already live.
- **Target:** `holon flow` takes no lock on its checkpoint or flow worktree, so a second process resumes the same
  checkpoint and dispatches the same stage.

## Goal

- `holon flow` holds an exclusive lock per checkpoint (or flow worktree) for the life of the run and refuses a second
  runner with a message naming the holder's PID; a stale lock from a dead PID is taken over. Through the Holon flow.
- `run_holon_flow.py` refuses to launch when a live runner already drives an intent for the same bean id or slug, and
  the claim of a bean is atomic (for example an exclusive-create claim file naming the session). Harness edit.
- A runner stopped by a signal writes the signal and time to its log before exiting.

## Notes

- Related: Bean 0360 (duplicate P- branch after an interrupted plan stage), Bean 0385 (empty flow log).
- 2026-12-09T14:42:29Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): a second
  wrapper RESUME of hac-timing-rerun-pr-own-paths (bean 0428) started at 13:02:30Z while the first run was still in
  Stage 3 (pid 52455). The engine lock refused it ("another holon flow run holds intent") after the wrapper had spent
  7.1 s of preflight (runner-image, base-ci, prerequisites) and printed a "Flow execution stopped ... resume manually"
  block into the live flow log. The engine lock works; the wrapper should read the run lock first and exit with a
  one-line "already running" without writing a stop/resume block.

## Occurrence (2026-11-24, bean 0387)

- A session restart at about 07:19Z killed the wrapper of `ledger-temp-worktree-cleanup` but left its Stage 3 executor
  container running. A resume at 07:22Z took its pre-dispatch snapshot while that container was still to push
  `E-1795504454`; the new run pushed `E-1795504981`, and Stage 3 failed with "ambiguous E-branches ... 2 appeared during
  dispatch; refusing to guess" (`flow/git_refs.py`, `_discover_child_branch`). Two full executions were wasted.
- Asks for this bean: a resume must detect a live role container on the same worktree (not only a live host runner) and
  wait or refuse; and a resume should be able to adopt a completed, pushed execution branch of a killed run instead of
  executing again.

## Progress (2026-11-26)

- in-progress: flow `single-runner-per-checkpoint` (intent `todo/intent-0390-single-runner-per-checkpoint.json`, log
  `todo/flow-single-runner-per-checkpoint.log`), covering this bean and 0472 (same defect). Stage 3 overlap refusals are
  parked, not waited out.
- parked 2026-11-26: blocked by flow `tests-fewer-git-stage-pipeline` (I-1795684868, worktree
  flow-tests-fewer-git-stage-pipeline) on apps/sandbox-executor/tests/flow/conftest.py; Stage 3 admission refused the
  plan's touch set. Checkpoint kept at
  apps/holon-agentic-coder/flow-single-runner-per-checkpoint/.holon/flow/checkpoint-single-runner-per-checkpoint.json
  (stage execute); resume with --checkpoint only once that flow merges or releases conftest.py.
- 2026-11-26 (post-merge of PR #332): the blocker is released (flow `tests-fewer-git-stage-pipeline` merged; its
  worktree and branches are removed). Still parked: open PR #334 (`I-1795665991-no-unneeded-full-review`) also touches
  `apps/sandbox-executor/tests/flow/conftest.py`, so resume only after #334 merges or releases that file.
- resumed 2026-11-26 10:55Z from checkpoint (stage execute, `--checkpoint`, claude-agent / claude-opus-5-5): PR #332
  (the earlier blocker) has merged, but Stage 3 admission refused again on a touch-set overlap with open PR #334
  (`I-1795665991-no-unneeded-full-review`, flow worktree `flow-no-unneeded-full-review`) on
  `apps/sandbox-executor/tests/flow/conftest.py`. Parked again; checkpoint kept (stage execute), no runner live. Resume
  with `--checkpoint` once PR #334 merges or releases conftest.py.

- resumed 2026-11-26 13:03Z from checkpoint (stage execute, `--checkpoint`, claude-agent / claude-opus-5-5): PR #334
  (the blocker) merged at 13:01Z, so the conftest.py overlap is released. Flow running; log
  `todo/flow-single-runner-per-checkpoint.log`.
- parked 2026-11-26 13:04Z: resume attempt at 13:03Z refused by Stage 3 on a touch-set overlap with the older waiting
  flow `split-calibration-package` (I-1795669744, worktree flow-split-calibration-package, blocked since 05:16Z) on
  apps/sandbox-executor/tests/flow/conftest.py. PR #334 itself merged at 13:01Z, so that blocker is gone. Checkpoint
  kept (stage execute); no runner live. Resume with `--checkpoint` once split-calibration-package merges or releases
  conftest.py.
- resumed 2026-11-26 14:29Z from checkpoint (stage execute, `--checkpoint`, claude-agent / claude-opus-5-5,
  no-wait-on-overlap). Blocker split-calibration-package has completed (checkpoint stage completed); its PR #347 is open
  and does not touch conftest.py. Log `todo/flow-single-runner-per-checkpoint.log`.
- parked 2026-11-26 14:50Z: resume 14:29Z admitted Stage 3 and executed (E-1795703416), but execute failed: the
  execution touched apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.py and launcher/run_tracking.py outside
  the plan touch set; re-plan (P-1795704471) widened the touch set and Stage 3 then refused on a touch-set overlap with
  open PR #342 (I-1795694671-ledgers-sorted-chronologically) on flow/lazy_exports.py. Checkpoint kept (stage execute,
  worktree flow-single-runner-per-checkpoint); no runner or container live. Resume with `--checkpoint` once PR #342
  merges or releases lazy_exports.py.

- resumed 2026-11-26T20:59Z from checkpoint (stage execute, `--checkpoint`, claude-agent / claude-opus-5-5,
  no-wait-on-overlap): blocker PR #342 (lazy_exports.py) merged 2026-11-26 20:58Z. Log
  `todo/flow-single-runner-per-checkpoint.log`.

- parked 2026-11-26T21:21Z: resumed run executed Stage 3 (E-1795726850, touch set admitted, PR #342 merged) and Stage 4
  ran one review iteration (CHANGES_REQUESTED, 5 open findings). The resolver then halted at its pre-push tests on bean
  0547 (review-loop identity overlay in os.environ reaches the test run; deterministic). Checkpoint kept at stage
  review; no runner live. Resolver's uncommitted fixes remain in the flow worktree (patch copy:
  /private/tmp/claude-501/-Users-thomashan-git-holon-agentic-coder-ref-metadata/f956a41e-6830-4ee3-9257-8c114a4af5b9/scratchpad/resolver-uncommitted-0390.patch).
  Resume with `--from-stage review` once 0547 is merged and the branch has merged origin/main.

## Progress (2026-11-26)

- merged: [PR #351](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/351) (`2f29d8c`) delivered the
  target-side part: an exclusive per-slug run lock in `holon flow` with dead-pid takeover, and reaping of the run's
  children on halt. Flow `single-runner-per-checkpoint` is closed; its worktree and branches are removed; no runner or
  container live for the slug.
- still open: (1) the harness-side refusal in `run_holon_flow.py` and the atomic bean claim (exclusive-create claim
  file), which PR #351 does not touch; (2) a resume adopting a completed, pushed execution branch of a killed run
  instead of executing again. Stays `in-progress` until the maintainer decides whether these are scoped separately.

## Resolution

Delivered across HAC and harness:

- **Engine per-slug/worktree run lock**: HAC
  [PR #351](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/351) (`2f29d8c`) added
  `sandbox_executor/flow/run_lock.py` (`acquire_flow_run_lock`, `hold_flow_run_lock`, `FlowRunLockHeld`) with exclusive
  `fcntl.flock` on `<git-common-dir>/holon-flow-run-<slug>.lock`, holder PID reporting, dead-PID takeover, and child
  reaping (`process_reaper.py`).
- **Harness atomic claim and pre-log duplicate refusal**: `0423` added
  `.agents/skills/holon_flow/scripts/flow_registry.py` (exclusive-create `O_CREAT | O_EXCL` claim files under
  `.subagent/flows/<slug>.json` naming session, PID, runtime, bean, worktree, log path, and phase); `0396` added
  `.agents/skills/holon_flow/scripts/flow_control.py` (`active_runner_refusal`), checking both
  `.subagent/flows/<slug>.json` and `holon-flow-run-<slug>.lock` + live `holon.flow.run` containers. `run_holon_flow.py`
  enforces `active_runner_refusal` in `main()` before opening `todo/flow-<slug>.log` (and in `run_flow()`
  `preflight:active-runner`), exiting `2` without writing a stop/resume block into a live flow log, and reaps orphaned
  dead-run containers via `flow_recovery.reap_orphaned_containers`. Claims are keyed per flow slug (recording `bean`) so
  multi-slice beans can still run disjoint slices concurrently.
- **Signal exit logging and execution branch adoption**: `run_holon_flow.py` (`on_signal_shutdown` + `flow_process.py`)
  logs signal interruption, saves an interrupted checkpoint, and reaps containers (`0651`); HAC `execution_recovery.py`
  (`_adopt_completed_execution`) and `stages/execute.py` adopt completed pushed execution branches on resume.
- Verified with `uv run pytest tests/test_flow_control.py tests/test_flow_registry.py` (including
  `test_0390_main_refuses_duplicate_active_runner_without_writing_flow_log`).
