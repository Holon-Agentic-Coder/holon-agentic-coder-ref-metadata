---
# holon-agentic-coder-ref-metadata-0753
title:
  "check_main_worktrees allows untracked todo/ in main worktrees; stray HAC main todo/ from retired ab_measure script"
status: completed
type: bug
priority: normal
tags:
  - harness
created_at: 2026-12-05T12:12:22Z
updated_at: 2026-12-05T12:15:18Z
---

## Notes

`apps/holon-agentic-coder/main` held an untracked `todo/` (dir born 2026-09-26 01:38 local, mtime 2026-11-15 18:11):
`todo/__pycache__/ab_measure_all_methods.cpython-314.pyc`, an empty `todo/cache/` and `todo/mitm_wire_logs/` (42
synthetic `turn_1_flow_*.json` files, "Test mitm flow" payloads, plus `transactions.jsonl`), all written 2026-09-26
19:01, 23:44 and 23:59 local.

- Writer: HAC's own tracked `todo/ab_measure_all_methods.py` (added by HAC PR #52, 2026-09-11; deleted by HAC PR #199,
  2026-11-15, the self-contained-repository hygiene change). Its defaults `--cache-dir todo/cache` and
  `todo/mitm_wire_logs` are cwd-relative, and it was run three times with cwd = the main worktree on 2026-09-26. When
  #199 was fast-forwarded into main on 2026-11-15 the tracked script went and its untracked outputs stayed. The writer
  no longer exists; no harness script or current HAC/coherence source writes a cwd-relative `todo/` (harness writers
  anchor on the harness root). Predates the coordinator failure ledger and no brief is on record, so no CF entry.
- `check_main_worktrees.py` passed because it whitelisted `?? todo/` (`ALLOWED_UNTRACKED`, since harness PR #63).

## Resolution

- No process held the directory (`lsof +D` empty). Backed up to the harness `todo/`: 42 turn files into
  `todo/mitm_wire_logs/`, the pyc into `todo/__pycache__/`, and the colliding (different-content) `transactions.jsonl`
  as `todo/mitm_wire_logs/transactions.hac-main-2026-09-26.jsonl`; every copy verified with `cmp`, then the stray
  `todo/` was removed. `check_main_worktrees.py` exits 0 on both main worktrees.
- `check_main_worktrees.py` no longer whitelists `todo/`: any untracked file git does not ignore fails the check.
  `test_untracked_todo_directory_is_reported` (failed before) and
  `test_untracked_but_ignored_files_are_not_reported_as_unclean` added; the first is registered under
  `main-worktrees-untouched` in `.agents/invariants.yml`; `.agents/worktrees-and-git.md` updated.
