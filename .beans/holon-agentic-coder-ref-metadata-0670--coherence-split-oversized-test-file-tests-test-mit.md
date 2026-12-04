---
# holon-agentic-coder-ref-metadata-0670
title: "Coherence: split oversized test file tests/test_mitm_addon_sse.py above 1000 lines"
status: completed
type: task
priority: normal
created_at: 2026-12-03T01:12:16Z
updated_at: 2026-12-04T03:16:22Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit)

- `ecosystem_audit.py` on `holon-coherence@3a23cfade` reports **`tests/test_mitm_addon_sse.py` at `1,316` LOC**
  (`files_over_900 = 3`, with `tests/test_mitm_addon.py` at `999` LOC and `tests/commands/test_start.py` at `974` LOC).
- Mirrors HAC Bean `0663` (where `PR #477` just split `test_local_llm.py` `1,289L` into `<700L` modules).

### Proposed Change

1. Split `tests/test_mitm_addon_sse.py` (`1,316` LOC) into focused test modules under `tests/proxy/` or `tests/` each
   strictly below `900` lines (ideally `<700L`), preserving exact test collection counts and `pytest`-only style.
2. Optionally trim or split `tests/test_mitm_addon.py` (`999L`) / `tests/commands/test_start.py` (`974L`) if near the
   `1,000L` boundary, or leave for a follow-up if out of slice scope.

### Expected Gain & Cost

- Eliminates the last `> 1,000L` test module in `holon-coherence` (Aspect 7 modularity bar).
- Cost: small mechanical test refactor, delivered via Holon flow.

## Acceptance Criteria

- [x] `tests/test_mitm_addon_sse.py` is split so zero test files in `holon-coherence/tests/` exceed `1,000` lines, with
      `pytest --collect-only` test count unchanged or higher.
- [x] `uv run pytest` and `uv run task lint` pass cleanly with self-explaining code.

## Resolution

- **Slot 1 backfill (`coh-split-test-mitm-addon-sse`):** Queuing `holon flow` on `holon-coherence` with
  `todo/intent-0670-coh-split-test-mitm-addon-sse.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0670.json`) splitting `tests/test_mitm_addon_sse.py` (`1,316L -> <= 650L`) across
  `tests/test_mitm_addon_lifecycle.py` (`<= 550L`) and `tests/test_mitm_addon_wire_and_edge.py` (`<= 350L`).

Delivered via [PR #107](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/107) and merged into `main`
(`74d5864`):

- **Key Deliverables**: `tests/test_mitm_addon_sse.py` cut to `519L`, with tests moved to
  `tests/test_mitm_addon_lifecycle.py` (`528L`) and `tests/test_mitm_addon_wire_and_edge.py` (`309L`); no test file in
  `holon-coherence/tests/` now exceeds `1,000L` (largest: `tests/test_mitm_addon.py` `999L`, left for follow-up).
- **Verification & Tests**: `pr_readiness.py --record`: head `3d95f7f7`, review `APPROVED` on `abafd590`, gates
  consensus/calibration/pipeline ok; all 10 CI jobs (unit, integration, make on ubuntu+macos, hygiene, docker-build,
  ledger-invariants, commit-trailers, no-harness-references) `SUCCESS`.
- **Holon Flow Traversal**: all 5 stages completed (Stage 5 calibrate=success,
  `plans/I-1796345627-coh-split-test-mitm-addon-sse/P-1796345649-ANA-G4N_calibration.md`).
- **Post-merge**: `holon-coherence/main` fast-forwarded, image rebuilt and CLI reinstalled; flow worktree, `flow-*` and
  `I-1796345627-coh-split-test-mitm-addon-sse/` branches deleted locally and on origin.
