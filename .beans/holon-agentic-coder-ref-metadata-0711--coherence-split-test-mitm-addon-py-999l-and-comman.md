---
# holon-agentic-coder-ref-metadata-0711
title: "Coherence: split test_mitm_addon.py (999L) and commands/test_start.py (974L) below 900 lines"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-05T10:10:36Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`, `holon-coherence@74d5864`):
`tests.files_over_900` is 2 after `#107` split `test_mitm_addon_sse.py`: `tests/test_mitm_addon.py` 999L and
`tests/commands/test_start.py` 974L. HAC is at 0 (largest 899L). Gap to 9.5 on coherence Aspect 7 (Verification, 8.8).

## Acceptance

- Both files are split into focused pure-pytest modules, each below 650 lines, with no test lost (collected count equal
  before and after).
- `uv run pytest` green.

## Resolution
