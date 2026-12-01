---
# holon-agentic-coder-ref-metadata-0648
title: "Pre-launch intent scope check: coordinator-drafted intents list every file a gate or reader change must touch"
status: todo
type: bug
priority: high
tags:
  - flow
  - harness
created_at: 2026-12-01T02:25:18Z
updated_at: 2026-12-01T02:25:18Z
---

## Notes

### Evidence

- CF-0089: bean 0530 (coherence-mypy-src-gate) assumed mypy flagged only 12 scratch errors inside scope; it also flagged
  mitm_addon.py, proxy/routing.py, proxy/steps/_compat.py and proxy/wire_log.py outside the touch set, so Stage 4 never
  reached consensus despite 3/3 approvals at iterations 4 and 5.
- PR #99 (bean 0634 slice): the `transactions.jsonl` readers were missing from the intent scope.
- Third repeat of the intent-scope category after 0610/0627; the drafting subagent infers scope from the bean text.

### Proposed Change

Before a coordinator-drafted intent is launched, a script derives the candidate touch set from the repository: run the
gate command (mypy, ruff, budget check) on the base and list the failing files, and grep the repository for readers and
writers of every named artifact. The intent is refused or auto-widened when the derived set is not a subset of the
declared scope. Each assumption in the intent carries the command that tests it, run before launch.

## Acceptance Criteria

- A test intent whose gate fails on a file outside scope is refused with the file list.
- A test intent naming a ledger file is refused unless every reader of it in the repository is in scope.
- Tests run under `uv run pytest`.

## Resolution
