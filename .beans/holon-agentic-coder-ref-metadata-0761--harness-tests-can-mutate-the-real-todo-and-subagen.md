---
# holon-agentic-coder-ref-metadata-0761
title: "Harness tests can mutate the real todo/ and .subagent/ (post_merge_prune default root)"
status: completed
type: bug
priority: high
tags:
  - harness
created_at: 2026-12-05T12:50:56Z
updated_at: 2026-12-05T12:56:32Z
---

## Notes

During bean 0756 work, running `tests/test_post_merge_prune.py` without `--harness-root` made the new todo/ sweep in
`post_merge_prune.py` run against the real harness and delete
`todo/flow-flow-references-github-issues.log.attempt{1,2,3}` (bean 0216 still in progress). Tests must never be able to
mutate the real workspace.

## Acceptance

- [x] Root `tests/conftest.py` autouse guard sets `HOLON_HARNESS_TEST_MODE` and fails any test that unlinks, moves,
      creates or writes under the real harness `todo/` or `.subagent/`.
- [x] `post_merge_prune.py` and `clean_workspace.py` refuse the real harness root (and backup dir) while
      `HOLON_HARNESS_TEST_MODE` is set, including when run as a subprocess.
- [x] Tests prove the guard trips; full `uv run pytest` suite green.
- [x] Recoverability of the three deleted attempt logs checked and reported; CF ledger row appended.

## Resolution

Added `.agents/scripts/harness_root_guard.py` (`HOLON_HARNESS_TEST_MODE`, real-workspace predicate).
`post_merge_prune.py` exits 2 when `--harness-root` or `--backup-dir` names the real workspace under test mode;
`clean_workspace.py` refuses a real-harness working directory. Root `tests/conftest.py` autouse fixture
(`tests/workspace_guard.py`) sets the env var (inherited by subprocesses) and wraps
unlink/remove/rmdir/mkdir/rename/replace/rmtree/move/open-for-write, raising and failing the test on any path under the
real `todo/` or `.subagent/`. `tests/test_workspace_guard.py` proves each path trips; invariant
`tests-never-mutate-real-workspace`; CF ledger row appended. The three deleted attempt logs are not recoverable: `todo/`
is untracked, the flow worktree no longer exists and no copy exists on disk.
