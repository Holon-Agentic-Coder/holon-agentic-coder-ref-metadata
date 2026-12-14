---
# holon-agentic-coder-ref-metadata-0955
title: "Deterministic 0-LLM ecosystem audit report generation and threshold-based bean filing"
status: completed
type: task
priority: normal
tags:
  - harness
  - self-improvement
  - audit
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:54:38Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed two self-improvement audit
subagents consumed `695.8k` uncached input + `22.12M` cache reads + `101.0k` output across `105` turns even though
`.agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` already computes the 12-aspect metrics deterministically in
Python.

HAC home: `apps/sandbox-executor/src/sandbox_executor/audit/`.

## Acceptance

- [x] `.agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` (with a dedicated report/bean renderer module) renders
      the complete UTC-timestamped `docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` including deltas against the
      previous report, updates `.beans/self-improvement-audits.md` via `stamp.py audit-entry`, and passes
      `check_audit_log.py` with zero LLM calls.
- [x] Threshold-triggered findings (modules `>350L`, stale `module_budgets.json` overrides, `flake_rate` spikes,
      `NOT_MEASURED` verification metrics, elevated `idle_slot_h`) are deterministically deduplicated against open
      `.beans/` titles/tags and filed via `new_bean.py` when genuinely new.
- [x] Optional LLM synthesis runs only when explicitly requested for open-ended architectural review, not on every
      routine session-start / fifth-merge audit.
- [x] Unit tests under `uv run pytest` cover deterministic report rendering, previous-audit delta computation, and
      duplicate-safe bean filing.
- [x] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Implemented 0-LLM deterministic audit rendering and threshold-triggered bean deduplication/filing in
`.agents/skills/ecosystem_audit/scripts/ecosystem_audit_render.py` (`299L`) and
`.agents/skills/ecosystem_audit/scripts/ecosystem_audit_thresholds.py` (`226L`), with unit tests in
`tests/test_ecosystem_audit_render.py`. Supports `--snapshot`, `--write-report`, `--update-audit-log` (via
`stamp.py audit-entry`), `--file-beans` (via `new_bean.py`), and `--dry-run`.
