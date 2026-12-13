---
# holon-agentic-coder-ref-metadata-0628
title: "Pre-launch overlap guard scans all parked flow Touch Sets on disk"
status: completed
type: feature
priority: high
tags:
  - harness
  - overlap-scheduling
  - slot-keeper
created_at: 2026-11-27T11:52:42Z
updated_at: 2026-12-13T15:23:43Z
---

## Notes

### Evidence (2026-11-27T11:52Z fifth-merge audit)

- `overlap-scheduling` has **15 entries** in `.agents/ledger/coordinator-failures.jsonl`, including repeats `CF-0046`
  (`0590`), `CF-0050` (`0599`), `CF-0056` (`0535` on `loop.py`), and `CF-0057` (`0610` parked at `11:18:45Z` for
  `4.8 min` wasted Stage 1–2 run on `0216`'s `flow/stages/plan.py`).
- Parked flow `0216` (`apps/holon-agentic-coder/flow-flow-references-github-issues/`, blocked since
  `2026-11-26T21:23:42Z`) has now blocked both `0590` (`CF-0046`) and `0610` (`CF-0057`) because:
  1. `.agents/scripts/slot_keeper.py:253-260` (`parked_holders`) only inspects entries with `kind == "resume"` inside
     `queue.json`, ignoring non-completed `apps/*/flow-*/` worktrees on disk that are not in `queue.json`.
  2. Direct launches via `.agents/skills/holon_flow/scripts/run_holon_flow.py` do not scan all on-disk
     `apps/*/flow-*/plans/*/P-*.md ## Touch Set` files before starting Stage 1, so coordinators relied on grepping
     `checkpoint-*.json` (`CF-0057`) and missed `plan.py` in `0216`'s `P-1795727982-CLA-CO5.5.md`.
- **`CF-0062` (`0607` vs `0424`, `12:08:30Z`, 16th `overlap-scheduling` failure):** Relaunched `0607` (`I-1795780932`,
  with `flow/lazy_exports_review.py` in scope) parked at Stage 3 admission (`EV 52.20`) because concurrent live `0424`
  (`review-posting-transient-retry`) dynamically re-planned in `P-1795780572` and added `lazy_exports_review.py` to its
  Touch Set. Pre-launch overlap checks should flag live Stage 2–3 `flow/review/*` flows as implicitly contesting
  `flow/lazy_exports_review.py` (and `flow/*` flows as contesting `flow/lazy_exports.py`) until `0543` removes the hubs.
- **Audit update (`2026-11-28T00:01Z`, `CF-0066, CF-0068, CF-0072, CF-0073, CF-0078` -> `21` total `overlap-scheduling`
  rows):**
  - `CF-0066` (Coherence `0588` vs `#86` deleting `tests/test_scripts_self_doc.py`) and `CF-0078` (`0535 s2` vs
    `HAC #428` deleting `test_self_doc_runners_launcher.py`) show concurrent flows collide with open PRs deleting
    hardcoded `*_self_doc.py` files.
  - `CF-0068` (`0617` vs `0590` on `tests/flow/test_{dispatch,git_refs,pipeline}.py`) and `CF-0072` (`0519` vs `0535` on
    `lazy_exports.py`) parked behind live Stage 2/3 plan expansions.
  - **`CF-0073` (mutual deadlock):** `0590` was refused at Stage 3 admission by `0617`'s pre-Stage-3 parked worktree
    (`P-1795795893`), which had already parked behind `0590` (`CF-0068`). Pre-launch / re-cut helpers should prune
    pre-Stage-3 parked worktrees (zero Stage 3 code) when re-cutting their blocker, and reject launches touching
    directories guarded by open `*_self_doc.py`-pruning PRs.

### Proposed Change

1. Extract a shared harness helper (e.g. in `.agents/scripts/slot_keeper.py` or a small module imported by
   `run_holon_flow.py`) that scans every non-completed `apps/<repo>/flow-*/` worktree's `.holon/flow/checkpoint-*.json`,
   reads the latest `plans/*/P-*.md ## Touch Set` (falling back to intent `scope`), and also inspects open PR changed
   files.
2. Invoke this check automatically in `slot_keeper.py` (`parked_holders`) and `run_holon_flow.py` pre-flight (unless
   explicitly overridden), failing fast before Stage 1 with the exact overlapping parked worktree/PR, conflicting file,
   and oldest unblocked chain head (`CF-0046`).

### Expected Gain & Cost

- Prevents recurring `overlap-scheduling` wastes (`~3–5 min` per parked Stage 1–2 launch: `CF-0046`, `CF-0056`,
  `CF-0057`) and enforces `CF-0046`/`CF-0057` rules mechanically instead of relying on coordinator memory.
- Cost: ~60 lines in `.agents/scripts/` and `.agents/skills/holon_flow/scripts/run_holon_flow.py` + harness pytest.

## Acceptance Criteria

- [x] A shared helper scans all on-disk non-completed `apps/<repo>/flow-*/` worktrees' `plans/*/P-*.md ## Touch Set`
      (and intent scopes) regardless of `queue.json` membership.
- [x] Both `slot_keeper.py` and `run_holon_flow.py` pre-flight block or refuse overlapping launches against any parked
      on-disk flow worktree and print the blocking flow/file plus oldest unblocked chain head.
- [x] Harness unit tests verify parked on-disk `## Touch Set` detection and pre-flight refusal; `uv run pytest` passes.

## Resolution

Completed via harness changes (alongside earlier `0775` work in `.agents/scripts/launch_readiness_holders.py`):

- Added `.agents/scripts/launch_readiness_parked.py` with `disk_plan_touch_set`, `oldest_unblocked_chain_head`,
  `format_chain_head`, and `disk_parked_holders` to scan non-completed `apps/<repo>/flow-*/` worktrees'
  `plans/*/P-*.md ## Touch Set`, checkpoints, and intent scopes regardless of `queue.json` membership.
- Wired `flow_holdings` and `chain_head_note` in `.agents/scripts/launch_readiness_holders.py` and
  `.agents/scripts/launch_readiness.py` so `run_holon_flow.py` preflight (`launch_refusal`) and CLI overlap checks
  refuse overlapping launches and print the oldest unblocked chain head.
- Wired `disk_parked_holders` into `.agents/scripts/slot_keeper_holds.py` and `.agents/scripts/slot_keeper.py` so
  `slot_keeper.py` refuses overlapping candidates against any on-disk parked worktree outside `queue.json` and
  logs/prints the blocking flow/file and oldest unblocked chain head.
- Added unit tests in `tests/test_launch_readiness_checks.py` and `tests/test_slot_keeper.py`.
