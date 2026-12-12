---
# holon-agentic-coder-ref-metadata-0699
title: "HAC: target sync of the plan branch makes Stage 3 discard adopted partial execution work"
status: completed
type: task
priority: normal
created_at: 2026-12-04T03:13:48Z
updated_at: 2026-12-04T05:21:41Z
---

## Notes

## Resolution

Delivered via [PR #576](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/576) and merged into `main`
(`6e62edc5e`):

- **Key Deliverables**: Stage 3 resume treats clean `sync: merge target origin/main` merges as engine-owned
  (`entrypoint/partial_resume.py`, `flow/target_sync_merge.py`), so an adopted partial execution branch survives clean
  target syncs; tests in `tests/test_resume_sync_merge.py`.
- **Verification**: `pr_readiness.py 576 --record`: READY: PR #576 (Holon-Agentic-Coder/holon-agentic-coder) — head
  `861ae3d5` (gates: consensus=ok, calibration=ok, pipeline=ok)
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.

## Problem

On a Stage 3 resume, the flow-start/stage-start target sync merges origin/main into the plan branch (commit subject
`sync: merge target origin/main at <sha>`, `SYNC_MERGE_PREFIX` in `flow/target_sync_merge.py`). The host then "adopts"
the unrecorded or partial execution branch, but inside the container `entrypoint/partial_resume.py:plan_lineage_refusal`
rejects it with "not a descendant of the plan tip, and the plan branch changed more than its ledgers since <fork>":
`_engine_owned_since` only accepts ledger-only commits and `execute: refresh plan ` merges (`REFRESH_MERGE_PREFIX`), not
target-sync merges. Every completed or partial execution is thrown away whenever main moved between runs.

## Evidence

- Flow `hac-local-prettier-binary` (2026-12-04): the killed run's E-1796345570-ANA-G4N (4 step commits, agent outcome
  success) was "adopted" at 03:04:59Z, then the container restarted from plan tip 0889be9e (a sync merge); the neon
  rerun redid Steps 1-3 before hitting quota, and the next dispatch again restarted from b87aa1a8 (another sync merge).
  Log: `todo/flow-hac-local-prettier-binary.log`.

## Proposed Change

Treat `SYNC_MERGE_PREFIX` merges whose merge-tree equals the commit tree (clean target syncs) as engine-owned in
`_engine_owned_since`, and merge the target into the adopted partial branch instead of discarding it.

## Acceptance Criteria

- [ ] A partial execution branch forked before a clean target-sync merge on the plan branch is resumed, not discarded.
- [ ] Hermetic tests cover sync-merge and refresh-merge lineages; `uv run pytest` and `uv run task lint` pass.
