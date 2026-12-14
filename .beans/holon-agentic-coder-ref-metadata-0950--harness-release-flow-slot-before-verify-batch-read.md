---
# holon-agentic-coder-ref-metadata-0950
title: "Harness: release flow slot before verify:batch-readiness in run_holon_flow.py"
status: completed
type: task
priority: high
tags:
  - harness
  - slots
  - readiness
created_at: 2026-12-13T21:44:29Z
updated_at: 2026-12-13T21:56:34Z
---

## Notes

Found by the `2026-12-13T21:41:32Z` fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-13T21-41-32Z.md`, window flow logs, `.agents/ledger/batch-readiness.jsonl`).

- **Evidence:** In `.agents/skills/holon_flow/scripts/run_holon_flow.py:1320`, `verify:batch-readiness` runs inside the
  live flow wrapper _after_ Stage 5 completes and `verify` confirms the PR is ready and calibrated (`1310-1317`), before
  releasing the flow's live slot claim. Across the 5 completed HAC flows that triggered it in the
  `13:37:52Z`–`21:41:32Z` window (`#803`, `#804`, `#806`, `#807`, `#808`), `verify:batch-readiness` held a live flow
  slot for **`484.5 s` median (`666.9 s` max)** (~40.5 slot-minutes total), and `#806`/`#807` started overlapping batch
  CI runs 37 s apart (`19:59:03Z` and `19:59:40Z`) while holding both local slots idle.
- **Proposed change:** Release the flow's live slot claim (or spawn batch readiness detached / out-of-band after
  releasing the claim and removing the flow from live-slot counting) before running `verify:batch-readiness`, since
  Stage 5 and PR verification are already complete ("Merges never hold slots" in `AGENTS.md`). Also deduplicate or
  coalesce concurrent batch-readiness checks when another ready PR just kicked off the same superseding batch.
- **Expected gain / cost:** Frees ~8–11 min of live flow slot time per ready PR in multi-PR batches (~25% of 2-slot
  capacity during the 16:27–21:07Z batch wave); small focused change in `run_holon_flow.py` / `flow_control.py` /
  `flow_batch_readiness.py` + tests.
- HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` (when wrapper/batch readiness is ported under
  bean `0887`).

## Acceptance

- [x] `run_holon_flow.py` releases the live flow slot claim before `verify:batch-readiness` runs (or runs batch
      readiness detached after releasing the slot) so post-Stage-5 batch CI never counts against live flow capacity.
- [x] Hermetic tests under `tests/` verify the slot claim is released before `record_batch_readiness` blocks on combined
      CI under `uv run pytest`.

## Resolution

- Closed `hb_stack` (stopping `FlowHeartbeat` and calling `release_flow_claim`) in
  `.agents/skills/holon_flow/scripts/run_holon_flow.py` immediately after `verify` succeeds and before
  `verify:batch-readiness` runs, and wrapped `record_batch_readiness` with `flow_registry.mark_slot_released` /
  `clear_released_slot` plus `flow_registry.filter_active_flow_keys` in `launch_readiness_checks.py`, `slot_keeper.py`,
  and `check_slot_utilisation.py` so post-Stage-5 batch CI never counts against live flow capacity.
- Added active-batch coalescing and superset supersession in `.agents/skills/holon_flow/scripts/flow_batch_readiness.py`
  so concurrent batch-readiness checks on the same repo coalesce or yield to newer superset batches.
- Added hermetic tests in `tests/test_flow_batch_readiness.py` and `tests/test_flow_registry.py`.
