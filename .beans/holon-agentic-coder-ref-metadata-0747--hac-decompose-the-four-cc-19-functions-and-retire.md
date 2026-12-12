---
# holon-agentic-coder-ref-metadata-0747
title: "HAC: decompose the four CC 19 functions and retire complexity noqa escapes (25)"
status: in-progress
type: task
priority: normal
tags:
  - self-improvement
  - hac
  - complexity
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-10T04:38:29Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

HAC@9935ff189: four functions at CC **19**: `flow/review/loop_finalize.py` `_finalize_loop` (245),
`knowledge/records.py` `reconcile_records` (108), `redaction.py` `trusted_url_authority` (122), `scaffold.py`
`_update_gitignore` (534); next `flow/stages/calibrate.py` `_calibrate_execution_branch` CC 18. Max nesting 6. **25**
`# noqa` comments in non-test code. Complexity stays at 9.2 (bar CC <= 15, nesting <= 4, no complexity escapes).

- 2026-12-05T14:20:18Z: in-progress: slice 1 flow hac-cc19-decompose-s1 (reconcile_records, trusted_url_authority,
  _finalize_loop + complexity-gate ratchet) launched on claude-agent/opus; scaffold.py _update_gitignore deferred (open
  PR #600 holds scaffold.py), calibrate.py _calibrate_execution_branch deferred (stage5-merged-pr-finish flow holds it);
  CC 16-18 functions, nesting and PLR0913 escapes are later slices.
- 2026-12-05T15:10:04Z: slice 1 PR #610 (hac-cc19-decompose-s1) approved 3/3 at review iteration 1 (0/0/0, no nits) and
  calibrated (EV predicted 40.7, actual 51.46); MERGEABLE/CLEAN, CI green; awaiting maintainer merge. Remaining:
  scaffold.py _update_gitignore (after PR #600), calibrate.py _calibrate_execution_branch (after
  stage5-merged-pr-finish), CC 16-18 functions, nesting > 4, PLR0913/PLR0915 escapes.
- 2026-12-05T15:15:33Z: slice 2 flow hac-cc16-18-nesting-s2 launched on claude-agent/opus (base origin/main aac09d5
  after #608/#610 merged): CC 16-19 functions in 19 src functions incl. _update_gitignore and
  _calibrate_execution_branch, 8 nesting>4 functions, plus a function-level CC<=15/nesting<=4 ratchet in
  tests/test_complexity_gate.py (frozen allowlist: agent_runner.py _clear_dir_contents, resolve_credentials and turns.py
  _drain_readers, held by flow hac-claude-runner-token-usage). Root scripts/ (measure_ci_head_durations.py CC 17-18 and
  6 nesting>4 functions) is slice 3.
- 2026-12-05T15:19:33Z: slice 1 PR #610 merged 2026-12-05T15:11:29Z (aac09d5f, MAIN GREEN, sweep with #608; no BATCH
  READY row, batch check aborted on merge); slice 2 running; scaffold.py _update_gitignore, calibrate.py
  _calibrate_execution_branch, CC 16-18, nesting and PLR escapes remain.
- 2026-12-06T13:44:43Z: parked 2026-12-06: blocked by red HAC main aac09d5f (test_calibrate_full_stage5.py 14-day TTL
  failure, repair bean 0778); resume from checkpoint on antigravity-agent/gemini-4-neon once 0778 merges and HAC main is
  green.
- 2026-12-06T20:23:49Z: Unparked and resumed from checkpoint on antigravity-agent/gemini-4-neon after HAC PR #613 merged
  (MAIN GREEN at f0381695, holon/agent-antigravity rebuilt to f0381695).
- 2026-12-06T21:13:47Z: PR #615 ready for maintainer merge: head 54bf2185, consensus APPROVED on 45135c55, Stage 5
  calibrated (P-1796483932-CLA-CO5.5_calibration.md, EV predicted 35.48, actual 55.79, delta +20.31), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions.
- 2026-12-06T21:27:33Z: Post-merge: PR #615 (slice 2, head 54bf2185, Stage 5 calibrated) merged into main at 3ce07ecf.
  Remaining: slice 3 (agent_runner.py, turns.py, scripts/measure_ci_head_durations.py, and PLR escapes).
- 2026-12-07T01:25:03Z: Launched Slice 3 flow hac-cc15-nesting4-final (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main f8ac0a92; decomposes the last 3 frozen allowlisted functions
  (_clear_dir_contents + # noqa: C901, resolve_credentials, _drain_readers) to CC <= 15 and nesting <= 4.
- 2026-12-07T02:19:37Z: Post-merge PR #634 (5d7e1ec1, Slice 3 hac-cc15-nesting4-final, head cb340360, APPROVED on
  561585c2, Stage 5 calibrated P-1796606822-ANA-G4N_calibration.md, 18/18 CI green): decomposed
  agent_runner._clear_dir_contents (removed '# noqa: C901'), StandardAgentRunner.resolve_credentials, and
  turns._drain_readers, emptying ORIGINAL_FROZEN_FUNCTION_LIMITS in tests/test_complexity_gate.py with unit tests in
  test_agent_runner.py and test_turns.py. Remaining items: scripts/measure_ci_head_durations.py CC 18 /
  pre_commit_credentials CC 16 and PLR escapes.
- 2026-12-07T03:50:49Z: Launched Slice 4 flow hac-scripts-cc15-nesting4 (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main d3206da2 to decompose flatten_paged_items, fetch_pr_commits, render_summary in
  scripts/measure_ci_head_durations.py and check_file_credentials in scripts/pre_commit_credentials.py to CC <= 15 and
  nesting <= 4.
- 2026-12-07T07:03:41Z: Post-merge PR #639 (Slice 4 hac-scripts-cc15-nesting4, merged 48ecba05, head 2de1ca6b, APPROVED
  on f6a87dc7, Stage 5 calibrated plans/I-1796615526-hac-scripts-cc15-nesting4/P-1796615936-ANA-G4N_calibration.md,
  18/18 CI green): decomposed flatten_paged_items, fetch_pr_commits, render_summary, and _parse_flow_log_file in
  scripts/measure_ci_head_durations.py and check_file_credentials in scripts/pre_commit_credentials.py to CC <= 15 and
  nesting <= 4 with AST complexity assertions in test_measure_ci_head_durations.py and test_pre_commit_check.py (AC1
  checked off). Remaining: AC2 complexity # noqa retirement & shrink-only guard (21 PLR0913 + 1 PLR0915 escapes in
  test_complexity_gate.py).
- 2026-12-07T07:28:22Z: Fifth-merge audit (2026-12-07T07-21-49Z): PR #639 dropped HAC max_cc 18 -> 15, yet max_nesting
  remains 6 because 4 scripts/*.py files still exceed nesting 4 (scripts/macos_relevance_rules.py nesting 6,
  check_no_harness_references.py 5, pre_commit_spelling.py 5, self_explaining_diff.py 5) and
  tests/test_complexity_gate.py only scans apps/sandbox-executor/src; reopened AC1.
- 2026-12-07T13:15:15Z: Launched Slice 5a flow hac-scripts-nesting4-s5 (subagent 6c10ae9a-2cdb-4ba6-b0b4-830c92f6a8f3)
  on 9d933e61d: decomposes nesting > 4 functions in macos_relevance_rules.py, pre_commit_spelling.py, and
  self_explaining_diff.py.
- 2026-12-07T15:54:58Z: PR #672 (Slice 5a) un-drafted and resumed from checkpoint on MAIN GREEN e5ee26ef (subagent
  6c10ae9a-2cdb-4ba6-b0b4-830c92f6a8f3).
- 2026-12-07T16:27:50Z: PR #672 (Slice 5a, 6c10ae9a, head caf15cfd) APPROVED 3/3, 18/18 CI green, calibrated EV
  63.04/65.32, certified in BATCH READY: #668 #670 #671 #672 #673 on e5ee26ef; awaiting human merge.
- 2026-12-07T20:49:29Z: PR #672 (caf15cfd) re-certified in BATCH READY: #664 #672 on origin/main 38b54c43 and posted
  Hold cleared — Ready for merge comment.
- 2026-12-08T02:37:37Z: Slice 5a merged via PR #672 (merge 0d691825); pr_readiness verified OK, remaining scope
  check_no_harness_references.py nesting 6 + noqa=22.
- 2026-12-08T10:11:07Z: parked: slice 5b (slug hac-complexity-final-s5b) not launched. Re-measured HAC origin/main
  f238db02 with the gate's own AST metrics: the only function above CC 15 / nesting 4 in src (4020 functions) or
  scripts/_.py (523 functions) is scripts/check_no_harness_references.py added_lines (CC 8, nesting 5); complexity noqa
  = 22 (21 PLR0913 + 1 PLR0915, all in src, none in scripts). Split: slice 5b = decompose added_lines + extend the
  function-level ratchet and noqa scan to scripts/_.py + make the noqa baseline strictly shrink-only (fails on a stale
  baseline too); slice 6 = retire/justify the 22 PLR0913/PLR0915 escapes (signature refactors across review_ensemble.py,
  turns.py, flow/review/loop.py and 13 more modules; too large for one flow). Blocked: launch_readiness exit 1, both 5b
  targets (tests/test_complexity_gate.py, scripts/check_no_harness_references.py) are whole-tree ratchet paths in
  holon-config/hygiene/whole_tree_ratchets.json, so pre-flight and Stage 3 admission refuse while any open PR or flow
  worktree touches src/, tests/ or scripts/ (now: PR #681 / flow hac-ci-startup-failure-detect, resumed 2026-12-08).
  Intent ready at todo/intent-0747-hac-complexity-final-s5b.json with todo/intent-coverage-0747.json (intent-check: no
  missing companions). Launch solo once no open HAC PR or flow-* worktree touches those roots: run_holon_flow.py
  <intent> --bean 0747 --agent antigravity-agent --model gemini-4-neon --no-wait-on-overlap.
- 2026-12-08T22:59:37Z: Slice 5b unparked: intent hac-complexity-final-s5b re-validated on HAC main bc9eec7d (gate
  metrics over 452 src files / 4071 functions and 48 scripts files / 524 functions: only added_lines CC 8 nesting 5;
  noqa 22/22, snapshot equal, 0 in scripts; intent-check no missing companions; launch_readiness exit 0; main CI green
  after rerun of run 48173152937). Intent corrected: counts and sha, stale docs numbers (187/91) made a required fix,
  four files exactly and no new file, assert_complexity_baseline may become strict. Launching solo on
  claude-agent/claude-fable-5-2.
- 2026-12-09T00:20:44Z: Slice 5b PR #694 (hac-complexity-final-s5b, claude-agent/claude-fable-5-2, base bc9eec7d) ready
  for maintainer merge: head 67fa2ff6, consensus APPROVED 3/3 at iteration 1 (0/0/0) on 44df84d5, Stage 5 calibrated
  (plans/I-1796770796-hac-complexity-final-s5b/P-1796770828-CLA-CF5.2_calibration.md, EV predicted 69.86, actual 65.83,
  delta -4.03), 18/18 CI green, MERGEABLE/CLEAN, four scope files changed, no docstring or non-# why comment added.
  Delivers: added_lines decomposed, CC/nesting ratchet and noqa scan extended to top-level scripts, noqa baseline
  strictly shrink-only. Bean stays in-progress: slice 6 (retire the 22 PLR0913/PLR0915 escapes, solo) remains.
- 2026-12-09T00:48:36Z: Slice 5b merged by the maintainer as HAC PR #694 (main `8a937b51`, merged 2026-12-09T00:43:36Z
  per GitHub); pr_readiness --record: head `67fa2ff6`, consensus/calibration/pipeline ok; main CI on `8a937b51` MAIN
  GREEN; images rebuilt and stamped `8a937b51`; flow worktree and branches pruned. Bean stays in-progress: slice 6
  (retire the 22 PLR0913/PLR0915 escapes, solo ratchet flow) remains and is deliberately held until the queued HAC flows
  have drained.
- 2026-12-10T02:12:05Z: Intent drafted: todo/intent-0747-hac-test-tree-complexity-noqa.json (slug
  hac-test-tree-complexity-noqa), coverage todo/intent-coverage-0747-hac-test-tree-complexity-noqa.json, prototype
  todo/prototype-hac-test-tree-complexity-noqa.patch. Finding: the 22 src PLR0913/PLR0915 escapes cannot be retired
  without editing tests/test_complexity_gate.py (whole-tree ratchet path; assert_complexity_baseline and the identity
  snapshot fail on any removal, and ruff RUF100 rejects a kept unused noqa), and AC1 decomposition is done (PR #694), so
  this slice retires all 14 complexity noqa rule codes on 13 def lines in the test tree (not gated today) and adds a
  zero guard tests/test_test_tree_complexity_noqa.py. 13 files, all under apps/sandbox-executor/tests:
  cli/test_env_files_and_redaction.py, executor_fixtures.py, flow/github/test_pr.py, flow/helpers.py, gh_write_guard.py,
  review_fakes.py, test_executor_outcome.py, test_launcher_coherence.py, test_makefile.py,
  test_malformed_config_never_crashes.py, test_planner.py, test_turn_supervisor.py, test_test_tree_complexity_noqa.py
  (new); no src change. Remaining: the 22 src escapes need a solo ratchet flow that also lowers the baseline in
  test_complexity_gate.py. Base e6b27ce4e2d1e05ff18248439eecdd5198aff7ab. Full suite on prototype: 14826 passed, 11
  skipped, 9 failed under load average 30-90 (wall-clock stage-budget/child-suite timeouts only); the 9 rerun on the
  prototype: 9 passed (recorded 14835/0). Lint pass (shallow wrappers 257/310 as on main, mypy clean). launch_readiness:
  exit 0, no Refused line, No overlap for 13 files. holon intent-check: Missing none (30 advisory src companions,
  imports only). Callers checked with rg for every changed helper (listed in intent A2). Not launched.
- 2026-12-10T03:35:13Z: PR #751 head a9ba12cb approved (review loop consensus 3/3, zero findings), calibrated
  (plans/I-1796870669-hac-test-tree-complexity-noqa/P-1796870765-CLA-CO5.5_calibration.md, in PR diff), model
  claude-opus-5-5 on claude-agent
- 2026-12-10T04:38:29Z: #751 merged: all 14 test-tree complexity noqa escapes removed, guard test keeps tests/ at zero;
  22 src escapes remain (need a solo ratchet slice for tests/test_complexity_gate.py)

## Acceptance

- [ ] No HAC function above CC 15 or nesting 4; no behaviour change. (Verified across `src/` in PR #634 `5d7e1ec1` and
      two `scripts/` files in PR #639 `48ecba05`, leaving `max_cc=15`; reopened because 4 `scripts/*.py` files still
      exceed nesting 4 at `7984828a`: `scripts/macos_relevance_rules.py` nesting 6,
      `scripts/check_no_harness_references.py` nesting 5, `scripts/pre_commit_spelling.py` nesting 5,
      `scripts/self_explaining_diff.py` nesting 5, and `tests/test_complexity_gate.py` only scans `src/`, not
      `scripts/`.)
- [ ] Every remaining `# noqa` names a rule other than complexity and is justified; a shrink-only count guards it. (22
      complexity escapes remain: 21 `PLR0913` + 1 `PLR0915` in `test_complexity_gate.py`.)

## Gain and cost

Moves HAC Complexity to about 9.5. Two or three small flows.

## Resolution
