---
# holon-agentic-coder-ref-metadata-0733
title:
  "holon flow hangs forever when a role container finishes but Docker removal stalls (container Dead, docker run --rm
  never returns)"
status: todo
type: bug
priority: high
created_at: 2026-12-05T11:02:05Z
updated_at: 2026-12-05T11:02:17Z
---

## Notes

Seen 2026-12-05T11:02:17Z on flow hac-resolver-out-of-set-widen: the Stage 3 executor container finished at 10:50:28Z
(exit 0, State.OOMKilled true, Status "removing", Dead) and `docker run --rm` never returned, so `holon flow` sat silent
for 10+ minutes after "execute: ok" and never pushed the execution branch. `docker rm -f` answered "removal ... already
in progress". At the same time every holon container on the host was Dead (reviewers-skip-ci-wait planner,
touchset-prose-bullets, main-red-batch-fix review-loop, heldout-open-defects, resolver-flaky-rerun,
supersede-pr-admission executors), so the daemon itself was failing; the engine has no watchdog for a container that has
exited but whose client does not return.

## Acceptance

- The engine detects a role container that has exited (or is Dead/removing) while its `docker run` client is still
  waiting, stops waiting within a bounded time, reads the result it left, and continues or fails the stage with a
  resumable checkpoint naming the Docker state.
- A test simulates a client that never returns after the container exits and asserts the bounded wait.
