---
# holon-agentic-coder-ref-metadata-0686
title: "HAC: stub check_image_source_commit in test_preflight_cooldown and auto-clear FIND-CI in-loop on green CI"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - flow
  - review
  - tests
created_at: 2026-12-03T15:57:49Z
updated_at: 2026-12-04T02:39:53Z
---

## Problem

In Stage 4 of `holon-agentic-coder`, two bugs combined to halt
[PR #513](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/513) (`hac-turn-tool-call-telemetry`, Bean
`0680`) on `no-convergence` at iteration 7 despite `18/18` green GitHub CI checks and `3/3` `APPROVED (0/0/0)` reviewer
votes:

1. `apps/sandbox-executor/tests/test_preflight_cooldown.py::test_preflight_gate_exempts_host_local_pi_from_active_cooldown`
   does not stub `check_image_source_commit` (added to `preflight.py` in `#482`), causing the test to fail inside role
   containers where no host Docker daemon socket is reachable.
2. `flow/review/carried_findings.py:_clear_stale_ci_finding` (`#508`) only runs at checkpoint resume pre-pass and only
   clears pure `FIND-CI-*` entries without clearing mixed `Local tests failed ... Failed CI checks:` findings in-loop
   when GitHub CI subsequently passes `18/18`.

## Evidence

- `PR #513` iteration 5 (after merging `#482` via `origin/main` at `5e3fab5f`) saw `unit (macos-latest, shard 2 of 2)`
  cancelled and ran container local tests, introducing `FIND-CI-005` (`test_preflight_cooldown.py:198`
  out-of-touch-set).
- Iterations 6 and 7 both passed `18/18` GitHub CI checks and received `3/3 APPROVED (0/0/0)`, yet halted on
  `rejected: no-convergence` because `FIND-CI-005` remained `open`.

## Proposed Change

1. Stub `check_image_source_commit` cleanly in `apps/sandbox-executor/tests/test_preflight_cooldown.py`.
2. Auto-clear stale sole `FIND-CI-*` carried findings in-loop once GitHub CI on the same head passes `100%` (matching
   Stage 4's CI-supersedes-local-test authority).

## Acceptance Criteria

- [x] `test_preflight_cooldown.py::test_preflight_gate_exempts_host_local_pi_from_active_cooldown` passes hermetic
      without a host Docker daemon socket.
- [x] In-loop Stage 4 clears a sole carried `FIND-CI-*` finding (including mixed local-test + CI findings) when GitHub
      CI on the same head passes completely.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 ([PR #551](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/551), merged into `main` as
  `ac6b64a6d363ff5847768ce985862dfbe523ded0`, `hac-stub-test-preflight-cooldown`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`, zero fallbacks), stubbing `check_image_source_commit` in
  `tests/test_preflight_cooldown.py` (`408L`) so `test_preflight_gate_exempts_host_local_pi_from_active_cooldown` passes
  hermetically without a host Docker socket (AC 1). Verified via `pr_readiness.py 551 --record` (`READY`, head
  `9a4e91902b433a1c348e08114452948603d37e37`, consensus `APPROVED` on `be2b52ee`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796336943-hac-stub-test-preflight-cooldown/P-1796336970-ANA-G4N_calibration.md`, Predicted EV `35.45` /
  Actual EV `40.85`, ΔEV `+5.40`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-stub-test-preflight-cooldown`, local/remote `I-1796336943-hac-stub-test-preflight-cooldown/*` branches, and
  state file pruned.
- **Slice 2 ([PR #558](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/558), merged into `main` as
  `70c0647ba04a9916ac50d276e951c227e6e92461`, `hac-inloop-clear-stale-find-ci`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), auto-clearing stale sole `FIND-CI-*` carried findings (including mixed
  local-test + CI findings) in-loop inside `flow/review/carried_findings.py` (`292L`) and `flow/review/loop.py` (`945L`,
  `<= 950L`) whenever GitHub CI passes completely (`_ci_status_is_green`, `not ci_finding`) so Stage 4 converges (AC 2).
  Verified via `pr_readiness.py 558 --record` (`READY`, head `0f320b5c44f865468c9dda0c57dbd1d21e26d442`, consensus
  `APPROVED` on `c4de7bae`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796340631-hac-inloop-clear-stale-find-ci/P-1796340656-ANA-G4N_calibration.md`, Predicted EV `60.73` / Actual
  EV `75.33`, ΔEV `+14.60`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-inloop-clear-stale-find-ci`, local/remote `I-1796340631-hac-inloop-clear-stale-find-ci/*` branches, and
  state file pruned.
