---
# holon-agentic-coder-ref-metadata-0955
title: "Deterministic 0-LLM ecosystem audit report generation and threshold-based bean filing"
status: todo
type: task
priority: normal
tags:
  - harness
  - self-improvement
  - audit
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:35:36Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed two self-improvement audit
subagents consumed `695.8k` uncached input + `22.12M` cache reads + `101.0k` output across `105` turns even though
`.agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` already computes the 12-aspect metrics deterministically in
Python.

HAC home: `apps/sandbox-executor/src/sandbox_executor/audit/`.

## Acceptance

- [ ] `.agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` (with a dedicated report/bean renderer module) renders
      the complete UTC-timestamped `docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` including deltas against the
      previous report, updates `.beans/self-improvement-audits.md` via `stamp.py audit-entry`, and passes
      `check_audit_log.py` with zero LLM calls.
- [ ] Threshold-triggered findings (modules `>350L`, stale `module_budgets.json` overrides, `flake_rate` spikes,
      `NOT_MEASURED` verification metrics, elevated `idle_slot_h`) are deterministically deduplicated against open
      `.beans/` titles/tags and filed via `new_bean.py` when genuinely new.
- [ ] Optional LLM synthesis runs only when explicitly requested for open-ended architectural review, not on every
      routine session-start / fifth-merge audit.
- [ ] Unit tests under `uv run pytest` cover deterministic report rendering, previous-audit delta computation, and
      duplicate-safe bean filing.
- [ ] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution
