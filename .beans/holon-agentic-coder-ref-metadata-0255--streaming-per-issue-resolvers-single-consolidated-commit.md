---
# holon-agentic-coder-ref-metadata-0255
title: "Streaming per-issue resolvers during Stage 4 CI & review with single consolidated commit"
status: in-progress
type: feature
priority: critical
tags:
  - flow
  - review-loop
  - stage-4
  - ci
  - resolver
  - concurrency
  - holon-agentic-coder
created_at: 2026-11-09T12:17:00Z
updated_at: 2026-12-02T22:52:33Z
---

## Problem

During a Stage 4 review iteration in `sandbox_executor.flow`, CI pipelines finish at vastly different times (e.g.
`Test - Hygiene` fails in ~10s, `Test - Unit` fails at ~2m20s, `Test - Stress` fails at ~4m30s), and the 3-reviewer
ensemble also produces findings asynchronously.

Currently, `run_review_loop()` and `_wait_for_pending_ci()` wait for all reviewers and all pending CI pipelines to
finish before launching a single monolithic resolver pass at the very end of the iteration:

1. **Idle Time on Early Failures**: When `Test - Hygiene` fails after 10 seconds, no resolver starts working on it for
   another 4+ minutes while `Test - Unit` and `Test - Stress` are still running.
2. **Why Failing Fast & Aborting Early Is Also Suboptimal**: If the loop immediately aborted CI polling on the first
   failure (`Test - Hygiene` at 10s) and pushed right away, it would miss the `Test - Unit` failure at 2m20s and the
   `Test - Stress` failure at 4m30s—forcing multiple sequential review/CI rounds instead of fixing every issue in one
   iteration.

## Decision

Implement **streaming, parallel per-issue resolvers** that launch immediately as each pipeline failure or review finding
is detected, while continuing to wait for all CI pipelines and reviewers to complete, and then **consolidate all
resolver fixes into a single commit**:

1. **Immediate Resolver Dispatch per Detected Issue (Streaming Fan-Out)**:
   - While CI checks and the reviewer ensemble are running, poll CI check transitions continuously (building on Bean
     0234).
   - The moment any individual CI pipeline transitions to `fail` (e.g. `Test - Hygiene` at 10s), immediately emit its
     specific finding (`FIND-CI-{iteration:03d}-{check_slug}`) with the failure output and **spin up a dedicated
     resolver** (in an isolated git worktree / patch context) to resolve that specific issue immediately—**without**
     stopping the poll loop for the remaining pending CI pipelines.
   - As subsequent CI checks fail (e.g. `Test - Unit` at 2m20s, `Test - Stress` at 4m30s) or reviewer findings arrive,
     spin up additional resolvers in parallel for each newly discovered issue/finding group.
2. **Wait for All Pipelines and All Spawned Resolvers (Fan-In Barrier)**:
   - Continue tracking all pending CI pipelines until every check has completed (or the iteration budget expires) so no
     secondary failure is missed.
   - Wait for all dispatched per-issue resolvers to finish producing their fixes and dispositions.
3. **Single Consolidated Commit & Push**:
   - Merge/apply the patches from all completed resolvers into the canonical execution branch workspace.
   - Run a single verification pass (`uv run task lint` and `uv run task test`) across the combined working tree (and a
     lightweight conflict reconciliation if two resolvers touched overlapping lines).
   - Record all `ACT-RES` dispositions in `holon-knowledge/ledger/executions.jsonl` and **commit & push everything as a
     single atomic commit** for the iteration (with all resolved `FIND-*` git trailers attached).

## Scope

1. **Streaming CI Watcher & Per-Issue Finding Emission (`sandbox_executor/flow.py` / `flow/github/ci.py`)**:
   - Track individual check state transitions during `_wait_for_pending_ci()` / iteration monitoring.
   - Emit per-check `FIND-CI-{iteration:03d}-{slug}` findings as soon as any check transitions to `fail`, invoking a
     callback/dispatcher immediately while continuing to poll remaining `pending` checks until `pending == 0`.
2. **Parallel Per-Issue Resolver Coordinator (`sandbox_executor/entrypoint/review_loop.py` / `flow.py`)**:
   - Support spawning concurrent resolver runs (each scoped to its issue/finding in an isolated worktree or diff patch
     under the persistent review workspace volume).
   - Collect all resolver patches and `dispositions.json` outputs once all CI pipelines, reviewers, and active resolvers
     have finished.
   - Apply/merge all fixes into the execution branch, verify cleanly, and create **one single commit** and push per
     iteration.
3. **Hermetic Unit Tests (`apps/sandbox-executor/tests/`)**:
   - Verify that when `Test - Hygiene` fails on poll 1 (`pending=2, failed=1`) and `Test - Unit` fails on poll 3
     (`pending=0, failed=2`), resolver #1 is launched immediately at poll 1 without waiting for poll 3, resolver #2 is
     launched at poll 3, all pipelines are awaited, and both fixes are committed together in a single commit.

## Acceptance Criteria

1. The first failed check of a pipeline run starts the fixing work at once: the review loop does not wait for the
   remaining checks of that run before the resolver begins.
2. Before the resolver's fix is pushed, the flow waits until the pipeline run it is fixing has no pending check or the
   CI wait budget is spent, so the push does not cancel that run.
3. Every failed check of the fixed run that the resolver pass did not see is handed to the next resolver pass with its
   check name, run and failed steps, without waiting for the new head's pipeline to report it again.
4. The failure list of each fixed head (check name, run id, conclusion, failed steps) is carried in the checkpointed
   review state, so a resumed flow and the next iteration read it from there and do not depend on the run still being
   retrievable.
5. Each recorded failure also carries its failing test ids and the tail of its log.
6. A timing-gate, runner or cancelled failure is not handed to the resolver as a defect; it is rerun.
7. `fail-fast` stays off on the test matrices, so a failed leg does not cancel its siblings.
8. The resolver runs the tests in its own worktree before the push, so it confirms each fix without the pipeline.
9. Reviewer findings that arrive while the resolver is working join the same push.
10. Per-issue resolvers run in parallel in isolated worktrees, and all their fixes are verified together and committed
    and pushed as one commit per iteration that answers every failure of the run.
11. Hermetic tests cover a run where `Test - Hygiene` fails on poll 1 (`pending=2, failed=1`) and `Test - Unit` fails on
    poll 3 (`pending=0, failed=2`): the resolver starts at poll 1, the push waits for poll 3, and both failures reach a
    resolver pass without another pipeline run; `uv run pytest` passes.

## Notes

- Target repository: `holon-agentic-coder`.
- Must be executed through the 5-stage Holon flow (`holon flow`).
- Supersedes the naive single-failure abort approach and pairs directly with Bean 0234 (event-driven CI check progress
  reporting) and Bean 0241 (persistent review loop workspace volume).

## Audit (2026-11-21)

Still valid. Locations moved: the loop is `run_review_loop` in `flow/review/loop.py` and CI waiting is
`wait_for_pending_ci` in `flow/github/ci_wait.py` (the `sandbox_executor.flow` module reference above means the `flow/`
package). Overlaps Beans 0192 and 0345 on `flow/review/loop.py`.

## Maintainer direction (2026-11-24)

Maintainer's words: "in the review process, we shouldn't wait for the whole pipeline to finish. we should start on a new
iteration to fix the issue. that way we don't have to idle. while we're on the next iteration to fix the pipeline it
should also refer back to the complete pipeline failures so that we fix ALL the failing tests from the previous
iteration."

This confirms the decision above and makes two points binding:

1. **Never idle on a pipeline that has already failed.** The first failed check starts the fixing work at once; the flow
   does not wait for the remaining checks before the resolver begins (the fail-early rule of Beans 0383 and 0394).
2. **The fix covers the whole run, not only the first failure.** While the resolver works, the flow keeps collecting the
   results of that same pipeline run, and the resolver is given every failure of the run (each failed check, its failing
   tests and their output) before its fix is pushed. One push answers all the failures of the previous iteration, so the
   next pipeline run is not spent rediscovering the second and third failure.

Consequences to design for (agent's notes):

- **Do not cut the evidence short.** A push to the branch cancels the pipeline run in progress (`cancel-in-progress` is
  on for pull requests), which would throw away the failures not yet reported. The resolver's push therefore waits until
  the run it is fixing has finished or every one of its jobs has reported, whichever is first. The work starts early;
  only the push waits.
- **`fail-fast` stays off** on the test matrices for the same reason: a failed leg must not cancel its siblings, or the
  complete list of failures is never produced (this settles the `fail-fast` question left open in Bean 0400).
- **The failure list is carried in the checkpoint**, per head: check name, job, failing test ids and the tail of the
  log. A resumed flow, and the next iteration, read it from there and do not depend on the run still being retrievable.
- **Reproduce locally where possible.** The resolver runs the failing tests it was given in its own worktree, so it can
  confirm each fix before the push and does not need the pipeline to find out.
- **Noise is told apart from failures first**: a timing-gate or runner failure is not handed to the resolver as a defect
  (Beans 0404 and 0407); it is rerun.
- **Reviewer findings join the same push**: findings that arrive while the resolver is working are added to its list, as
  the decision above already says, so one consolidated commit answers reviewers and pipeline together.

Measured motivation (self-improvement audit, 2026-11-24): the review stage carried 9.2 hours of idle time in three days;
33 pipeline heads failed and each cost at least one more full run of about 8 minutes; the median pull request took 6
pipeline runs.

## Progress (PR #469)

Partial slice delivered via [PR #469](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/469), merged into
`main` (`3e9960ad`); readiness at merge: head `2d628e5a`, consensus ok, Stage 5 calibration ok, every PR check passed.
All 5 flow stages completed.

- Pre-push settle (`flow/review/fixed_run_failures.py`): the resolver's push waits for the fixed run's pending checks
  under the CI wait budget, so the push no longer cancels the run (AC 2).
- Per-head failure record in `review_state['fixed_runs']` (check name, run id, conclusion, failed steps,
  classification), carried in the checkpoint (AC 4, without test ids or log tails).
- Unseen defect failures of the fixed run are handed to the next pass as one `FIND-CI-<iter>-RUN` row; timing-gate,
  runner and cancelled failures are recorded but never handed (AC 3, AC 6 in part: no rerun yet).

Remaining: failing test ids and log tails per failure (AC 5), reviewer findings joining the same push (AC 9), parallel
per-issue resolvers with one consolidated commit (AC 10), the poll-1/poll-3 hermetic scenario (AC 11), and confirmation
of AC 1, 7 and 8. Bean stays open.

- **Intent-check companions (`fixed-run-logs-and-noise-rerun`):** `holon intent-check` reported 0 missing companions, 1
  warning (`docs/git_flow.md` shared hub), and 48 advisory proposed companions; all 48 excluded because
  `CiInspectionInputs.log_lookup` defaults to `None`, `ci_policy.summarise_ci_checks` keeps `NEUTRAL` passing, and
  `run_review_loop` signature is unchanged, avoiding overlap with sibling lanes.

## Progress (PR #473)

Delivered via [PR #473](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/473), merged into `main`
(`ff77b3bf`).

- **Readiness (`pr_readiness.py --record`)**: head `3ca90661` (MERGED), Consensus `APPROVED` (`a8b7146a`), Stage 5
  calibration `calibrate=success`
  (`plans/I-1796129923-fixed-run-logs-and-noise-rerun/P-1796129958-CLA-CO5.5_calibration.md`),
  `gates: consensus=ok, calibration=ok, pipeline=ok` (`16/16` CI checks `SUCCESS`).
- **Key Deliverables**:
  - **AC 5 (failing test IDs & log tails)**: `flow/github/stage5_test_failure.py` helpers wired via
    `flow/review/fixed_run_failures.py` (`gh_failed_log_lookup`, redacted 25-line / 1500-char `log_tail` and
    `failing_test_ids` surfaced in `FIND-CI-<iter>-RUN`), `flow/review/ci_inspection.py`
    (`CiInspectionInputs.log_lookup`), and `flow/lazy_exports_review.py`.
  - **AC 6 (timing/runner/cancelled reruns)**: `CANCELLED` and `STALE` checks treated as failed in
    `flow/github/ci_policy.py`; per-run noise reruns across mixed classes and beside defects in
    `flow/review/ci_noise_rerun.py` tracked in `review_state['ci_routing']['noise_rerun']` and excluded from
    `FIND-CI-<iter>` in `flow/review/loop.py`; documented in `docs/git_flow.md`.
- **Verification**: `uv run task lint` passed; `uv run task test` 11231 passed, 8 skipped.

Bean stays `in-progress`. Remaining: AC 9 (reviewer findings joining the same push), AC 10 (parallel per-issue resolvers
in isolated worktrees with one consolidated commit), and AC 11 (poll-1/poll-3 hermetic scenario), plus confirmation of
AC 1, 7 and 8.
