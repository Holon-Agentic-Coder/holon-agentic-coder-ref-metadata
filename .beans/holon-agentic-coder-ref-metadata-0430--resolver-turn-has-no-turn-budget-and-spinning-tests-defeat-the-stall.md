---
# holon-agentic-coder-ref-metadata-0430
title: "The review-loop resolver turn has no turn budget, and a spinning test run defeats the stall budget"
status: completed
type: bug
priority: high
tags:
  - flow
  - budgets
  - stage-4
  - holon-agentic-coder
created_at: 2026-11-24T15:55:00Z
updated_at: 2026-12-09T20:56:17Z
---

## Problem

On 2026-11-24 the Stage 4 resolver container for bean 0405 (`festive_swirles`, PR #275, `claude-fable-5-2`) was
dispatched at 13:45:14Z and was still running at 15:49Z (2 h 4 min) with the flow log silent since 13:45:17Z. The
wrapper had `HOLON_TURN_STALL_SECONDS=600` and the default 3600 s turn budget. Neither fired.

Two gaps in `sandbox_executor/turns.py` and `entrypoint/review_loop.py`:

1. The resolver calls `run_turn(cmd, cwd=repo_dir, turn_budgets=...)` with no `watch_path` and no `watch_tree`.
   `turn_observable` is therefore false and `_turn_breach` never fires. The only bound left is the stall window, so the
   resolver turn is effectively unlimited whenever the stall window keeps being reset.
2. The stall window is reset by tool progress: any descendant of the runner that burns at least
   `TOOL_CPU_PROGRESS_SECONDS` (0.5 s) of CPU in a `TOOL_SCAN_INTERVAL_SECONDS` (10 s) scan counts as activity. The
   agent here looped an A/B timing harness (`ab.sh` running `pytest -n auto` many times, container CPU about 1200
   percent), so the stall budget was reset every ten seconds for two hours. A hung or merely endless test loop looks
   identical to progress.

In this occurrence the agent was genuinely working (it was benchmarking the test suite for the speed-up task), so the
outcome was benign, but nothing would have cut it had it been stuck in a spinning child.

## Occurrence 2026-11-24 (17:26Z): the unbounded turn ended in SIGABRT

The same resolver container (`festive_swirles`) ran 221 min (dispatched 13:45:14Z, `docker events` die at 17:26:20Z with
`execDuration=13264`, container exit code 1, no `oom` event). The agent inside reported exit code -6 (SIGABRT), and the
flow failed at 17:32:22Z with `review: failed (227.5 min / 120 min)`: the 120 min review iteration budget was exceeded
by 107 min without cutting the turn, which confirms the missing resolver bound. The flow log was silent from 13:45:17Z
to 17:32:22Z. The turn left 18 modified test files (835 insertions, 422 deletions) uncommitted in the worktree; they
were saved to a patch outside it. The abort cause itself is unconfirmed (see bean 0432). Likely a long-lived runner
failing after hours of accumulated output, which a bounded turn would have prevented.

## Fix direction

- Give the resolver turn a bound that does not depend on artefact progress: apply `turn_seconds` as a wall-clock ceiling
  on the whole resolver turn (or watch the worktree), so a resolver cannot outlive the turn budget.
- Count tool CPU as progress only for a bounded time per response (for example cap consecutive tool-progress resets at
  the turn budget), so a spinning child cannot hold the stall window open indefinitely.
- Log a periodic heartbeat naming the live descendants while a turn is held open by tool progress, so the flow log is
  not silent for hours.

## Acceptance (slice 1: the resolver turn watches its worktree)

- The Stage 4 resolver turn watches its worktree, so the turn budget (HOLON_TURN_TIMEOUT_SECONDS, default 3600 s) ends a
  resolver turn that changes no file in the worktree for that long, and the flow reports it as 'Resolver agent timed
  out' instead of letting the turn run unbounded.
- The resolver's command, working directory, stall budget, exit-code and quota handling and dispositions parsing are
  unchanged, and run_turn, the executor, planner and merge-conflict-resolver turns are unchanged.
- apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical; uv run pytest and uv run task
  lint pass.

## Acceptance (slice 2: the shared agent turn watches its worktree)

- Every agent turn started through run_agent_turn (the merge-conflict resolver, the Stage 3 test-fix turn and the Stage
  3 self-explaining repair turn) watches its worktree, so the turn budget (HOLON_TURN_TIMEOUT_SECONDS, default 3600 s)
  ends a turn that changes no file in the worktree for that long and the caller gets today's 'agent turn timed out'
  failure verdict.
- run_agent_turn keeps its signature, command building, working directory, stall budget and exit-code and usage-limit
  handling, and run_turn, the Stage 4 resolver turn and the executor turn are unchanged.
- Every existing test passes unchanged; apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is
  byte-identical; uv run pytest and uv run task lint pass.

## Notes

- Related: 0384 (stall budget too short for Fable), 0394 (no unnecessary waiting), 0425 (review iterations on Fable are
  slow). Target repository: holon-agentic-coder, flow `unit-suite-slowest-tests-speedup`.
- 2026-12-09T19:57:22Z: Intent drafted: todo/intent-0430-hac-resolver-turn-watches-tree.json (slug
  hac-resolver-turn-watches-tree; 3 files: entrypoint/review_loop.py, tests/test_review_loop_resolver.py,
  tests/test_review_resolver_turn_budgets.py). Slice 1: the resolver run_turn gets watch_tree=repo_dir so the turn
  budget can fire; 4 existing kwargs-pinning tests updated (baked in). Prototype on e66753a8: full uv run task test
  14683 passed, 10 skipped; task lint green; patch todo/prototype-hac-resolver-turn-watches-tree.patch. Coverage
  todo/intent-coverage-0430-hac-resolver-turn-watches-tree.json (None). launch_readiness: no overlap. Remaining:
  merge-conflict-resolver turn, tool-progress reset cap, heartbeat.
- 2026-12-09T20:06:01Z: Intent drafted: todo/intent-0430-hac-agent-turn-watches-tree.json (slug
  hac-agent-turn-watches-tree; 2 files: entrypoint/conflict_resolver.py, new tests/test_agent_turn_watches_tree.py).
  Slice 2: run_agent_turn (callers: conflict resolver, Stage 3 test-fix turn, self-explaining repair turn) passes
  watch_tree=repo_dir. Prototype on e66753a8: full uv run task test 14684 passed, 10 skipped; task lint green; patch
  todo/prototype-hac-agent-turn-watches-tree.patch. Coverage todo/intent-coverage-0430-hac-agent-turn-watches-tree.json
  (None); slice-1 coverage file updated to exclude slice-2 items (still None). Disjoint from slice 1. launch_readiness:
  no overlap.
- 2026-12-09T20:30:51Z: PR #733 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/733), head
  8b7ea0e53e433ee5695dcb5a2efef3adef64cf07, consensus approved, calibrated
  (plans/I-1796846382-hac-resolver-turn-watches-tree/P-1796846431-CLA-CO5.5_calibration.md), model claude-opus-5-5,
  MERGEABLE/CLEAN
- 2026-12-09T20:45:23Z: PR #735 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/735), head
  21fb33abc92e1904d0764d061abb98fda4e69803, approved (3/3 reviewers, consensus), calibrated
  (plans/I-1796846907-hac-agent-turn-watches-tree/P-1796846939-CLA-CO5.5_calibration.md), CI success, MERGEABLE/CLEAN,
  model claude-opus-5-5 on claude-agent

## Resolution

Delivered via [PR #733](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/733) (resolver turn watches its
worktree) and [PR #735](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/735) (shared agent turn watches
its worktree).

Merged into `main`: PR #733 (`54cd196`), PR #735 (`024f1f5`).
