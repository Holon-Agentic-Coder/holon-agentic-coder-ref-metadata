---
# holon-agentic-coder-ref-metadata-0731
title: "check_main_worktrees.py misses measurement in a main worktree (ignored .venv/caches changes)"
status: todo
type: bug
priority: normal
created_at: 2026-12-05T10:27:56Z
updated_at: 2026-12-05T10:27:56Z
---

## Notes

CF-0120: the bean 0711 driver ran `uv run mypy` and `uv run pytest --collect-only` in `apps/holon-coherence/main` before
launch, installing packages into its `.venv`. `.agents/scripts/check_main_worktrees.py` only reads
`git status --porcelain` (branch, tracked changes, untracked files), and `.venv/`, `.mypy_cache/`, `.pytest_cache/` and
`__pycache__/` are git-ignored, so it passed. The check cannot see measurement or builds in a main worktree.

## Acceptance

- `check_main_worktrees.py` fails when a main worktree's ignored tool state changes: for example it records a baseline
  (`.venv` presence and newest mtime under `.venv/lib/*/site-packages`, `.mypy_cache`, `.pytest_cache`) and reports any
  creation or change since the last baseline, or it flags any `.venv` in a main worktree at all.
- The fast-forward in post-pr-merge does not trip it (the baseline is refreshed only by the check itself).
- Tests in `tests/` cover a clean worktree, a new `.venv` and a changed site-packages; `uv run pytest` green.

## Resolution
