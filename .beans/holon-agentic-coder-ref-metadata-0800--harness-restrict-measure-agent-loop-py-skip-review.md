---
# holon-agentic-coder-ref-metadata-0800
title: "Harness: restrict measure_agent_loop.py skip_review_commit_mentions scan to last window commits"
status: completed
type: bug
priority: normal
tags:
  - harness
  - ecosystem-audit
created_at: 2026-12-07T07:27:50Z
updated_at: 2026-12-07T16:25:39Z
---

## Notes

Found by the 2026-12-07T07:21:49Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md`).

### Evidence

- `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py:269` runs
  `_git_log(git_dir, ["-n", str(window), "--grep=--skip-review", "--format=%h", commit_sha])`.
- In `git log`, `-n 50` limits the _returned matches_ rather than the _scanned commits_, so `--grep=--skip-review` walks
  the entire repository history.
- As a result, `ecosystem_audit.py` reports `skip_review_commit_mentions=7` for `holon-agentic-coder@7984828a` (matching
  historical commits `#582`, `#269`, `#260`, `#238`, `#158`, `#95`, `#74`) even though `0/50` commits inside `window=50`
  mention `--skip-review`.

### Proposed Change

1. In `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` (`inspect_git_history`), check `--skip-review`
   strictly within the last `window` commits (e.g., include `%B` in the single `-n {window}` `git log` pass or restrict
   revision range to the windowed commits).
2. Add a hermetic unit test in `tests/test_ecosystem_audit.py` verifying that a `--skip-review` commit older than
   `window` is excluded while one inside `window` is counted.

### Expected Gain & Cost

- Eliminates stale false-positive `skip_review_mentions` noise in `Aspect 9` (`Security & Guardrails`).
- Cost: ~5 lines in `measure_agent_loop.py` plus one unit test in `tests/test_ecosystem_audit.py`.

## Acceptance

- `inspect_git_history(..., window=N)` in `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` counts
  `skip_review_commit_mentions` strictly over the most recent `N` commits reachable from `commit_sha`.
- Unit test in `tests/test_ecosystem_audit.py` verifies commits older than `window` are ignored; `uv run pytest` and
  `uvx ruff check` pass.

## Resolution

- Updated
  [.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py](.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py)
  (`inspect_git_history`) to inspect only the most recent `window` commits via `-n {window} --format=%h%x1f%B%x1e`
  instead of unbounded `git log --grep=--skip-review`.
- Added `test_skip_review_commit_mentions_respects_window` in
  [tests/test_ecosystem_audit.py](tests/test_ecosystem_audit.py) verifying commits outside `window` are ignored while
  commits inside `window` are counted (`109 passed`, `uvx ruff check` clean).
