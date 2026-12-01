---
# holon-agentic-coder-ref-metadata-0651
title: "Killed flow wrapper takes holon flow down on a closed pipe and orphans its container"
status: todo
type: bug
priority: high
tags:
  - holon-agentic-coder
  - flow
created_at: 2026-12-01T03:45:52Z
updated_at: 2026-12-01T03:45:52Z
---

## Problem

When the `run_holon_flow.py` wrapper is killed, its `holon flow` child writes to the wrapper's stdout pipe, dies on the
closed pipe without writing a checkpoint, and leaves its stage container running with no parent. Nothing reaps the
container or resumes the flow, so the slot idles until an operator notices.

## Evidence

- 2026-12-01T03:45:52Z (recorded): bean `0619` re-cut run (PR #462), 2026-12-01. The wrapper received `SIGTERM` about 14
  minutes into the run; the cause of the `SIGTERM` is unconfirmed. The `holon flow` child then died on the closed stdout
  pipe and an orphaned planner container was left running. No automatic resume followed.

## Proposed Change

- `holon flow` writes its output to its own log file instead of depending on the wrapper's pipe, so it survives the
  wrapper's death or shuts down cleanly (handles `SIGTERM`/`SIGPIPE`, stops its container, writes a checkpoint).
- Stage containers carry a flow label; on start and on resume the engine reaps orphaned containers of a dead run or
  re-attaches and resumes from the checkpoint.
- Find and record what sent the `SIGTERM` to the wrapper.

## Acceptance Criteria

- Killing the wrapper with `SIGTERM` mid-stage does not end `holon flow` on a closed pipe: the flow either keeps running
  with its output in its own log file, or exits cleanly after writing a resumable checkpoint.
- After a wrapper or flow death no stage container of that run is left running: it is stopped on shutdown or reaped by
  the next launch or resume for the same flow.
- A relaunch after the kill resumes from the checkpointed stage rather than starting from Stage 1.
- Hermetic tests under `uv run pytest` cover closed-pipe output, signal-driven clean shutdown with checkpoint, and
  orphaned-container reaping.

## Notes

- Related: Beans `0630` (self-recovery umbrella), `0480` (wrapper ends on a pre-flight outage), `0424`.

## Resolution
