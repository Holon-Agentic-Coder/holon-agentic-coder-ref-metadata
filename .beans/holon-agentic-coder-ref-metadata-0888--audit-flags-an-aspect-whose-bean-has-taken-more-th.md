---
# holon-agentic-coder-ref-metadata-0888
title: "Audit flags an improvement that has taken more than 2 attempts without large increments"
status: completed
type: task
priority: normal
created_at: 2026-12-10T00:29:52Z
updated_at: 2026-12-13T14:30:24Z
---

## Notes

Maintainer rule 2026-12-10: a specific improvement (e.g. the shallow-wrapper count) is completed in at most 2 turns
using large increments (e.g. 256 -> under 100, then -> 0); smaller turns only if large increments prove too hard. The
wording is checked by tests/test_self_improvement_sizing.py; the audit flag below is the missing automatic check.

- 2026-12-10T04:12:25Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): live example:
  bean 0409 is on its third cut. v1 halted twice in Stage 3 (CF-0184); v2 halted twice in Stage 4 (CF-0192, draft #747
  closed); v3 launched at 03:59Z. That is about 3 h of slot time with no merged increment, and the check should flag it.

## Acceptance

- [x] The self-improvement audit flags any improvement (a tracked metric or bean) that has taken more than 2 attempts
      without large increments, and a test covers it.
- [x] The invariants entry self-improvement-is-ambitious becomes enforced.

## Resolution

- Added `.agents/skills/ecosystem_audit/scripts/slow_improvements.py` and wired it into `measure_agent_loop.py`,
  `ecosystem_audit.py`, `ecosystem_audit_aspects.py`, and `ecosystem_audit_report.py`.
- Flags any active bean with `> 2` flow attempts and no large merged increment, and any tracked metric with `> 2`
  improvement attempts across audit snapshots without large (`>= 50%` gap reduction) increments, in JSON
  (`agent_loop.slow_improvement_flags`), Aspect 11 signals, Snapshot Metrics, and `## Slow Improvement Flags`.
- Updated `.agents/invariants.yml` (`self-improvement-is-ambitious` -> `enforced`) with unit test coverage in
  `tests/test_ecosystem_audit_slow_improvements.py`.
