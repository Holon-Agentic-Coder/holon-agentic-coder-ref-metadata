---
# holon-agentic-coder-ref-metadata-0697
title:
  "HAC: antigravity quota ladder steps down to gemini-4-argon, which agy 1.5.23 rejects as unknown model; invalid-model
  exit halts Stage 3 instead of skipping to next rung"
status: completed
type: task
priority: normal
created_at: 2026-12-04T03:12:11Z
updated_at: 2026-12-05T14:48:56Z
---

## Problem

`runners/antigravity.py:269` declares
`quota_fallback_ladder=("gemini-4-neon", "gemini-4-argon", "gemini-4-hydrogen", "gemini-3.8-flash")`, but the installed
`agy` CLI (antigravity-agent 1.5.23) lists only Gemini 4 Neon, Carbon and Hydrogen (plus Orchestrator models). After a
neon quota exit (exit 3, `resets 2026-12-08T12:33Z`), the engine stepped down to `gemini-4-argon`; the executor exited 1
in 7.6 s with
`error: invalid model selection (--model "gemini-4-argon" --effort ""): model gemini-4-argon is not recognized as a known model`.
The flow treated that as a terminal Stage 3 failure ("Execution produced no changes") instead of skipping the unknown
rung, and the wrapper did not continue to `gemini-4-hydrogen`.

## Evidence

- Flow `hac-ci-gate-core-workflows` (2026-12-04): `E-1796353882-ANA-G4A` ledger row `error_context` above; log
  `todo/flow-hac-ci-gate-core-workflows.log` lines ~110-178.
- Flow `hac-typecheck-ci-job` (2026-12-04): same failure on `E-1796353898-ANA-G4A` (exit 1 in 0.1 min after the neon
  quota step-down); log `todo/flow-hac-typecheck-ci-job.log` lines ~118-185.

## Proposed Change

Replace `gemini-4-argon` (and `gemini-3.8-flash`) in the antigravity ladder with models `agy models` reports (e.g.
`gemini-4-carbon`), or validate each rung against discovered models before stepping down and skip unknown rungs; treat
an "invalid model selection" exit after a step-down as a ladder skip, not a stage failure. Update the harness ladder
text (AGENTS.md, holon-flow.md, SKILL.md) to match.

## Acceptance Criteria

- [ ] A neon quota step-down never dispatches a model that `agy` does not recognise; unknown rungs are skipped.
- [ ] Hermetic tests cover the ladder against the discovered model list; `uv run pytest` and `uv run task lint` pass.

## Flow notes

- parked 2026-12-04T05:17:44Z: Stage 3 admission refused `hac-agy-ladder-known-models` (plan P-1796361186-CLA-CO5.5, EV
  38.42) on touch-set overlap: PR #577 (hac-library-sys-exit) on `runners/antigravity.py`; PR #571
  (hac-antigravity-token-usage) on `tests/test_agent_runner.py`; local flow hac-break-remaining-sccs on
  `entrypoint/executor/outcome.py`, `tests/test_executor_empty_diff.py`, `tests/test_executor_outcome.py`. Resume from
  checkpoint
  `apps/holon-agentic-coder/flow-hac-agy-ladder-known-models/.holon/flow/checkpoint-hac-agy-ladder-known-models.json`
  (`--checkpoint`, no `--bean`) when those three merge or release the files.
- resumed 2026-12-05T10:03:41Z: #577 and #571 merged 2026-12-05; hac-break-remaining-sccs worktree gone. Resuming from
  checkpoint on claude-agent/claude-opus-5-5.
- parked 2026-12-05T11:05:19Z: Stage 3 finished once (E-1796465133-CLA-CO5.5, pushed at `2826862b`), but its executor
  also patched the known HAC main-red files outside scope (`flow/lazy_exports.json`, `flow/review/workspace.py`,
  `tests/flow/review/test_loop_modules.py`), which collides with fix PR #597. A Docker `--rm` hang held the stage (beans
  0733/0734), I stopped the flow (CF-0123), and the resume re-ran Stage 3 from the plan tip (bean 0736). I stopped that
  rerun on coordinator instruction (CF-0121/0122). Its partial diff is saved in
  `todo/flow-hac-agy-ladder-known-models-rerun-partial.patch`; the worktree is clean on the E-1796468562 branch. Resume
  from checkpoint (`--checkpoint`, no `--bean`) after PR #597 merges; E-1796465133 then has to be discarded or reverted
  of the main-red edits, because the main-red files must not enter this PR.
- resumed 2026-12-05T13:17:39Z: `--from-stage plan` on claude-agent/claude-opus-5-5 after #597/#598 made HAC main green
  (d2c8d6a); fresh Stage 3 from the refreshed plan tip P-1796361186. E-1796465133 (main-red edits) is not reused; the
  local stopped-rerun branch E-1796468562 is kept as `refs/backup/E-1796468562-CLA-CO5.5-stopped-rerun`.
- approved and calibrated 2026-12-05T14:11:44Z: PR #604 (E-1796476803-CLA-CO5.5), Stage 3 21 min (13000 passed),
  consensus 3/3 at review iteration 2 (iteration 1: 2 important + 3 nits, all resolved), calibration in PR diff (EV
  38.42 predicted, 59.89 actual), MERGEABLE/CLEAN, CI green. Diff holds none of the former main-red files. Awaiting
  maintainer merge.

## Resolution (merged)

Delivered via [PR #604](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/604), merged into `main`
(`d109cdf`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Antigravity ladder skips rungs agy does not recognise; an invalid-model exit after a step-down is a
  ladder skip, not a stage failure; hermetic tests cover the ladder against the discovered model list. Acceptance met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
