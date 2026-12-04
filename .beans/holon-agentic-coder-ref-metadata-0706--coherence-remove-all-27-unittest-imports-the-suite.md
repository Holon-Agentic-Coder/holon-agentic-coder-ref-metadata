---
# holon-agentic-coder-ref-metadata-0706
title: "Coherence: remove all 27 unittest imports; the suite is pytest only"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:17:02Z
updated_at: 2026-12-04T05:17:02Z
---

## Notes

The 2026-12-04T02:53:39Z ecosystem audit counts 27 `unittest` imports in holon-coherence (HAC is at 0 after bean 0176),
holding coherence Verification at 8.6.

## Acceptance

- No `unittest` import or `unittest.TestCase` subclass remains in holon-coherence; tests use plain pytest functions,
  fixtures and `monkeypatch`/`pytest-mock`.
- A hygiene test fails on any `unittest` reference in tracked files (ledgers, `plans/`, `executions/` excluded).
- Test count does not drop; `uv run pytest` is green.

## Resolution
