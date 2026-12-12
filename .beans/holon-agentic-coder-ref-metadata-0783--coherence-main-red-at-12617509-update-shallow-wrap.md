---
# holon-agentic-coder-ref-metadata-0783
title: "Coherence main red at 12617509: update SHALLOW_WRAPPER_ALLOWANCE for ci_timing_gate split"
status: completed
type: bug
priority: critical
created_at: 2026-12-06T21:27:13Z
updated_at: 2026-12-06T23:15:39Z
---

## Notes

`holon-coherence` `main` CI turned red at `12617509` (workflow run `47703516624`, `unit (ubuntu-latest)` and
`unit (macos-latest)` failed `2 failed, 2514 passed` in `tests/test_shallow_wrapper_ratchet.py`):

- Merging Coherence PR `#141` (`4ebb4eff`, adding `tests/test_shallow_wrapper_ratchet.py`) and PR `#142` (`12617509`,
  splitting `scripts/ci_timing_gate.py` into `scripts/ci_timing_record.py` and `scripts/ci_timing_verdict.py`) together
  left 4 moved wrapper paths in `SHALLOW_WRAPPER_ALLOWANCE`:
  - `scripts.ci_timing_gate:TimingRecord.to_json` $\rightarrow$ `scripts.ci_timing_record:TimingRecord.to_json`
  - `scripts.ci_timing_gate:notice` $\rightarrow$ `scripts.ci_timing_record:notice`
  - `scripts.ci_timing_gate:count_new_tests` $\rightarrow$ `scripts.ci_timing_verdict:count_new_tests`
  - `scripts.ci_timing_gate:rolling_median` $\rightarrow$ `scripts.ci_timing_verdict:rolling_median`
- Total wrapper count remains `50`; detector logic and cap (`SHALLOW_WRAPPER_TOTAL_CAP = 50`) stay unchanged.

- main_ci_check 2026-12-06T21:30:20Z: `Holon-Agentic-Coder/holon-coherence` head
  `12617509ba45e6991f22b1c7545fff587d397463` red on unit (macos-latest), unit (ubuntu-latest); PR #142
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/142); sweep #140, #141, #142.
- 2026-12-06T21:40:54Z: PR #144 ready for maintainer merge: head 0c92f311, consensus APPROVED on 75a88f05, Stage 5
  calibrated (P-1796592542-ANA-G4N_calibration.md, EV predicted 1.07, actual 0.39, delta -0.68), 12/12 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions.

## Acceptance

- `tests/test_shallow_wrapper_ratchet.py` updates the 4 moved `ci_timing_*` entries in `SHALLOW_WRAPPER_ALLOWANCE`
  (keeping `SHALLOW_WRAPPER_TOTAL_CAP = 50` and sorted allowance entries, without widening the detector rule).
- Full `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, and
  `npx --yes prettier@3.8.4 --check "**/*.md"` pass on Coherence `main` `12617509` with self-explaining code.

## Resolution

Delivered via [PR #144](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/144) and merged into `main`
(`94e7b768df9102893236d31330d252116ab70497`):

- **Merge Readiness & Main CI**:
  - `pr_readiness.py 144 --repo Holon-Agentic-Coder/holon-coherence --record`: `READY` on head
    `0c92f311fa291b729181d4bdbe8785edfdea6e51` (`consensus=ok` `APPROVED` on `75a88f05`, `calibration=ok`,
    `pipeline=ok`, 12/12 CI jobs `COMPLETED`/`SUCCESS`).
  - `main_ci_check.py --repo Holon-Agentic-Coder/holon-coherence --pr 144`:
    `MAIN GREEN: Holon-Agentic-Coder/holon-coherence 94e7b768`.
- **Key Architectural Deliverables**:
  - Updated the 4 moved `ci_timing_*` entries in `SHALLOW_WRAPPER_ALLOWANCE` in `tests/test_shallow_wrapper_ratchet.py`
    (keeping `SHALLOW_WRAPPER_TOTAL_CAP = 50`, `MAX_WRAPPER_LINES = 4`, and sorted allowance entries):
    - `scripts.ci_timing_record:TimingRecord.to_json`
    - `scripts.ci_timing_record:notice`
    - `scripts.ci_timing_verdict:count_new_tests`
    - `scripts.ci_timing_verdict:rolling_median`
- **Verification & Tests**:
  - `uv run pytest -vv tests/test_shallow_wrapper_ratchet.py`: 11 passed.
  - `uv run pytest`: 2516 passed, 4 skipped, 9 deselected.
  - `uv run ruff check .`, `uv run ruff format --check .` (589 files), `uv run mypy` (207 source files),
    `uv run python scripts/check_module_budgets.py`, and `npx --yes prettier@3.8.4 --check "**/*.md"` all passed.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed for intent
  `I-1796592515-coh-fix-ratchet-after-split` (`P-1796592542-ANA-G4N`, `E-1796592663-ANA-G4N`,
  `P-1796592542-ANA-G4N_calibration.md`, 0 added docstrings / 0 added non-`# why:` comments).
