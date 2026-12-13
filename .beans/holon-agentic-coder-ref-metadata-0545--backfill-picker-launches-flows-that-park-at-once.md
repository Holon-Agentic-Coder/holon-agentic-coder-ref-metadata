---
# holon-agentic-coder-ref-metadata-0545
title: "Backfill picker launches flows that park at admission; pre-check touch sets and record each pick"
status: completed
type: task
priority: medium
tags:
  - flow
  - scheduling
  - backfill
  - holon-agentic-coder
created_at: 2026-11-26T21:10:00Z
updated_at: 2026-12-13T16:53:49Z
---

## Problem

The backfill rule (keep 4 flows running, honouring disjoint touch sets) is applied from intent scope by hand. The real
Stage 3 check uses the plan's touch set, which is wider (bean 0541), so a pick can be refused only after Stage 1 and 2
have run, and the slot then idles in a parked flow.

## Evidence (window 13:40Z to 21:05Z)

- 4 of the 5 flows in flight in this window (`module-budget-default-350`, `single-runner-per-checkpoint`,
  `flow-references-github-issues`, `admission-remote-in-flight`) parked at first Stage 3 admission on PR #342 or an
  older parked flow, after 9 to 70 min of Stage 1 to 3 work (e.g. `admission-remote-in-flight` started 14:23:32Z,
  refused 14:28:21Z). They held 4 backfill slots for 6.2 h to 7.7 h each: about 29 slot-hours of the roughly 31
  slot-hours the 4 slots offered between 13:30Z and 21:00Z produced no merge.
- Only one flow of that set (`prune-single-flow-kb-failures`) reached Stage 4 without parking; the five merges in the
  window (#347, #342, #346, #348, #349) came from flows already past Stage 3.
- Cost not measured: the pick decisions themselves are not logged (no `picked_at`, blockers considered, or predicted
  overlap), so idle slot time per decision cannot be read from `todo/` or the flow logs.

## Proposed change

1. Before launching a pick, run a dry admission (`holon flow --admission-dry-run <intent>`): the intent's scope against
   open PRs, live flows and the generated hub list (bean 0543); launch only when it reports no overlap, or launch a
   different bean.
2. Never fill a slot with a bean whose scope contains a known hub (lazy exports, `docs/architecture.md`, shared ledgers)
   while another PR or live flow holds it; queue it behind that PR instead of parking a process.
3. Append a one-line record per pick (time, bean, slots in use, predicted blockers) to a flow-launch log so idle-slot
   cost becomes measurable (the audit currently lists it as not measured).

## Expected gain

Frees 4 slots from long parks; each pick that would have parked starts another bean instead. The record turns "idle slot
cost" into a table next audit.

## Cost

A read-only dry-run mode over existing admission code; a log line per launch. Depends on 0541 so intent scope matches
the plan.

## Acceptance

- The dry run exits non-zero and names the blocker for the 2026-11-26 `admission-remote-in-flight` intent against open
  PR #342.
- A launch log with one entry per pick exists and is read by the post-merge skill.

## Acceptance (engine slice: admission dry run for a draft intent)

- The dry run exits non-zero and names the blocker for a draft intent whose scope shares a file with an open pull
  request; a hermetic test covers it with a fake open pull request.
- The dry run exits 0 for a disjoint scope and writes no admission record, lock, checkpoint, branch or ledger row.
- decide_admission without the new parameter behaves exactly as before; the existing admission tests pass unchanged.
- 'holon admission-check --help' is listed by 'holon --help' and says that the plan may widen the touch set.
- uv run pytest and uv run task lint pass.

## Notes

- 2026-12-08T11:46:18Z: Fifth-merge audit (2026-12-08T11-41-21Z): three more picks that could not launch or parked at
  once, each caught only after a driver subagent was spawned: CF-0157 (0747 s5b, whole-tree ratchet path,
  launch_readiness exit 1), CF-0158 (0637, noted as blocked on a maintainer instruction; repeats CF-0137), CF-0160
  (0823, refused at Stage 3 admission after 159.3 s, parked 23.5 min). overlap-scheduling is now 24 and readiness-check
  16 of 162 ledger rows. Proposed addition: the picker runs launch_readiness.py on a draft intent and reads the latest
  note of the bean for a recorded blocker before any driver is spawned, and records the pick with its verdict. The audit
  ranks this high (a recorded rule broken again).
- 2026-12-08T23:50:38Z: Engine slice drafted on HAC origin/main bc9eec7d:
  todo/intent-0545-hac-admission-check-dry-run.json (touch set flow/admission_decision.py,
  cli/commands/admission_check.py new, tests/flow/test_admission_scope_dry_run.py new,
  tests/cli/test_admission_check_cli.py new). Design: a read-only command holon admission-check INTENT runs
  decide_admission with the draft scope as its touch set (new keyword own), exit 1 naming the blocker. A separate
  command, not a flag on holon flow, keeps cli/commands/flow.py out of the touch set. Not prototyped. The launch log
  item stays harness-side. launch_readiness exit 1 only on the solo whole-tree-ratchet flow hac-complexity-final-s5b (it
  holds the scan roots until it lands); exit 0 with --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing
  none, no violation, exit 1 on advisory companion proposals only; intent_coverage COVERED
  (todo/intent-coverage-0545.json). Pairwise disjoint from the other nine drafted HAC intents. Not launched.
- 2026-12-09T04:33:06Z: PR #703 head e51746efbaff approved, calibrated, CI green, MERGEABLE/CLEAN; model claude-opus-5-5
  (Fable quota step-down)
- 2026-12-09T05:21:03Z: Post-merge 2026-12-09: PR #703 merged (engine part: holon admission-check dry-run command; merge
  commit 9011e896). Still open: acceptance item 1 (dry run against the 2026-11-26 admission-remote-in-flight intent
  exits non-zero naming the blocker for open PR #342; no run is recorded) and item 2 (launch log with one entry per
  pick, read by the post-merge skill; the picker is not in PR #703). Stays in-progress.

## Resolution

Delivered across engine and harness:

- **Engine dry-run admission (`holon admission-check`)**: merged in HAC
  [PR #703](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/703) (`9011e896`), adding
  `cli/commands/admission_check.py` and `decide_admission(..., own=...)` in `flow/admission_decision.py` with hermetic
  tests (`tests/flow/test_admission_scope_dry_run.py`, `tests/cli/test_admission_check_cli.py`).
- **Harness pre-launch overlap and readiness gates**: `.agents/scripts/launch_readiness.py` (`launch_refusal`,
  `holders`, `disk_parked_holders`), `.agents/skills/holon_flow/scripts/run_holon_flow.py` (`preflight:overlap`,
  `preflight:launch-cap`), and `.agents/scripts/slot_keeper.py` + `.agents/scripts/slot_keeper_holds.py` (`0481`,
  `0628`, `0775`, `0943`) pre-check intent scopes and plan touch sets against open PRs, live flows, parked checkpoints,
  on-disk parked worktrees, and whole-tree ratchets before launching.
- **Pick, run, and idle-slot logging**: `slot_keeper.py` logs every pick/hold pass in `todo/slot-keeper.log`
  (`launched=... held=...`), `.agents/skills/holon_flow/scripts/flow_runs.py` logs every launch/resume attempt in
  `.subagent/flow_runs.jsonl`, and `.agents/scripts/check_slot_utilisation.py --measure-idle` measures idle slot-hours
  from `todo/flow-*.log`.
- **Superseded historical phrasing**: PR #342 merged on 2026-11-26 and its 2026-11-26 `admission-remote-in-flight` draft
  intent no longer exists (covered hermetically in HAC `test_admission_scope_dry_run.py` / `test_admission_check_cli.py`
  and harness `test_launch_readiness.py` / `test_slot_keeper.py`); the "read by the post-merge skill" wording is
  superseded by `slot_keeper.py` owning backfill picking and `post_merge_next.py` deriving recommendations from live
  PRs, containers, and checkpoints (`0654`, `0906`).
- Verified with
  `uv run pytest tests/test_launch_readiness.py tests/test_launch_readiness_checks.py tests/test_slot_keeper.py`.
