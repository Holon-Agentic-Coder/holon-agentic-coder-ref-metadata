---
# holon-agentic-coder-ref-metadata-0543
title: "Derive flow/lazy_exports.py from the flow modules instead of hand-editing a hub file"
status: completed
type: task
priority: high
tags:
  - flow
  - architecture
  - admission
  - holon-agentic-coder
created_at: 2026-11-26T21:10:00Z
updated_at: 2026-12-05T10:06:01Z
---

## Problem

`apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.py` (188 lines, plus `lazy_exports_review.py` and
`lazy_exports_sync.py`) is a hand-written table "owning module -> exported names". Every flow that adds, renames or
moves a flow function must edit it, so it is a hub file that no intent scope can predict.

## Evidence (2026-11-26 13:40Z to 21:05Z audit window)

- 3 Stage 3 refusals name `lazy_exports.py` as the overlapping path on open PR #342 (13:18:56Z
  `module-budget-default-350`, 14:28:21Z `admission-remote-in-flight`, 14:50:04Z `single-runner-per-checkpoint`); a
  fourth, at 20:59:41Z, is against the parked `module-budget-default-350` flow. Those 3 flows parked for 7.7 h, 6.5 h
  and 6.2 h (13:18Z/14:28Z/14:50Z until PR #342 merged at 20:58Z), about 20 flow-hours, on this file (plus
  `docs/architecture.md` and `docs/git_flow.md` for two of them).
- Today's earlier logs show 4 more Stage 3 discards for the same file or its siblings being edited outside the plan's
  touch set (04:31Z, 05:13Z, 06:53Z, 14:47Z; "the execution changed N file(s) outside the plan's touch set ...
  lazy_exports.py"), each throwing away a finished execution (bean 0414) and forcing a re-plan.
- 9 flow logs under `todo/` mention the file; PR #342 and #283 and #263 touched it in the last four days.
- The table duplicates information the modules already hold (their public names / `__all__`), so a wrong or missing
  entry is only caught when the lazy `__getattr__` fails at import time.
- **Audit update (2026-11-27T15:46Z):** `flow/lazy_exports_review.py` (`88` lines, `REVIEW_LAZY_EXPORTS`) caused three
  back-to-back failures in the `12:00Z–12:30Z` window alone: `CF-0060` (`0607` `PR #423` halted in Stage 4), `CF-0062`
  (`0607` parked at Stage 3 admission overlapping `0424`'s dynamic re-plan), and `CF-0064` (`0424` halted in Stage 3
  after 2 re-plans). Ensure `lazy_exports_review.py` and `lazy_exports_sync.py` are derived alongside `lazy_exports.py`.

## Proposed change

1. Generate the map: a deterministic script (and a unit test that fails on drift) builds `LAZY_EXPORTS` by scanning each
   `flow/*.py` module's `__all__` (or its public top-level names where `__all__` is absent), written into one generated
   file that is excluded from hand edits and from touch-set overlap (like a lockfile), or computed at import time from a
   committed one-line-per-module manifest that is itself regenerated, never edited by flows.
2. Add the generated file to the admission "mechanical paths" list so overlap on it never refuses a flow and the flow
   resolver regenerates it after a merge (it is a pure function of the tree).
3. Planner/executor: a flow that adds a flow function must not list the generated file in its touch set.

## Expected gain

Removes the most frequent hub overlap: about 20 parked flow-hours and 4 discarded executions in this window. Compatible
with beans 0379 and 0410 (architecture conflict magnets); extends 0410 rather than replacing it.

## Cost

One script, one test, a small import-time or generated file; low risk because the output is verifiable against the
current table byte for byte.

## Acceptance

- A test regenerates the map and asserts it equals the committed file; adding a function to a flow module without
  regenerating fails the test with the command to run.
- Admission ignores the generated file when computing overlap.

## Flow log

- parked 2026-12-04T05:16:35Z: flow hac-derive-lazy-exports (intent I-1796360994-hac-derive-lazy-exports, Stages 1-2
  done, runner claude-agent/claude-opus-5-5) refused at Stage 3 admission: blocked by PR #574
  (hac-ci-gate-core-workflows) on `apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.py`; resume from
  checkpoint `apps/holon-agentic-coder/flow-hac-derive-lazy-exports/.holon/flow/checkpoint-hac-derive-lazy-exports.json`
  (with --checkpoint, --no-wait-on-overlap) when PR #574 merges. Intent: todo/intent-0543-hac-derive-lazy-exports.json;
  log: todo/flow-hac-derive-lazy-exports.log.
- resumed 2026-12-04T05:28:49Z: blocker PR #574 merged 2026-12-04T05:19:31Z; flow resumed from checkpoint (claude-agent
  claude-opus-5-5, --no-wait-on-overlap).

## Resolution

Delivered via [HAC PR #579](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/579) (`9bcdb8d855`), merged
2026-12-05: the flow package lazy-export map is derived from the flow modules with a regeneration test instead of hand
edits. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus, calibration and CI gates ok).
