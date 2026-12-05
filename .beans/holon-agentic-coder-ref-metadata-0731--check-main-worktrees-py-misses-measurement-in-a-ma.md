---
# holon-agentic-coder-ref-metadata-0731
title: "check_main_worktrees.py misses measurement in a main worktree (ignored .venv/caches changes)"
status: completed
type: bug
priority: normal
created_at: 2026-12-05T10:27:56Z
updated_at: 2026-12-05T10:33:36Z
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

`check_main_worktrees.py` now fingerprints every git-ignored tool-state entry in each main worktree (`.venv`, `venv`,
`.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `.hypothesis`, `.tox`, `.nox`, `.coverage`, `htmlcov`, `node_modules`,
`build`, `dist`, `*.egg-info`, found anywhere via `git status --porcelain --ignored`) as entry count, newest lstat mtime
and total size over a full walk. The baseline lives in each worktree's own git dir (`holon-main-tool-state.json`), so
clean-workspace never prunes it. A created or changed entry is reported and fails the check; the baseline is refreshed
only by a passing run, so a reported change keeps failing until the coordinator runs `--accept-tool-state` after
recording it. A corrupt baseline fails closed. `__pycache__` is not tool state: the editable `holon`/`holon-coherence`
CLIs write it into main's sources on every run. The install skills use `uv tool install --editable` (hatchling, tool
venv outside the worktree) and build in detached `build-images-<sha>` worktrees, and `pull --ff-only` touches no ignored
tool dirs, so post-pr-merge does not trip it. Nine tests added in `tests/test_check_main_worktrees.py`;
`.agents/invariants.yml`, `worktrees-and-git.md` and the post-pr-merge skill updated. The first real run baselined the
existing `.venv`/`.mypy_cache`/`.pytest_cache`/`.ruff_cache` in `apps/holon-coherence/main` (CF-0120 residue) and the
two `.venv`s in `apps/holon-agentic-coder/main`.
