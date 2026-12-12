---
# holon-agentic-coder-ref-metadata-0810
title: "HAC Stage 4 review loop re-runs full 3-reviewer ensemble on PENDING_CI resume despite DiffGate approval"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-4
  - ci
  - performance
  - holon-agentic-coder
created_at: 2026-12-07T16:04:33Z
updated_at: 2026-12-08T13:05:05Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`).

### Evidence

- `apps/sandbox-executor/src/sandbox_executor/flow/review/loop_iteration.py:128-149` (`_sync_and_review_iteration`)
  unconditionally invokes `delta_review.begin_review_pass` and runs the full 3-reviewer ensemble without ever checking
  `diff_gate_holds(context, repo_dir, head)` (`flow/review/approval_gates.py:123`).
- Across this single window, **5 flows** already held `3/3 APPROVED (0/0/0)` (`DiffGate.approved=True`) on unchanged
  code, hit `1800 s` `PENDING_CI` or `macos-latest` pre-step cancellations, and re-ran full 3-reviewer ensembles
  (`7–12 min` each):
  - `0713s12` (`PR #670`): `3/3 APPROVED` in iter 1 (`13:45Z`), hit `macos-latest` pre-step cancels, then re-ran full
    3-reviewer ensembles in iter 2 (`11.5m`) and iter 3 (`8.8m`) (`20.3 min` wasted reviewer passes, `95.2 min` Stage
    4).
  - `0802` (`PR #664`): `3/3 APPROVED` in iter 2 (`12:47Z`), hit `macos-latest` cancel/pending, then re-ran full
    3-reviewer ensembles in iter 3 (`11.4m`), iter 4 (`10.4m`), and iter 5 (`15:56Z`) (`143.9 min` Stage 4).
  - `0713s11` (`PR #673`), `0713s13` (`PR #671`), and `0747s5` (`PR #672`): all `3` hit `1800 s` `PENDING_CI` after
    `3/3 APPROVED`, halted (`42.2m–68.0m` Stage 4), and re-ran full 3-reviewer ensembles on `15:56Z` resume
    (`full (no reviewable change)`).

### Proposed Change

1. In `flow/review/loop_iteration.py` (`_sync_and_review_iteration`) and `flow/stages/review.py`, persist the approved
   `DiffGate` (`context.review_state["gates"]["diff"]`) and last approved `ReviewerResult` summaries across `PENDING_CI`
   halts/resumes and CI-only iterations. When `diff_gate_holds(context, repo_dir, head)` is `True` (and no new
   code/target-merge delta invalidated the fingerprint), skip dispatching the 3-reviewer ensemble, reuse the held
   `DiffGate` approval, re-trigger any cancelled CI run once, and proceed directly to `_inspect_ci_and_record_gates`.
2. Make Stage 4 CI wait budget configurable via `HOLON_REVIEW_CI_WAIT_SECONDS` (env registry + `budgets.py`) so flows
   can tolerate `macos-latest` runner backlogs without halting `3/3 APPROVED` PRs at `1800 s`.
3. Add hermetic tests in `apps/sandbox-executor/tests/flow/review/` covering `PENDING_CI` resume and CI-noise retry
   skipping the 3-reviewer ensemble while `diff_gate_holds` is `True` (and still re-reviewing when the diff changes).

### Expected Gain & Cost

- Saves `10–30 min` of redundant 3-reviewer LLM calls per `PENDING_CI` resume or `macos-latest` CI cancel (`~72 min`
  observed in this window across `#664`, `#670`, `#671`, `#672`, `#673`).
- Cost: small bounded Stage 4 `loop_iteration.py` + `approval_gates.py` + `env_registry` change with hermetic tests.
- 2026-12-07T20:49:40Z: Launched HAC flow hac-s4-diffgate-reuse (0e72b5be, antigravity-agent/gemini-4-neon, --bean 0810)
  off green main 38b54c43.
- 2026-12-07T22:25:42Z: Halted during Stage 2 re-plan (attempt 1 of 2, P-1796681602, no open PR): Stage 3 E-1796676904
  pushed then hit touch_set_violation on flow/review/records.py and
  tests/flow/review/test_carried_finding_clean_tree.py; Stage 2 re-plan then failed repository Prettier check because
  container npx --yes prettier@latest hit UNABLE_TO_VERIFY_LEAF_SIGNATURE on https://registry.npmjs.org behind Fortinet
  TLS inspection (O=Fortinet, CN=FG200FT923912043). Parked with flow-hac-s4-diffgate-reuse checkpoint preserved until
  registry.npmjs.org TLS access is clear or 0817 pins Prettier offline (also include records.py and
  test_carried_finding_clean_tree.py when re-cutting/resuming).
- 2026-12-08T02:47:14Z: Stale non-PR worktree bundled to
  todo/stale-worktree-backups/hac-s4-diffgate-reuse-20261208T024640Z.bundle and pruned after PRs #664/#672/#679/#680
  merged into main f238db02; restart from current main once 0817/Prettier TLS allows.
- 2026-12-08T10:25:26Z: Restart as hac-s4-diffgate-reuse-v2 off HAC main f238db02 (antigravity-agent/gemini-4-neon): v2
  scope adds flow/review/records.py, test_carried_finding_clean_tree.py, test_approval_gates.py, test_records.py,
  test_loop_gates_and_ci.py; readiness: acceptance 1-2 undelivered on main, item 3 (HOLON_REVIEW_CI_WAIT_SECONDS)
  already delivered (PR #567, excluded); role-container npx prettier@latest OK (3.10.2); intent-check companions
  advisory only; launch_readiness exit 0 (no overlap, no ratchet path).
- 2026-12-08T11:41:04Z: Halted: hac-s4-diffgate-reuse-v2 failed Stage 3 after 2 re-plan attempts (no PR) on
  touch_set_violation for flow/review/records.py. Confirmed cause: all 3 plans omitted records.py from the Touch Set (v2
  goal worded it as optional) while every execution (tests green) had to edit records.py so the new diff_gate_reuse.py
  would not raise the import-cycle ratchet (flow -> review_ensemble 14 / review_report 13). Worktree
  flow-hac-s4-diffgate-reuse-v2, checkpoint and I-1796725555 branches (pushed) kept. v3 intent drafted
  (intent-0810-hac-s4-diffgate-reuse-v3.json: Touch Set must list records.py, inverse lives in records.py,
  diff_gate_reuse.py never imports review_ensemble/review_report); not launched: the v2 flow worktree holds the same
  files for preflight:overlap until it is bundled and pruned. Ledger row appended; engine side tracked in bean 0418.
- 2026-12-08T11:45:46Z: Re-cut as hac-s4-diffgate-reuse-v3 off HAC main 438fa532 (antigravity-agent/gemini-4-neon). v2
  worktree and I-1796725555 branches bundled to
  todo/stale-worktree-backups/hac-s4-diffgate-reuse-v2-1796725555-20261208T114334Z.bundle (verified, checkpoint copied
  beside it) and pruned locally and on origin. v3 design removes the ratchet risk: no new source module; records.py
  REQUIRED (reviewer_from_summary next to _reviewer_summary, names added to its existing review_ensemble import
  statement), reuse decision in approval_gates.py, lazy_exports.json in scope; goal, constraints and acceptance all say
  the Touch Set MUST list records.py. Readiness: acceptance 1-2 undelivered on main 438fa532 (loop_iteration 346L,
  records 323L, approval_gates 173L unchanged since v2), item 3 delivered (PR #567, excluded); import-cycle ratchet keys
  sites by file+statement line (flow->review_ensemble 14, flow->review_report 13 full) so extending existing import
  statements adds none; intent-check: no missing paths, companions advisory (v2 full suite changed only the listed
  tests); launch_readiness exit 0 (8 files, no overlap with PRs #683/#684/#685/#688, no ratchet path).
- 2026-12-08T12:06:39Z: v3 Stage 3 completed (no touch-set violation): plan P-1796730401 Touch Set listed records.py and
  all 8 scope files; execution E-1796730629 changes 8 paths; Stage 4 review loop started.
- 2026-12-08T12:40:24Z: v3 flow hac-s4-diffgate-reuse-v3 completed all 5 stages: HAC PR #689 (head 8aa5630e), Stage 4
  3/3 APPROVED (0/0/0) at iteration 1, Stage 5 calibrated
  (plans/I-1796730372-hac-s4-diffgate-reuse-v3/P-1796730401-ANA-G4N_calibration.md in PR diff; EV predicted 72.32,
  actual 75.15), CI 18/18 pass, MERGEABLE/CLEAN; no ratchet or budget file touched, no docstrings or non-why comments in
  the diff. Awaiting maintainer merge.

## Acceptance

- When `diff_gate_holds(context, repo_dir, head)` is `True` on Stage 4 resume after `PENDING_CI` or on a CI-only retry
  iteration, `_sync_and_review_iteration` skips re-running the 3-reviewer ensemble and proceeds directly to CI
  inspection / settle with the held `3/3 APPROVED` verdicts preserved.
- Whenever a target merge or new code commit invalidates `diff_gate_holds`, the review ensemble still runs as normal.
- Stage 4 CI wait budget is configurable via `HOLON_REVIEW_CI_WAIT_SECONDS` (documented in `env_registry` and
  `docs/environment_variables.md`).
- `uv run pytest` and `uv run task lint` pass with hermetic tests for `PENDING_CI` resume and diff-fingerprint
  invalidation.

## Resolution

Delivered via [PR #689](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/689) and merged into `main`
(`e400dc51`, merged by the maintainer 2026-12-08T12:53:12Z; flow `hac-s4-diffgate-reuse-v3`, head `8aa5630e`):

- **Key Architectural Deliverables**: `_sync_and_review_iteration` in `flow/review/loop_iteration.py` no longer
  dispatches the 3-reviewer ensemble unconditionally: when the held `DiffGate` approval still holds for the head (reuse
  decision in `flow/review/approval_gates.py`), it reuses the persisted `3/3 APPROVED` reviewer summaries
  (`reviewer_from_summary` next to `_reviewer_summary` in `flow/review/records.py`, exported through
  `flow/lazy_exports.json`) and goes straight to CI inspection; a target merge or new code commit that invalidates the
  gate still runs the full ensemble. No new source module, no ratchet or budget file touched (acceptance items 1 and 2).
- **Acceptance item 3** (`HOLON_REVIEW_CI_WAIT_SECONDS`) was already delivered by PR #567 and was excluded from this
  flow's scope.
- **Verification & Tests**: new hermetic `tests/flow/review/test_loop_diff_gate_reuse.py` (313 lines) plus additions to
  `test_approval_gates.py`, `test_records.py` and `test_carried_finding_clean_tree.py`; PR diff 14 files, +1378/-42.
  Merge-time checks 18/18 `SUCCESS` (`pr_readiness.py --record`: READY, consensus=ok, calibration=ok, pipeline=ok,
  review verdict `APPROVED` on `a64a35b4`, no outstanding gates).
- **Holon Flow Traversal**: all 5 stages completed (Intent -> Plan `P-1796730401-ANA-G4N` -> Execute
  `E-1796730629-ANA-G4N` -> Review Loop 3/3 APPROVED (0/0/0) at iteration 1 -> Calibration
  `plans/I-1796730372-hac-s4-diffgate-reuse-v3/P-1796730401-ANA-G4N_calibration.md`, EV predicted 72.32, actual 75.15,
  as reported by the flow). Third attempt: v1 parked on the Prettier TLS failure, v2 halted on the `records.py`
  touch-set omission.
- **Post-merge**: HAC `main` fast-forwarded to `e400dc51`; worktree `flow-hac-s4-diffgate-reuse-v3` and the
  `I-1796730372-hac-s4-diffgate-reuse-v3/` branches pruned locally and on origin (`PRUNED CLEAN`).
