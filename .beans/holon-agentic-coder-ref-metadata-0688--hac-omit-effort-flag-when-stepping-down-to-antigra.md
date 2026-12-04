---
# holon-agentic-coder-ref-metadata-0688
title: "HAC: omit --effort flag when stepping down to antigravity-agent models that reject --effort"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - runners
  - flow
  - quota
created_at: 2026-12-03T17:08:10Z
updated_at: 2026-12-04T02:39:53Z
---

## Problem

When `antigravity-agent` steps down on quota exhaustion to a model that does not support `--effort` (such as
`gemini-4-argon`), the runner still passes `--effort "medium"`, causing an immediate CLI error (`exit code 1`) and
aborting Stage 4 review instead of recovering via the quota ladder.

## Evidence

- `hac-break-flow-stage-sccs` ([PR #524](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/524), Bean
  `0531` Slice 7) Stage 4 reviewer dispatch halted at iteration 3 with:
  `Reviewer 1: antigravity-agent / gemini-4-argon: FAILED (the reviewer exited with code 1 (other: error: invalid model selection (--model "gemini-4-argon" --effort "medium"): --effort is not supported for model "gemini-4-argon"))`.

## Proposed Change

Check model capability metadata (`agent_defaults.py` / `agent_capabilities.py` / `runners/antigravity.py`) before
appending `--effort` in `antigravity-agent` CLI arguments so models that reject `--effort` omit that flag during both
primary runs and intra-run quota step-downs.

## Acceptance Criteria

- [x] `antigravity-agent` omits `--effort` whenever the selected (or stepped-down fallback) model does not support
      `--effort` (verified for `gemini-4-argon` and siblings).
- [x] Unit tests assert `--effort` omission on unsupported fallback models.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Merged (`hac-antigravity-omit-effort`):**
  [PR #556](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/556) merged into `main` as
  `06c56380cfa962329f7ee6196e1b958c97269ce4` after completing all 5 stages cleanly (`antigravity-agent` /
  `gemini-4-neon`), updating `runners/antigravity.py` and `agent_runner.py` (`AntigravityAgentRunner.compose_cmd`) to
  omit `--effort` when unsupported by the selected or stepped-down fallback model (`gemini-4-argon` and siblings) with
  hermetic coverage in `test_agent_runner.py`, `test_runner_specs.py`, and `test_models_cli.py`. Verified via
  `pr_readiness.py 556 --record` (`READY`, head `0145a063b48a22f46412e65faf956ba60be44eb8`, consensus `APPROVED` on
  `552a7fd4`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796340447-hac-antigravity-omit-effort/P-1796340470-ANA-G4N_calibration.md`, Predicted EV `62.92` / Actual EV
  `74.43`, ΔEV `+11.51`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-antigravity-omit-effort`, local/remote `I-1796340447-hac-antigravity-omit-effort/*` branches, and state file
  pruned.
