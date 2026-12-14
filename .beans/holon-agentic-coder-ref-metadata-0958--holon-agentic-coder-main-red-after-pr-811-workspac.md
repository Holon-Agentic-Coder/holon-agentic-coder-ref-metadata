---
# holon-agentic-coder-ref-metadata-0958
title: "holon-agentic-coder main red after PR #811: Workspace survival (ubuntu-latest)"
status: todo
type: bug
priority: medium
tags:
  - flake
  - post-merge
  - holon-agentic-coder
created_at: 2026-12-13T23:19:48Z
updated_at: 2026-12-13T23:25:12Z
---

## Notes

Found by the post-pr-merge main CI check on `Holon-Agentic-Coder/holon-agentic-coder`.

- Merged head: `788483c0636f6462069ca9cab0d180152df59e04`
- Failing jobs: Workspace survival (ubuntu-latest)
- First red: PR #811 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/811)
- Sweep: #811
- Breaking commit: 788483c0636f6462069ca9cab0d180152df59e04

Hold new flow launches on `Holon-Agentic-Coder/holon-agentic-coder` until this is fixed; fix it with a flow off current
`origin/main`.

- 2026-12-13T23:25:12Z: Confirmed one-off stress-load flake on 788483c0; main recovered to MAIN GREEN on #812 (9c9ff985,
  Test - Stress run 49177729137 green). Lowered to medium flake tracking bean.

## Acceptance

- [ ] `test_a_halted_run_leaves_no_child_and_stops_its_container[sigterm]` passes reliably under
      `Workspace survival (ubuntu-latest)` CPU load without hitting the 60s subprocess timeout, and `main` CI is green.
- [ ] HAC home: `apps/sandbox-executor/tests/flow/test_process_reaper.py`

## Resolution
