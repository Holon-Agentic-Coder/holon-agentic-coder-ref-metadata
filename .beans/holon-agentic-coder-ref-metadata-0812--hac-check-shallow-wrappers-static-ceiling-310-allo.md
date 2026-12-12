---
# holon-agentic-coder-ref-metadata-0812
title: "HAC check_shallow_wrappers static ceiling 310 allows new shallow wrappers to regress"
status: todo
type: task
priority: normal
tags:
  - hac
  - modularity
  - hygiene
created_at: 2026-12-07T16:04:33Z
updated_at: 2026-12-08T10:13:51Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`).

### Evidence

- Between `9d933e61d` and `e5ee26ef5`, `0713` Slices 9–10 (`PR #663`, `PR #667`) inlined shallow wrappers, yet
  `ecosystem_audit.py` measured `shallow_wrappers` **increasing `222 -> 224` (`+2`)**: `PR #662` (`0795`) added 3 new
  AST-flagged wrappers in `flow/github/adapter.py` (`pr_lifecycle_view`, `pr_mark_draft`, `pr_post_comment`), `PR #665`
  (`0803`) added 3 in `base_ci_gate.py` (`git_origin_url`, `origin_base_head_sha`, `starting_base_head_sha`), and
  `flow/pipeline.py` added `_run_child_pipeline`.
- `scripts/check_shallow_wrappers.py:21-22` still pins `DEFAULT_MAX_WRAPPER_COUNT = 310`
  (`DEFAULT_MAX_WRAPPER_RATIO = 0.0765`) — `86` wrappers above `224` — so `Test - Hygiene` never catches new shallow
  wrappers added by non-`0713` PRs.

### Proposed Change

1. Lower `scripts/check_shallow_wrappers.py` `DEFAULT_MAX_WRAPPER_COUNT` and `DEFAULT_MAX_WRAPPER_RATIO` from
   `310`/`0.0765` down to current `origin/main` baseline (removing the `86`-wrapper slack), and add a per-PR ratchet or
   helper-count check so non-`0713` PRs cannot add new single-call private pass-through wrappers while `0713` is
   retiring them.
2. Update `tests/` covering `check_shallow_wrappers.py` so regressions fail `Test - Hygiene`.

### Expected Gain & Cost

- Stops new PRs (`#662`, `#665`) from silently re-introducing shallow wrappers while `0713` works down below `3%`.
- Cost: small bounded ratchet update in `scripts/check_shallow_wrappers.py` + tests (after confirming exact
  `origin/main` wrapper count under `scripts/check_shallow_wrappers.py` scan roots).
- 2026-12-07T20:57:42Z: Fifth-merge audit (`docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md`, `38b54c436`): `0713`
  Slices 11–13 (`#670`, `#671`, `#673`) plus `#678` inlined `21` wrappers (`check_shallow_wrappers.py` `266 -> 247`,
  `5.88% -> 5.45%`; `ecosystem_audit.py` `224 -> 215`, `5.0% -> 4.8%`), while `#674` added `2` wrappers in
  `plan_paths.py` (`_is_safe_intent_path`, `_is_under_plans`). `DEFAULT_MAX_WRAPPER_COUNT = 310` still leaves `63`
  wrappers of slack above `247`, and `check_shallow_wrappers.py` (`247`) diverges from `ecosystem_audit.py` (`215`) on
  `47` vs `15` functions (flagging `ast.BoolOp`/`ast.Attribute`/`ast.Subscript` predicates containing calls such as
  `is_matching_execution_record`, `is_delivered_record`, `_is_ledger_path`).
- 2026-12-08T10:13:51Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md): `ecosystem_audit.py`
  `shallow_wrappers` rose `215 -> 217` (`4.8%`) between `38b54c436` and `f238db021`:
  `flow/github/ci_head_reruns.py:awaiting_rerun_start` (`#664`) and
  `flow/stages/plan_scope_guard.py:_normalised_scope_paths` (`#679`); `0` removed.
  `scripts/check_shallow_wrappers.py:20` still pins `DEFAULT_MAX_WRAPPER_COUNT = 310`, so neither addition was flagged.

## Acceptance

- `scripts/check_shallow_wrappers.py` tightens `DEFAULT_MAX_WRAPPER_COUNT` and `DEFAULT_MAX_WRAPPER_RATIO` to the
  current `origin/main` count (removing the `310` slack) without failing on current `origin/main`.
- `uv run pytest` and `uv run task lint` pass cleanly on `holon-agentic-coder`.

## Resolution
