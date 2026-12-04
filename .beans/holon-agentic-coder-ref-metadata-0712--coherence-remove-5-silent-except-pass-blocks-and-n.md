---
# holon-agentic-coder-ref-metadata-0712
title: "Coherence: remove 5 silent except-pass blocks and narrow 26 broad excepts"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-04T05:24:33Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`, `holon-coherence@74d5864`):
`silent_except_pass=5`, `broad_except=26`, `bare_except=0`. HAC is at 0 silent passes. Holds coherence Aspect 8
(Resilience) at 8.4.

## Acceptance

- Zero `except ...: pass` blocks in `src/` and `scripts/`; each former site logs, re-raises or handles a named exception
  type.
- Broad `except Exception` sites are narrowed to the exceptions actually raised, or carry a `# why:` reason at a true
  boundary; a ratchet test pins the remaining count.
- `uv run pytest` green.

## Resolution
