---
# holon-agentic-coder-ref-metadata-0688
title: "HAC: omit --effort flag when stepping down to antigravity-agent models that reject --effort"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - runners
  - flow
  - quota
created_at: 2026-12-03T17:08:10Z
updated_at: 2026-12-03T23:26:10Z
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

- [ ] `antigravity-agent` omits `--effort` whenever the selected (or stepped-down fallback) model does not support
      `--effort` (verified for `gemini-4-argon` and siblings).
- [ ] Unit tests assert `--effort` omission on unsupported fallback models.
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution
