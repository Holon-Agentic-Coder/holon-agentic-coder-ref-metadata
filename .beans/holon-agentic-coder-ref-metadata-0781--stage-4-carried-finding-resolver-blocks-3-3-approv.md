---
# holon-agentic-coder-ref-metadata-0781
title:
  "Stage 4 carried-finding resolver blocks 3/3-approved green-CI exit when applied without a new commit and skips
  multi-CI clearing"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - review
  - resolver
  - holon-agentic-coder
created_at: 2026-12-06T21:17:47Z
updated_at: 2026-12-06T23:13:56Z
---

## Notes

Found by the 2026-12-06 fifth-merge self-improvement audit (`COH #135`, `todo/flow-coh-exit-boundary-ret-typing-v2.log`
lines 3256–3536).

### Evidence

- On `holon-coherence#135` (`2026-12-06T13:43:49Z`–`13:52:38Z`), maintainer commit `8f89d6d5` fixed
  `plans/.../P-1796477147-CLA-CO5.5.md` and `b441bb77` merged `origin/main` before Stage 4 resumed with `18` carried
  findings (`FIND-CI-001`..`017`, `FIND-CI-017-RUN`).
- `_clear_stale_ci_finding` (`apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py:173`) only
  clears when `_is_sole_ci_finding(carried)` (`len(carried) == 1`), so `18` carried `FIND-CI-*` findings with green CI
  on `b441bb77` were not cleared before iteration 18.
- `resolve_carried_first` (`carried_findings.py:216-221`) saw `outcome.pushed == False` (the tree was already clean and
  fixed on `b441bb77`), so all `18` `"applied"` dispositions stayed in `pending_dispositions` with `commit_sha=None`.
- Iteration 18 then returned `3/3 APPROVED (0/0/0)` and green CI, yet `_evaluate_approved_exit` (`loop_state.py:209`)
  ran `undisposed(state.carried_rows, state.pending_dispositions)`, where `is_disposed`
  (`review_finding_outcomes.py:15`) rejects `"applied"` with empty `commit_sha`. Consensus blocked
  (`Consensus blocked at iteration 18: 18 finding(s) without a resolver outcome`), wasting `9.6 min` and `2` extra CI
  heads across iterations 19 (`6.8m`, Reviewer 1 flip) and 20 (`2.8m`).

### Proposed Change

1. In `carried_findings.py`, clear all carried `FIND-CI-*` findings (not only `_is_sole_ci_finding` when `len == 1`)
   whenever `probe_ci()` confirms CI on `run.target.head_sha` is already green.
2. When `resolve_carried_first` returns `disposition == "applied"` on a clean tree (`outcome.pushed == False`) because
   an existing head commit already fixed the finding and CI is green, stamp `commit_sha = run.target.head_sha` (or
   resolve cleanly) instead of leaving `pending_dispositions` undisposed at `_evaluate_approved_exit`.

### Expected Gain & Cost

- Saves `~9.6 min` and `2` redundant CI heads whenever a resumed multi-CI-failure PR is already fixed on `head_sha`.
- Cost: small targeted fix in `carried_findings.py` and `loop_state.py` with hermetic tests.
- 2026-12-06T21:38:05Z: Launched flow hac-carried-finding-clean-tree (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T22:22:22Z: PR #620 ready for maintainer merge: head 043db609, consensus APPROVED on 88b9d7aa, Stage 5
  calibrated (P-1796593211-ANA-G4N_calibration.md, EV predicted 71.41, actual 73.66, delta +2.25), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions.

## Acceptance

- `_clear_stale_ci_finding` / `_run_pre_iteration_carried_pass` clears multiple carried `FIND-CI-*` findings (not only a
  single finding) when CI on `head_sha` is already green.
- A carried-finding resolver pass that returns `disposition == "applied"` on a clean tree without a new push
  (`pushed=False`) does not block a subsequent `3/3 APPROVED` green-CI consensus exit when CI is green on `head_sha`.
- Hermetic tests in `apps/sandbox-executor/tests/flow/` cover both multi-CI carried clearing and clean-tree carried
  `applied` exit, passing `uv run pytest` and `uv run task lint`.

## Resolution

Delivered via [PR #620](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/620) and merged into `main`
(`ca004c7b`, `2026-12-06T23:05:27Z`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**: `READY` — head `043db609`, `APPROVED` on `88b9d7aa`, Stage 5
  calibrated (`plans/I-1796593182-hac-carried-finding-clean-tree/P-1796593211-ANA-G4N_calibration.md`), `18/18` CI
  checks passed (`consensus=ok, calibration=ok, pipeline=ok`).
- **Key Architectural Deliverables**: Updated
  `apps/sandbox-executor/src/sandbox_executor/flow/review/carried_findings.py` so multi-CI carried `FIND-CI-*` findings
  clear when CI on `head_sha` is already green and clean-tree `applied` carried-finding outcomes no longer block
  `3/3 APPROVED` green-CI consensus exits.
- **Verification & Tests**: Added hermetic tests in
  `apps/sandbox-executor/tests/flow/review/test_carried_finding_clean_tree.py`; all `18/18` PR CI jobs green.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`I-1796593182-hac-carried-finding-clean-tree`, `P-1796593211-ANA-G4N`, `E-1796593680-ANA-G4N`).
