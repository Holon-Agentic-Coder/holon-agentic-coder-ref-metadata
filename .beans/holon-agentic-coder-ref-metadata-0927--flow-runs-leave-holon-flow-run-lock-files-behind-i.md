---
# holon-agentic-coder-ref-metadata-0927
title: "Flow runs leave holon-flow-run-*.lock files behind in the target git dirs"
status: completed
type: task
priority: normal
created_at: 2026-12-10T14:32:47Z
updated_at: 2026-12-13T23:24:50Z
---

## Notes

Flow runs leave a `holon-flow-run-*.lock` file in the target repository's git directory after they end: 445 in
holon-agentic-coder and 121 in holon-coherence on 2026-12-10 (found by the branch cleanup). They do not block anything,
but they pile up and make stale-lock diagnosis harder.

HAC home: the engine's flow run lock (release removes the file; a stale-lock sweep removes files whose holder is dead).

- 2026-12-13T20:12:36Z: Launched hac-flow-run-lock-cleanup on pi-agent / Qwen4-35B-A3B-oQ4e-mtp (5 files, 0 overlap).
- 2026-12-13T21:19:47Z: Draft PR #809 halted in Stage 4 (CF-0223: R1-F2/R2-F2 requested consolidating _dead_pid into
  tests/flow/helpers.py outside scope); on-hold comment posted and re-cut v2 being drafted.
- 2026-12-13T22:02:02Z: Launched v2 re-cut hac-flow-run-lock-cleanup-v2 (--supersedes 809, 6 files including
  tests/flow/helpers.py and _same_file sweep guard) on pi-agent / Qwen4-35B-A3B-oQ4e-mtp; currently in Stage 3.
- 2026-12-13T22:59:11Z: Flow hac-flow-run-lock-cleanup halted (PR #809 on hold): diagnose the flow failure and resume
  from the checkpoint
- 2026-12-13T23:13:36Z: Flow hac-flow-run-lock-cleanup-v2 completed (PR #812, not-ready).

## Acceptance

- A finished, halted or killed flow run leaves no `holon-flow-run-*.lock` file behind once its holder process is gone.
- A one-off sweep (or the clean_branches skill) removes existing lock files whose holder is dead, never one held by a
  live process.
- A test covers release on success, on halt and on a dead holder.

## Resolution

- Delivered via PR #812 (`9c9ff98`,
  `I-1797197820-hac-flow-run-lock-cleanup-v2/P-1797197856-PIA-Q3AOM/E-1797198315-PIA-Q3AOM/_`); coverage ledger
  verified.
