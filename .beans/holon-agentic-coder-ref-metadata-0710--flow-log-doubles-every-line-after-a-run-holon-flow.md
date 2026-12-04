---
# holon-agentic-coder-ref-metadata-0710
title: "Flow log doubles every line after a run_holon_flow.py resume"
status: todo
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-04T05:24:33Z
---

## Notes

Seen 2026-12-04T05:24:59Z in the fifth-merge audit: after `run_holon_flow.py` logs
`===== RESUME run_holon_flow.py pid=...` into `todo/flow-<slug>.log`, every later line is written twice with the same
timestamp (e.g. `todo/flow-hac-ci-gate-core-workflows.log` lines 757-758 `Starting review iteration 2/25`; same in
`flow-hac-bookkeeping-missing-run.log` after 04:47:31Z, `flow-hac-typecheck-ci-job.log` after 04:26:52Z and
`flow-hac-batch-stage4-pushes.log` after its relaunch). Fresh launches (`flow-hac-drop-last-unittest.log`) are not
doubled. Likely the wrapper tees to the log file while the driver also appends the wrapper's stdout to the same file.
Doubled lines inflate logs (~2x) and double-count any step the audit times from the log.

## Acceptance

- A resumed flow writes each line to `todo/flow-<slug>.log` exactly once, whether the driver redirects stdout or not.
- A pytest covers launch and resume writing to the same log path.

## Resolution
