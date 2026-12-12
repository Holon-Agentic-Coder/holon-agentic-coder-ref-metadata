---
# holon-agentic-coder-ref-metadata-0884
title:
  "An intent that changes a shared helper launches without its callers checked; the launch check lists importers outside
  the touch set"
status: completed
type: task
priority: high
tags:
  - harness
  - intent
  - readiness
created_at: 2026-12-09T21:58:11Z
updated_at: 2026-12-10T23:20:34Z
---

## Notes

Found by the 2026-12-09T21:53:21Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md`) from coordinator failure `CF-0178`. Target: the harness
(`.agents/skills/holon_flow/scripts/launch_readiness.py` and the intent drafting brief); no target-repository change.

### Evidence

- `CF-0178`: bean `0871` slice 1 (`hac-pr-draft-until-calibrated`, PR `#727`) put `--draft` in the shared `gh pr create`
  builder. That also turned the calibration follow-up PRs into drafts. The fix needed
  `apps/sandbox-executor/src/sandbox_executor/calibration_follow_up.py`, outside the 3-file touch set. Stage 4 halted
  twice on `resolver needs out-of-touch-set edit(s)` (`16:53:17Z`, `17:16:22Z`), after `30.5 min` of Stage 3 and
  `32.7 min` of Stage 4. PR `#727` is still open, and the flow worktree is parked.
- The same Stage 4 halt ended `hac-convergence-pr-own-change` (`#718`) at `14:31:08Z` (`CF-0175`): `40.5 min` of Stage 4
  lost on `tests/test_review_dispatch.py` and `loop_resolver_step.py`, which are callers outside the touch set.
- The rule in the ledger ("the drafter lists every caller (rg) and either scopes them in or states why each is
  unaffected") has no check. `launch_readiness` checks overlap only, and `holon intent-check` does not read call sites.

### Proposed change

`launch_readiness` gains a callers check. For each `def` the intent's goal names in a scope file, it runs one
`git grep -n "<name>("` on the base commit and lists every match outside the touch set. Launch is refused unless each
listed file is in the scope or is named in the intent's assumptions with the reason it is unaffected. The drafter brief
points at the check, not at the rule text.

### Expected gain and cost

- Gain: about `55 min` of one slot and a re-cut per occurrence (`#727`), plus `~40 min` on `#718`; two of the window's
  three resolver scope halts.
- Cost: one small harness script change and its tests; false positives cost one assumption line in the intent.
- Related: `0775` (launch readiness script), `0590` (explicit assumptions), `0439` (resolver scope guard).
- 2026-12-10T12:12:27Z: Audit 2026-12-10T12:06:21Z (docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md): the class has
  repeated four more times today, so raised to high (CF-0192, CF-0196, CF-0202 and bean 0910; CF-0175 and CF-0178
  before). All four were the only Stage 4 failures of the 07:06-12:06Z window: 0901 hac-adjudicated-nit-turn
  (delta_review.py, two halts, PR #769 closed, v2 re-cut), 0910 hac-review-cap-convergence (loop_state.py and
  loop_iteration.py, one halt, about 1 h resume), 0919 coh-mypy-strict-sweep (scripts/check_no_harness_references.py, PR
  #176 closed, v2 re-cut), 0409 v2 (delta_review_request.py, PR #747 closed, 1.5 h). About 4-5 slot-hours and three
  re-cuts. Would the drafter gate have caught them? Not as built: intent_coverage.coverage_refusal maps bean acceptance
  items to intent items and checks full-suite evidence only, and launch_readiness checks overlap, holders and ratchets;
  neither reads the prototype diff. Three mechanical checks on the prototype patch would have: (a) cross-module private
  names: the 0901 prototype calls delta_review._pull_request_base and delta_review._RECHECK_REASON, so delta_review.py
  belonged in scope; (b) checker dodges added by the diff (vars(x)['name'], getattr with a literal, cast(), new type:
  ignore): the 0919 prototype asserts vars(checker)['scan_text']; (c) a scope note that leaves a file out because a
  running flow or open PR holds it (0910 kept loop_iteration.py untouched for hac-adjudicated-nit-turn and moved the
  state into loop_runtime, which the reviewers rejected): such an intent waits for that flow instead of designing around
  it. The callers check already proposed here covers CF-0178 and CF-0192 (a reused prompt builder). Each flagged module
  is scoped in or named in the intent assumptions with a reason. Complementary engine fix: bean 0418 (Stage 4 widens the
  touch set to a reviewed neighbour file and keeps the passing execution). HAC home: holon intent-check (the engine's
  intent validation), ported with 0887; until then .agents/skills/holon_flow/scripts/launch_readiness.py.
- 2026-12-10T12:24:23Z: Harness part delivered: launch_readiness reads the prototype patch (todo/prototype-<slug>.patch,
  applied in memory at --base, default the coverage full_suite.base_sha) through .agents/scripts/prototype_patch.py,
  prototype_imports.py, launch_readiness_prototype.py and launch_readiness_prototype_report.py, and refuses on (a)
  private names of out-of-scope modules, (b) type-checker workarounds (vars(x)[...], getattr/setattr with a literal,
  cast, type: ignore) aimed at out-of-scope modules, (c) out-of-scope callers (that import the changed module) of
  functions whose behaviour the patch changes, directly or through a same-file caller, and (d) out_of_scope notes
  leaving a file out because a flow or PR holds it (holder named); excluded direct import neighbours print as warnings.
  Waiver: an assumption statement naming the file's full path (for callers also the changed file's path with the
  helper). With --bean a missing patch is refused. Replays at their bases all exit 1: 0871 slice 1 (e66753a8) names
  calibration_follow_up.py and flow/github/pr.py (callers of open_or_update); 0901 v1 (b493beac) names delta_review.py
  (_pull_request_base, _RECHECK_REASON) plus adjudication.py, approval_gates.py, loop_runtime.py, loop_state.py,
  records.py and two test helpers, and loop.py as a caller; 0919 v1 (a835388) names
  scripts/check_no_harness_references.py (vars(checker)['scan_text']) plus 5 caller files; 0910 (c9cad497a) refuses
  loop_iteration.py, loop.py, loop_state.py and docs/review_consensus.md as held-out files, names loop_iteration.py and
  loop.py as callers of _build_iteration_action_record and 31 other caller files, and warns on
  loop_iteration.py/loop_state.py as excluded neighbours. Tests: tests/test_launch_readiness_prototype.py and
  tests/test_launch_readiness.py. Drafter instructions in .agents/coordination.md and holon_flow SKILL.md. Open: the HAC
  side, porting the check into holon intent-check (the engine's intent validation) with bean 0887.
- 2026-12-10T13:13:19Z: HAC part drafted, not launched: intent todo/intent-0884-hac-intent-check-reach.json (slug
  hac-intent-check-reach) adds holon intent-check --prototype <diff> --base <commit>, refusing (exit 2) on private
  names, type-checker workarounds and out-of-scope callers of changed helpers, waived by an assumption naming the full
  path; 7 files (5 new intent_prototype_*.py modules, cli/commands/intent_check.py,
  tests/test_intent_prototype_reach.py), about 720 lines. The held-out-file refusal stays in the harness gate (excluded
  in the coverage file). Prototype todo/prototype-hac-intent-check-reach.patch: full suite 14962 passed on 8dca346e,
  lint clean; replays at e66753a8 (calibration_follow_up.py, flow/github/pr.py) and b493beac (delta_review.py and 7
  more) refuse as the harness gate does. launch_readiness --bean 0884 exit 0, no overlap, no refusal. Bean 0887 port
  inventory can list this check as ported once it merges.
- 2026-12-10T15:56:47Z: PR #788, head 1cb2eeb, approved (3 of 3 reviewers, iteration 4), calibrated
  (plans/I-1796908640-hac-intent-check-reach/P-1796908848-CLA-CO5.5_calibration.md), CI green, MERGEABLE/CLEAN, model
  claude-opus-5-5 via claude-agent
- 2026-12-10T23:14:50Z: Post-merge (2026-12-10): PR #788 (719dcc23 on main) delivered the intent reach check with
  test_intent_prototype_reach.py. Still open: verify the 0871 slice 1 replay through launch_readiness naming
  calibration_follow_up.py, the 0901 and 0919 prototype replays, and the running-flow overlap refusal (0910 case)
  against main before closing.

## Acceptance

- Replaying the `0871` slice 1 intent at its base commit makes `launch_readiness` exit non-zero and name
  `calibration_follow_up.py`.
- An intent whose assumptions name each outside caller with a reason passes.
- The check runs in the existing `launch_readiness` entry point, and its tests run under `uv run pytest`.
- The same check reads the prototype patch: replaying the 0901 v1 prototype (`delta_review._pull_request_base`) and the
  0919 v1 prototype (`vars(checker)["scan_text"]`) at their base commits exits non-zero and names `delta_review.py` and
  `scripts/check_no_harness_references.py`.
- An intent whose scope notes leave a file out because a running flow or open PR holds it is refused with that flow
  named (the 0910 case), unless the intent waits for it.

## Resolution

Harness part on the harness branch (`c2b47a0`, extended by `f5b1f87`) and HAC port PR #788 (`719dcc230`, merged
2026-12-10T23:04:59Z). Verified 2026-12-10 by replaying with
`.agents/scripts/launch_readiness.py --intent --prototype --base`:

- 0871 slice 1 at `e66753a8`: exit 1, "Refused (prototype callers): ...calibration_follow_up.py ... open_or_update" (and
  `flow/github/pr.py`).
- 0901 v1 at `b493beac`: exit 1, refuses `flow/review/delta_review.py` for `delta_review._pull_request_base` and
  `_RECHECK_REASON`.
- 0919 v1 at `a835388` (Coherence): exit 1, refuses `scripts/check_no_harness_references.py` for the `vars(...)` dodge.
- 0910 at `c9cad497a`: exit 1, "Refused (prototype held-out file)" for `loop_iteration.py`, `loop.py`, `loop_state.py`,
  `docs/review_consensus.md`; the holder flow has since finished, so the live replay prints "no current holder found",
  and holder naming is pinned by
  `test_cf_0910_a_file_left_out_because_a_flow_holds_it_is_refused_with_the_holder_named`.
- Assumption waiver: `test_callers_named_in_an_assumption_pass`; the check runs inside `launch_readiness`;
  `uv run pytest tests/test_launch_readiness_prototype.py tests/test_launch_readiness.py`: 70 passed.
