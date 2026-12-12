---
# holon-agentic-coder-ref-metadata-0910
title:
  "Stage 4 review loops that do not converge are the top halt cause: cap at 4 iterations, re-scope, measure convergence"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-4
  - review
  - holon-agentic-coder
created_at: 2026-12-10T06:51:12Z
updated_at: 2026-12-10T13:16:07Z
---

## Notes

Found by the EV/entropy/risk audit of past flow PRs (`docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md`, bean 0908):
review-loop non-convergence is the top halt cause (review-cap in 161 PR-cause rows; then tests 32, infra 20, conflicts
13, scope 7, quota 4). The engine cap is 25 iterations (`flow/context.py` `max_review_iterations: int = 25`). In
December, total review iterations had p90 = 4 overall and 5 in the medium band; EV per slot-hour falls from 14.7 (all
PRs) to 6.1 (4 or more iterations) and 3.7 (10 or more). Low-entropy/high-risk PRs are mostly small changes stuck in
review-cap loops.

Checked open beans first: 0409 (rejected findings and no-change resolver passes do not start another full review) and
0901 (halt on an already-suppressed nit) cut churn inside the loop but add no iteration cap, re-scope or convergence
metric, so this is a separate bean; it builds on both.

HAC home: the Stage 4 review loop (`apps/sandbox-executor/src/sandbox_executor/flow/review/`, `flow/context.py`).

- 2026-12-10T08:23:49Z: Intent drafted: todo/intent-0910-hac-review-cap-convergence.json (slug
  hac-review-cap-convergence; 11 files, about 320 lines; 2 concerns: iteration cap with re-scope halt, per-iteration
  convergence signal with its calibration line; 5 non-test source dirs, so above the 2-dir spread guide for mixed
  changes, kept as one improvement). Designed around running hac-adjudicated-nit-turn (loop_iteration.py,
  docs/review_consensus.md untouched) and queued exports-b (loop.py, lazy_exports.json untouched): new top-level
  review_convergence.py (DEFAULT_MAX_REVIEW_ITERATIONS = 4, ConvergenceSignal, re-scope message; imports nothing from
  the package, so no import-cycle edge or export-map change); FlowContext/checkpoint/holon flow default 25 -> 4; ACT-REV
  iteration rows gain review_convergence {iteration, open_findings, new_findings, repeated_findings, head_moved} via
  loop_runtime; Stage 4 failure at the cap with objecting reviewers says 'stopped at the review iteration cap (N of M)
  without converging; re-scope' naming up to 5 unconverged findings; accounting_of adds review_loop {iterations, cap,
  converged} and the calibration Review Churn section prints it. Risk to note: a resumed flow takes the new
  --max-review-iterations default 4 and halts at once if already past 4 (resume with an explicit higher flag); the cap
  is per review generation (a Stage 5 restart resets the count). Prototype on HAC main c9cad497a: full
  NPM_CONFIG_OFFLINE=true uv run task test 14939 passed, 10 skipped, 0 failed; task lint green (wrappers 128/310, mypy
  clean); patch todo/prototype-hac-review-cap-convergence.patch; coverage
  todo/intent-coverage-0910-hac-review-cap-convergence.json; launch_readiness --bean 0910 exit 0, No overlap; flow
  worktree diffs and open PRs #767-#770 checked by hand. Predicted EV 55, P(clean) 0.65, 1.8 slot-h; F1 30.4, F2 19.8,
  F3 5.9, F4 13.0 (Q 0.01 h, lambda 94.7, mu 1, band entropy 11.26, M 0.95 h). Not launched.
- 2026-12-10T08:24:51Z: Coordinator: when this merges and is installed, the default --max-review-iterations becomes 4
  and applies on resume; any flow resumed past iteration 4 must be resumed with an explicit --max-review-iterations, and
  the holon_flow skill resume steps must say so (update them in the post-merge step).
- 2026-12-10T11:58:26Z: flow PR #777 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/777), head
  814504c469b8772db3ca9fe775dcb6e18bcad06e, approved (3/3 reviewers, iteration 3), calibrated
  (plans/I-1796892302-hac-review-cap-convergence/P-1796892386-CLA-CO5.5_calibration.md in PR diff), model
  claude-opus-5-5, runner claude-agent; Stage 4 halted once at iteration 1 (resolver needed out-of-touch-set edits to
  loop_state.py and loop_iteration.py) and was resumed once from checkpoint

## Acceptance

- Past 4 total review iterations (configurable, default 4) the loop stops iterating and re-scopes: it records the
  unconverged findings and either narrows the PR to the converged part or halts with a re-scope report naming the open
  findings, instead of running to the 25-iteration cap.
- Every iteration records a convergence signal (open findings count, new vs repeated findings, whether the head moved)
  in the executions ledger, and the calibration report states iterations used and whether the loop converged.
- A test reproduces a non-converging loop (same finding raised past iteration 4) and asserts the re-scope path, not
  another full review.
- Nits are still actioned (applied or rejected with a reason) before the cap is read as reached.
- Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #777](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/777) and merged into `main`
(`98e7f864`), verified on `origin/main` at `3a834409`:

- **Iteration cap and re-scope**: `review_convergence.py` sets `DEFAULT_MAX_REVIEW_ITERATIONS` (4), used by the flow
  CLI, `FlowContext` and checkpoints; the cap-reached message names the unconverged findings and asks for a re-scope
  (`flow/stages/review.py`).
- **Convergence signal**: every ACT-REV iteration row carries `review_convergence` via `loop_runtime.py`; the
  calibration Review Churn section prints iterations, cap and convergence.
- **Test**: `apps/sandbox-executor/tests/flow/review/test_review_convergence.py` reproduces a non-converging loop and
  asserts the re-scope path.
- **Nits and self-explaining code**: PR diff adds no docstrings or non-`# why:` comments; nits are actioned by the
  review loop before the cap is read.
- **Verification**: Stage 4 approved (3/3 reviewers, iteration 3); Stage 5 calibrated; CI green on the PR head.
