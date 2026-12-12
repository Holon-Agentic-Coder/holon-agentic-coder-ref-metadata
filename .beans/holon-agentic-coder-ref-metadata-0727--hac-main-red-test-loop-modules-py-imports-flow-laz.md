---
# holon-agentic-coder-ref-metadata-0727
title: "HAC main red: test_loop_modules.py imports flow.lazy_exports_review, which the derived lazy-export map removed"
status: completed
type: bug
priority: critical
tags:
  - holon-agentic-coder
  - pipeline
created_at: 2026-12-05T10:00:59Z
updated_at: 2026-12-05T12:09:53Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit.

### Evidence

- `holon-agentic-coder` `main` is red from `1808a58` (#581) onward: `Test - Integration` (run 47506869540 and the runs
  on `230efdf`, `7d0991c`, `e9b9d37`) fails at collection with
  `ModuleNotFoundError: No module named 'sandbox_executor.flow.lazy_exports_review'` from
  `apps/sandbox-executor/tests/flow/review/test_loop_modules.py:8`
  (`from sandbox_executor.flow.lazy_exports_review import REVIEW_LAZY_EXPORTS`).
- #579 (`hac-derive-lazy-exports`, `9bcdb8d`) deleted `flow/lazy_exports_review.py` and derives the map into
  `flow/lazy_exports.json`; #581 (`hac-split-loop-py`, `1808a58`) was built on a base that still had the module and
  added a test importing it. Both were green on their own base; the maintainer merged them 34 s apart. Same failure
  shape as bean 0724 (systemic fix: bean 0725).

### Fix

- Rewrite `test_loop_modules.py` to read the derived map (`sandbox_executor.flow.lazy_exports`) instead of the removed
  module; check every other reference with `git grep lazy_exports_review`.

## Acceptance

- `Test - Integration` and `Test - Unit` green on HAC `main`; `git grep lazy_exports_review` returns nothing.

## Resolution

- PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/597 fixes all three failures from the batch merge:
  test_loop_modules.py now reads `flow.lazy_exports.LAZY_EXPORTS`, `reviewers_sandboxed` is a function again, and
  `lazy_exports.json` was regenerated (adds `SCOPE_EXPANSION_HEADING`). Unit and integration are green.
- Stage 4: all three reviewers approved in iterations 1-5. The only red check is `Workspace survival (ubuntu-latest)`,
  caused by the older test-pollution bug on main (bean 0737) whose fix is outside the touch set. On 2026-12-05 the
  maintainer accepted that check (option a). The review loop was stopped and Stage 5 was hand-run with `holon calibrate`
  (predicted EV 72.42, actual 80.83, ΔEV +8.41). The calibration report is in the PR diff, and the PR is MERGEABLE and
  awaits the maintainer's merge.
- Merged 2026-12-05 by the maintainer as `268a5962` (PR #597, mergedAt 2026-12-05T11:59:55Z). Post-merge: HAC main
  fast-forwarded to `268a5962`, images and CLIs rebuilt (install-holon), `post_merge_prune.py --pr 597` PRUNED CLEAN.
  pr_readiness --record: head `7223b8ab`, calibrate=success (`P-1796465146-CLA-CO5.5_calibration.md`), merge-time CI
  17/18 green with Workspace survival pending (accepted, bean 0737).
- Acceptance met: push-to-main CI on `268a5962` has `Test - Integration` and `Test - Unit` green, and
  `git grep lazy_exports_review -- apps` is empty. The only red job is `Workspace survival (ubuntu-latest)` (Test -
  Stress, run 47517285112), the bean 0737 signature.
