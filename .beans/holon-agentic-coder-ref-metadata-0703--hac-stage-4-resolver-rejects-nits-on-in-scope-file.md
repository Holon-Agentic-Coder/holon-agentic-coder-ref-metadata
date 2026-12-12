---
# holon-agentic-coder-ref-metadata-0703
title: "HAC: Stage 4 resolver rejects Nits on in-scope files as out of scope (PR #570 stale docstring)"
status: completed
type: task
priority: normal
created_at: 2026-12-04T04:46:44Z
updated_at: 2026-12-07T08:57:58Z
---

## Notes

On PR #570 (bean 0693) review iteration 2, the native resolver rejected 3 Nits as "out of scope" although they asked to
delete a stale module-docstring line in `scripts/ci_bookkeeping_chain.py`, a file in the intent scope. The stale line
contradicted the new behaviour and the PR still reached consensus.

Audit 2026-12-04T05:24:59Z: cost of the #570 miss. The rejected Nit was applied by hand after calibration (commit
`ec7a69e21` 04:47Z), which withdrew consensus and forced review iteration 4 + a second calibration (04:47-04:59Z, ~12m)
and left #570 at **10 pipeline heads / 100 runs / 27 cancelled** (worst of the wave).

- 2026-12-07T08:04:44Z: Launched flow hac-resolver-in-scope-nit-rules (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 85164a08: enforces out-of-scope restriction for in-scope Nits and mandatory
  application of docstring/non-why comment Nits in review_loop_prompt.py and review_loop.template.md (intent
  todo/intent-0703-hac-resolver-in-scope-nit-rules.json, coverage todo/intent-coverage-0703.json).
- 2026-12-07T08:46:06Z: READY: HAC PR #645 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/645, head
  a0229591a6363eab968cbad29174184e25350608, MERGEABLE/CLEAN) completed all 5 stages on antigravity-agent/gemini-4-neon.
  pr_readiness.py 645 --record: consensus APPROVED on 5cb4b675, Stage 5 calibrated
  (plans/I-1796630712-hac-resolver-in-scope-nit-rules/P-1796630739-ANA-G4N_calibration.md, Predicted EV 73.39 / Actual
  EV 71.21, delta -2.18), 18/18 CI checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok); awaiting
  maintainer merge.
- 2026-12-07T08:57:58Z: Merged PR #645 (c0099752a84633593607238b51441fd81e646ad5). pr_readiness.py 645 --record: READY
  head a0229591 (consensus=ok APPROVED on 5cb4b675, calibration=ok, pipeline=ok, 18/18 CI SUCCESS). main_ci_check.py:
  MAIN GREEN (d417af94).

## Acceptance

- The resolver may reject a Nit as out of scope only when the named file is outside the intent scope; a Nit on an
  in-scope file is applied or rejected with a substantive reason.
- A Nit asking to remove a docstring or non-`# why:` comment is always applied.
- pytest covers both rules.

## Resolution

Delivered via [PR #645](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/645) and merged into `main`
(`c0099752`):

- **Key Architectural Deliverables**: Updated
  `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop_prompt.py` and
  `holon-config/prompts/review_loop.template.md` so the Stage 4 resolver may reject a Nit as out of scope only when the
  named file is outside the intent scope, and must always apply any Nit asking to remove a docstring or non-`# why:`
  comment.
- **Verification & Tests**: Added hermetic unit tests in `apps/sandbox-executor/tests/test_review_loop_nit_rules.py`.
  `pr_readiness.py 645 --record`: head `a0229591` (consensus APPROVED on `5cb4b675`, Stage 5 calibration
  `plans/I-1796630712-hac-resolver-in-scope-nit-rules/P-1796630739-ANA-G4N_calibration.md`, 18/18 CI checks `SUCCESS`,
  gates: `consensus=ok`, `calibration=ok`, `pipeline=ok`). Post-merge push-to-main CI verified `MAIN GREEN`
  (`d417af94`).
- **Holon Flow Traversal**: All 5 stages (`I-1796630712-hac-resolver-in-scope-nit-rules` -> `P-1796630739-ANA-G4N` ->
  `E-1796630945-ANA-G4N` -> Review Loop -> Calibration) completed cleanly on `antigravity-agent`/`gemini-4-neon`.
