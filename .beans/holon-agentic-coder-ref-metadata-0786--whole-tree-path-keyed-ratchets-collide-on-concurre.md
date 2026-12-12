---
# holon-agentic-coder-ref-metadata-0786
title: "Whole-tree path-keyed ratchets collide on concurrent module splits; guard in Stage 3 admission and ratchet keys"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-3
  - holon-agentic-coder
  - holon-coherence
created_at: 2026-12-06T21:43:14Z
updated_at: 2026-12-07T02:21:16Z
---

## Notes

Found by the 2026-12-06T21:38:10Z fifth-merge self-improvement audit (`holon-coherence#141` + `holon-coherence#142`
batch merge turning `holon-coherence` `main` red at `12617509`; follows up Bean `0725` Options 1 and 3).

### Evidence

- `COH #141` (`4ebb4eff`, Bean `0776` v2) added `tests/test_shallow_wrapper_ratchet.py`, whose path-keyed
  `SHALLOW_WRAPPER_ALLOWANCE` named
  `scripts.ci_timing_gate:{TimingRecord.to_json,count_new_tests,notice,rolling_median}`.
- `COH #142` (`12617509`, Bean `0719`) split `scripts/ci_timing_gate.py` into `scripts/ci_timing_record.py` and
  `scripts/ci_timing_verdict.py`.
- Both PRs had disjoint touch sets, passed their own PR CI independently, and merged at `2026-12-06T21:22:40Z` (without
  a recorded `batch-readiness.jsonl` check — last entry `2026-12-05T14:16:34Z`). Combined `main` (`12617509`)
  immediately went RED on `Test - Unit` (`2 failed` in `tests/test_shallow_wrapper_ratchet.py`), halting Bean `0762` in
  Stage 2 re-plan (`21:24:41Z`), halting `COH #143` (`0743` s2) in Stage 4 after 3/3 `APPROVED` (`21:31:07Z`), and
  requiring emergency repair Bean `0783` (`COH #144`, `11.3m`).
- Bean `0725` implemented harness-side `combined_check.py` (Option 2) and noted that Options 1 (Stage 3 admission guard
  on whole-tree guard files) and 3 (symbol-keyed or move-resilient ratchet allowances) belong in the target
  repositories.

### Proposed Change

1. **`holon-agentic-coder` Stage 3 admission (Option 1 from `0725`):** allow a repository config/registry (e.g. under
   `holon-config/hygiene/`) to declare whole-tree guard files (such as `tests/test_shallow_wrapper_ratchet.py`,
   `tests/test_broad_except_ratchet.py`, `tests/test_complexity_gate.py`, `tests/test_sys_exit_ratchet.py`) so Stage 3
   admission treats creating, deleting, or renaming modules under guarded scan roots as overlapping any in-flight flow
   that edits a whole-tree guard file (and vice versa).
2. **`holon-coherence` ratchet keying (Option 3 from `0725`):** key whole-tree ratchet allowances
   (`SHALLOW_WRAPPER_ALLOWANCE`, `BROAD_EXCEPT_ALLOWANCE`, `SYS_EXIT_ALLOWANCE`) or declare the guard list under
   `holon-config/hygiene/` so module splits either move allowances seamlessly or trigger the Stage 3 admission overlap
   guard.

### Expected Gain & Cost

- Prevents cross-PR semantic breakages of `main` between whole-tree ratchets and file splits even when a batch sweep
  merges concurrent green PRs (`~11–30m` repair flow + blocked concurrent flows saved per incident).
- Cost: one small `holon-agentic-coder` admission check + tests, and one `holon-coherence` config/ratchet follow-up.
- 2026-12-06T23:38:13Z: Fifth-merge audit (2026-12-06T23:29:16Z): second whole-tree ratchet collision occurred on HAC
  #616 (9fba42b6, added TEST_MODULE_MAX_LINES=900 to scripts/check_module_budgets.py) + HAC #617 (a2eae914, grew
  test_children.py 891L -> 914L in iter 1), turning HAC main RED (a2eae914..debd441f) on hygiene/stress/unit (0787);
  include whole-tree test/module-budget limit edits in the Stage 3 guard.
- 2026-12-07T00:21:52Z: Launched HAC slice 1 flow hac-whole-tree-ratchets-admit (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main ef28e340; adds Stage 3 admission whole-tree ratchet guard and config;
  Coherence slice queued behind HAC merge.
- 2026-12-07T01:45:15Z: Post-merge: HAC PR #630 (hac-whole-tree-ratchets-admit, merge commit 83ccf7d5) merged
  2026-12-07T01:40:42Z: added holon-config/hygiene/whole_tree_ratchets.json and Stage 3 admission whole-tree ratchet
  conflict detection in sandbox_executor.flow.whole_tree_ratchets, touch_set_overlap.py, and admission_decision.py.
  Readiness (pr_readiness.py --record): head 2e448855 (MERGED), APPROVED on ec913713, Stage 5 calibrate=success
  (plans/I-1796602987-hac-whole-tree-ratchets-admit/P-1796603344-ANA-G4N_calibration.md), gates consensus=ok,
  calibration=ok, pipeline=ok, 18/18 CI SUCCESS. Bean stays in-progress for Coherence slice
  (todo/intent-0786-coh-register-whole-tree-ratchets.json).
- 2026-12-07T01:55:24Z: Launched Coherence slice flow coh-reg-whole-tree-ratchets (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green Coherence main 97201a6e.

## Acceptance

- [x] `holon-agentic-coder` Stage 3 admission detects conflict between any flow adding/removing/renaming files under a
      guarded source root and any concurrent flow editing a declared whole-tree ratchet test file.
- [x] `holon-coherence` registers its whole-tree ratchet test files (including `tests/test_shallow_wrapper_ratchet.py`)
      and/or updates ratchet allowance matching so splits do not silently break `main`.
- [x] Hermetic tests in both repositories pass via `uv run pytest` with self-explaining code.

## Resolution

Delivered across both target repositories (HAC
[#630](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/630) `83ccf7d5` + COH
[#152](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/152) `20a311a7` are now both merged):

### HAC Slice 1 — [PR #630](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/630) (`hac-whole-tree-ratchets-admit`, `83ccf7d5`)

- **Key Architectural Deliverables**: Added `holon-config/hygiene/whole_tree_ratchets.json` declaring guarded scan roots
  and whole-tree ratchet test/script paths, implemented `sandbox_executor.flow.whole_tree_ratchets`, and integrated
  whole-tree ratchet vs. scan-root conflict detection into `touch_set_overlap.py` and `flow/admission_decision.py`
  (`_conflict`) with zero-conflict fallback when no config exists.
- **Verification & Tests**: Added hermetic tests in `tests/flow/test_admission_whole_tree_ratchets.py` and extended
  `tests/flow/test_admission.py`; `pr_readiness.py --record`: head `2e448855` (MERGED), Review Verdict `APPROVED` on
  `ec913713`, Stage 5 calibration `calibrate=success`
  (`plans/I-1796602987-hac-whole-tree-ratchets-admit/P-1796603344-ANA-G4N_calibration.md`), gates
  `consensus=ok, calibration=ok, pipeline=ok`, 18/18 PR CI checks `SUCCESS`.

### Coherence Slice 2 — [PR #152](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/152) (`coh-reg-whole-tree-ratchets`, `20a311a7`)

- **Key Architectural Deliverables**: Added `holon-config/hygiene/whole_tree_ratchets.json` (`schema_version: 1`)
  declaring guarded `scan_roots` (`src`, `scripts`) and all 10 whole-tree `ratchet_files`
  (`scripts/check_module_budgets.py`, `tests/test_broad_except_ratchet.py`, `tests/test_complexity_baseline.py`,
  `tests/test_function_complexity_ratchet.py`, `tests/test_import_cycle_ratchet.py`, `tests/test_module_budgets.py`,
  `tests/test_return_annotation_ratchet.py`, `tests/test_shallow_wrapper_ratchet.py`, `tests/test_sys_exit_ratchet.py`,
  `tests/test_typecheck_gate.py`).
- **Verification & Tests**: Added `tests/test_whole_tree_ratchets_registry.py` (`3 passed in 0.02s`), plus
  `tests/test_whole_tree_ratchets_registry.py tests/test_repo_self_doc.py tests/test_ci_bookkeeping_gate.py tests/test_module_budgets.py`
  (`359 passed in 1.78s`), `uv run task lint` (`All checks passed!`, `609 files already formatted`), `uv run mypy`
  (`Success: no issues found in 208 source files`), and `uv run pytest -q`
  (`2544 passed, 4 skipped, 9 deselected in 63.62s`). `pr_readiness.py --record`: head `f6b7b8e4` (MERGED at
  `2026-12-07T02:16:11Z`), Review Verdict `APPROVED` on `2c2273ca`, Stage 5 calibration `calibrate=success`
  (`plans/I-1796608418-coh-reg-whole-tree-ratchets/P-1796608445-ANA-G4N_calibration.md`), gates
  `consensus=ok, calibration=ok, pipeline=ok`, 12/12 PR CI checks `SUCCESS`, and `main_ci_check.py`: `MAIN GREEN` on
  `20a311a7`.
- **Holon Flow Traversal**: All 5 stages (Intent `I-1796608418-coh-reg-whole-tree-ratchets` -> Plan
  `P-1796608445-ANA-G4N` -> Execute `E-1796608621-ANA-G4N` -> Review Loop 1 full review -> Calibration) completed
  successfully.
