---
# holon-agentic-coder-ref-metadata-0670
title: "Coherence: split oversized test file tests/test_mitm_addon_sse.py above 1000 lines"
status: in-progress
type: task
priority: normal
created_at: 2026-12-03T01:12:16Z
updated_at: 2026-12-04T00:52:24Z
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

- [ ] `tests/test_mitm_addon_sse.py` is split so zero test files in `holon-coherence/tests/` exceed `1,000` lines, with
      `pytest --collect-only` test count unchanged or higher.
- [ ] `uv run pytest` and `uv run task lint` pass cleanly with self-explaining code.

## Resolution

- **Slot 1 backfill (`coh-split-test-mitm-addon-sse`):** Queuing `holon flow` on `holon-coherence` with
  `todo/intent-0670-coh-split-test-mitm-addon-sse.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0670.json`) splitting `tests/test_mitm_addon_sse.py` (`1,316L -> <= 650L`) across
  `tests/test_mitm_addon_lifecycle.py` (`<= 550L`) and `tests/test_mitm_addon_wire_and_edge.py` (`<= 350L`).
