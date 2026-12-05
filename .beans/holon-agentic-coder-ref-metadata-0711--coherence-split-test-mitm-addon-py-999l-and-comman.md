---
# holon-agentic-coder-ref-metadata-0711
title: "Coherence: split test_mitm_addon.py (999L) and commands/test_start.py (974L) below 900 lines"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-05T10:22:08Z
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

Flow `coh-split-mitm-start-tests` (claude-agent/opus) finished all 5 stages at 2026-12-05T10:22:08Z: holon-coherence PR
#118, 3/3 APPROVED at review iteration 1 (0/0/0), calibrated (EV predicted -0.93, actual -0.79), CI green,
MERGEABLE/CLEAN; awaiting maintainer merge. Split into 7 test modules plus `tests/mitm_addon_doubles.py` (largest 405L),
114 tests collected before and after; both originals left the mypy ignore_errors list; the three new start modules
inherit `tests/commands/test_start.py`'s unittest-allowlist entry (CF-0118).
