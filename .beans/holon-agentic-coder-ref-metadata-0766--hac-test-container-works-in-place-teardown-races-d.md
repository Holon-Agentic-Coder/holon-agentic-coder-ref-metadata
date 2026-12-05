---
# holon-agentic-coder-ref-metadata-0766
title: "HAC test_container_works_in_place teardown races Docker Desktop bind-mount release on macOS"
status: completed
type: bug
priority: normal
tags:
  - holon-agentic-coder
  - flaky
  - docker
created_at: 2026-12-05T13:24:28Z
updated_at: 2026-12-05T14:48:58Z
---

## Notes

Seen 2026-12-05 during the HAC batch readiness check (see bean 0765). On macOS Docker Desktop,
`apps/sandbox-executor/tests/test_review_workspace_integration.py::test_container_works_in_place_and_its_edits_survive_a_crash`
passes every assertion but errors in its `with tempfile.TemporaryDirectory(...)` cleanup:
`PermissionError: [Errno 13] Permission denied: '.../holon-it-worktree-*/repo/.git/worktrees'` (also `hooks`, `modules`,
then `[Errno 1] Operation not permitted`). 4/4 local runs on a detached worktree at `d2c8d6a5` failed this way; it
passed in an earlier combined check on the same SHA, so it is timing-dependent. Repro: after the container returns,
`shutil.rmtree` of the root fails at once and succeeds after a 1 s sleep. The `:ro` overlays from
`sandbox_worktree_mounts` (`.git/hooks`, `.git/modules`, `.git/worktrees`, `.git/shallow`, `.git/refs/replace`, ...) are
released by Docker Desktop's file sharing a moment after `docker run --rm` exits. Each failed run also leaks a
`$TMPDIR/holon-it-worktree-*` directory. Linux CI is unaffected.

- 2026-12-05T13:44:43Z: launch: holon flow hac-it-worktree-teardown-retry (claude-agent/opus); scope
  apps/sandbox-executor/tests/test_review_workspace_integration.py only
- 2026-12-05T13:45:00Z: intent-check proposed companions agent_runner.py and git_flow.py (imported by the test) not
  added: teardown-only test fix, no production change
- 2026-12-05T14:12:49Z: flow complete: PR #607 (holon-agentic-coder) review approved 3/3 in iteration 1 (0
  critical/important/nit), Stage 5 calibrated (EV pred 29.48, actual 35.86), all CI green, MERGEABLE/CLEAN; diff touches
  only the test file plus flow artifacts; host check 10/10 macOS runs passed on the PR head with no new
  holon-it-worktree-* dirs (7 older leaks remain in TMPDIR); awaiting maintainer merge

## Acceptance

- The test (or a shared fixture) removes its temp root with a bounded retry on PermissionError (for example up to 5 s)
  instead of a bare `TemporaryDirectory` exit, so the teardown race cannot fail a passing test or leak the directory.
- Ten local macOS runs in a row pass; Linux CI stays green.
- The intent states the self-explaining-code invariant (no docstrings or comments except `# why:`).

## Resolution

## Resolution (merged)

Delivered via [PR #607](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/607), merged into `main`
(`a1223b3`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Test teardown removes its temp root with a bounded retry on PermissionError, so the Docker Desktop
  bind-mount release race no longer fails a passing test or leaks the directory; 10/10 macOS runs passed on the PR head;
  Linux CI green. Acceptance met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
