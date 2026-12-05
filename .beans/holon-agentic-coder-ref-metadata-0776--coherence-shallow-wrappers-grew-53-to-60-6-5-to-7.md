---
# holon-agentic-coder-ref-metadata-0776
title: "Coherence: shallow wrappers grew 53 to 60 (6.5 to 7.0 percent); ratchet them and make the audit name each one"
status: todo
type: task
priority: normal
tags:
  - holon-coherence
  - audit
created_at: 2026-12-05T14:58:19Z
updated_at: 2026-12-05T14:58:19Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (report
`docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md`). `ecosystem_audit.py` counts shallow wrapper functions in
holon-coherence: 53 (6.5%) at `5b3e6ef`, 60 (7.0%) at `50f52d0` after #130-#134 and #136 (113 src files, 863 functions).
HAC has bean 0713 for its own 252; coherence has none, and the audit JSON gives only the count, so the 7 new wrappers
cannot be attributed to a PR without re-running the AST pass by hand. Modularity (aspect 2) is at 9.0 against 9.5.

## Acceptance

- `ecosystem_audit.py` JSON lists each shallow wrapper (path, name, line) so growth can be attributed per PR.
- holon-coherence: wrappers inlined or justified to at most 50 (about 6%), with a shrink-only ratchet test keyed by
  symbol, the same shape as the broad-except ratchet from #129.

## Resolution
