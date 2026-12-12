---
# holon-agentic-coder-ref-metadata-0713
title: "HAC: inline or justify the 260 shallow wrapper functions (6.5%)"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-10T12:03:20Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`, `holon-agentic-coder@6e62edc5e`):
`shallow_wrappers=260` (6.5% of 4,020 functions), unchanged across the last three audits (baseline 266). No open bean
owns it; it is the largest remaining Aspect 2 (Modularity, 8.2) signal after `files_over_350=18` (0152/0684) and stale
budgets (0537).

- 2026-12-07T08:25:50Z: Launched Slice 3 flow hac-inline-shallow-wrappers-s3 (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main de54ca82: inlines 7 private single-call shallow wrappers in
  launcher/proxy_paths.py (+ sidecar_plan.py callers), flow/github/ci_policy.py, and ledger/order.py (intent
  todo/intent-0713-hac-inline-shallow-wrappers-s3.json, coverage todo/intent-coverage-0713.json).
- 2026-12-07T09:03:48Z: Launched Slice 4 (todo/intent-0713-hac-inline-shallow-wrappers-s4.json) inlining 6 private
  intra-module shallow wrappers (resolver_test_failure, carried_findings, fixed_run_failures, merged_head_routing) under
  gemini-4-neon.
- 2026-12-07T09:40:53Z: PR #650 (Slice 3, hac-inline-shallow-wrappers-s3) completed all 5 stages (APPROVED, 18/18 CI
  green, calibrated EV 50.15/44.94 delta -5.21, pr_readiness READY); launched Slice 5
  (todo/intent-0713-hac-inline-shallow-wrappers-s5.json) inlining 6 private intra-module wrappers under gemini-4-neon.
- 2026-12-07T09:46:13Z: Launched Slice 6 (todo/intent-0713-hac-inline-shallow-wrappers-s6.json) inlining 6 private
  intra-module shallow wrappers (agent_output_block, planner, ci_noise_rerun, head_test_evidence, target_sync_merge,
  sidecar) under gemini-4-neon.
- 2026-12-07T10:27:01Z: Post-merge PR #650 (Slice 3 hac-inline-shallow-wrappers-s3, merged
  059a6a8ea3abb53b1b10c601f50e92976ada7a30, head 3d5132f10177eb052b99688ea5c4eb0502032c61, APPROVED on 0075d2f3, Stage 5
  calibrated plans/I-1796632043-hac-inline-shallow-wrappers-s3/P-1796632080-ANA-G4N_calibration.md, 18/18 CI SUCCESS,
  MAIN GREEN on 98aa0409): inlined 7 private single-call shallow wrappers. Remaining: Slices 4, 5, and 6 remain active.
- 2026-12-07T10:30:55Z: PR #653 (Slice 4, hac-inline-shallow-wrappers-s4) completed all 5 stages (APPROVED 3/3 on
  eddd9a25, 18/18 CI green, calibrated EV 58.23/52.51 delta -5.72, pr_readiness READY); resumed Slice 5 (c8e4b484),
  relaunched Slice 6 (604d6c7a), and launched Slice 7 (todo/intent-0713-hac-inline-shallow-wrappers-s7.json, 4a85247a)
  on green 98aa0409.
- 2026-12-07T10:35:35Z: Launched Slice 8 (todo/intent-0713-hac-inline-shallow-wrappers-s8.json) inlining 6 private
  intra-module shallow wrappers (held_out_flow, held_out_planning, admission_lock, runners/claude, runners/pi) under
  gemini-4-neon on green 98aa0409.
- 2026-12-07T10:49:43Z: Post-merge PR #653 Slice 4 (merge fa2620e3e4a78f3fae5799ad15e7e99afe3160e4, head
  bdb2a6728e8021eba9bee6e852325b900974ebd3, APPROVED on eddd9a25, 18/18 CI SUCCESS, MAIN GREEN on 76dcaa48, calibrated
  EV 58.23 / 52.51 delta -5.72): private single-call shallow wrappers inlined across
  entrypoint/resolver_test_failure.py, flow/review/carried_findings.py, flow/review/fixed_run_failures.py, and
  flow/review/merged_head_routing.py; Slices 5-8 remain active.
- 2026-12-07T11:11:51Z: PR #657 (Slice 6, head b4a13268, APPROVED on c2746028, 18/18 CI SUCCESS, calibrated EV 49.72 /
  44.22 delta -5.50) verified READY and combined green (#657 #659 on 76dcaa48); awaiting maintainer merge.
- 2026-12-07T11:32:41Z: Post-merge: HAC PR #656 (Slice 5, merge a38c8fa3, head 727a120c, APPROVED a2fa7683, EV
  53.36/46.17), PR #657 (Slice 6, merge 50b55496, head b4a13268, APPROVED c2746028, EV 49.72/44.22), and PR #660 (Slice
  8, merge e7fbb107, head b40d83b3, APPROVED d2272309, EV 46.99/40.50) all merged cleanly (MAIN GREEN on 1e6aa04b). Bean
  stays in-progress: Slice 7 (PR #658) remains open and remaining shallow wrappers are still pending.
- 2026-12-07T11:49:25Z: Post-merge: HAC PR #658 (Slice 7, merge 9d933e61d, head 040b00b6, APPROVED on 43c7d49a, 18 CI
  checks, MAIN GREEN on 9d933e61d; calib: [] because #658 merged while Stage 5 was waiting on 040b00b6 CI) merged
  cleanly, inlining 6 private single-call shallow wrappers in _flow_context.py, local_tests.py, ref_names.py,
  antigravity.py, and submodule_gitfile.py. Remaining shallow wrappers are still pending.
- 2026-12-07T11:53:34Z: Launched Slice 9 (hac-inline-shallow-wrappers-s9, subagent 659628fe-ca43-4f00-8ecb-27bc6d2deb37)
  and Slice 10 (hac-inline-shallow-wrappers-s10, subagent 975c0bb4-c40c-46cd-9d79-a38019d7efa6) on 9d933e61d.
- 2026-12-07T12:31:08Z: PR #663 (Slice 9, hac-inline-shallow-wrappers-s9) READY for human merge: head 7528fbb0, APPROVED
  3/3 on 374427eb, 18/18 CI green, Stage 5 calibration included (EV 53.34 / 50.34, delta -3.00).
- 2026-12-07T13:15:15Z: PR #667 (Slice 10, hac-inline-shallow-wrappers-s10) completed all 5 stages (head 93172daf,
  APPROVED 3/3 on 6b3d92e0, 18/18 CI green, EV 45.88 / 43.79). Launched Slices 11-13 on 9d933e61d: s11
  (80ba4c4d-d37d-45fa-a6d3-11708fc0035d), s12 (57cf6dc3-6094-40c1-ae2b-ebd133c7751d), s13
  (1ab997e1-f8c9-41ae-bee9-457982f9c81d).
- 2026-12-07T15:50:03Z: Post-merge: PR #663 (Slice 9, merge 93fa1065, head 7528fbb0, APPROVED on 374427eb, 18/18 CI, EV
  53.34/50.34 delta -3.00) and PR #667 (Slice 10, merge e5ee26ef, head 93172daf, APPROVED on 6b3d92e0, 18/18 CI, EV
  45.88/43.79 delta -2.09) merged cleanly on MAIN GREEN e5ee26ef; Slices 11-13 remain active.
- 2026-12-07T15:54:58Z: PR #670 (Slice 12, hac-inline-shallow-wrappers-s12) READY for human merge: head 1a37df9a,
  APPROVED 3/3, 18/18 CI green, Stage 5 calibrated (EV 25.17 / 18.52, delta -6.65).
- 2026-12-07T16:27:50Z: Slices 11 (PR #673, 80ba4c4d, EV 37.78/33.78), 12 (PR #670, 57cf6dc3, EV 25.17/18.52), and 13
  (PR #671, 1ab997e1, EV 37.02/32.64) all APPROVED 3/3, 18/18 CI green, calibrated, and certified in BATCH READY: #668
  #670 #671 #672 #673 on e5ee26ef; awaiting human merge.
- 2026-12-07T20:34:35Z: Post-merge: PR #670 (s12, merge 75341dff, head 1a37df9a), PR #671 (s13, merge 76aac2ee, head
  8471bc31), and PR #673 (s11, merge b0ece79a, head 322a1d6c) all merged cleanly (READY, 18/18 CI SUCCESS, Stage 5
  calibrated); keeps in-progress toward <3% shallow-wrapper target.
- 2026-12-08T11:09:22Z: Re-measured on HAC origin/main dc6692f9 in a throwaway detached worktree:
  scripts/check_shallow_wrappers.py 249/4552 (5.47%; 214/4029 under src/sandbox_executor), 33 private wrappers left
  outside the excluded areas and nearly all are multi-call, imported or test seams. Launching Slice 14
  hac-inline-shallow-wrappers-s14 (antigravity-agent/gemini-4-neon, --no-wait-on-overlap; intent
  todo/intent-0713-hac-inline-shallow-wrappers-s14.json): inlines 4 single-call wrappers (pass_at_1_ratio in
  benchmark/pass_at_1.py, PlanBudget.backfill in flow/stages/plan_decision.py, _TouchSetBullet.continued_by in
  flow/stages/plan_scope_guard.py, _is_ledger_path in entrypoint/partial_resume.py). holon intent-check: Missing none;
  proposed companions not added (no test or re-export references the removed names, whole-word search). launch_readiness
  exit 0 (no overlap); no ratchet path or module_budgets.json in scope; whole_tree_ratchets.json has list scan_roots and
  ratchet_paths; main CI green on dc6692f9.
- 2026-12-08T11:49:44Z: PR #688 (Slice 14, hac-inline-shallow-wrappers-s14) completed all 5 stages: head 35933343,
  APPROVED 3/3 at iteration 1 on 02642a7d (carried over by PR-own fingerprint), 18/18 CI green, MERGEABLE/CLEAN, Stage 5
  calibration plans/I-1796728187-hac-inline-shallow-wrappers-s14/P-1796728217-ANA-G4N_calibration.md in the PR diff (EV
  51.09 / 46.23, delta -4.86); diff has no docstrings and only the moved '# why:' comment. Awaiting maintainer merge.
  Remaining pool after this slice: 245 wrappers; the non-seam single-call ones outside live-flow areas are nearly
  exhausted, so the next slices need a justify-or-keep decision for public seams, registered callbacks and multi-call
  predicates (and the ratchet tightening needs a solo window because scripts/check_shallow_wrappers.py is a ratchet
  path).
- 2026-12-08T12:38:04Z: PR #688 (slice 14, flow hac-inline-shallow-wrappers-s14) merged into main as 4aa9dc52 (GitHub
  mergedAt 2026-12-08T12:24:26Z); pr_readiness --record: head 359333431967cedadc927b24da9bafb85e6b1c07, APPROVED on
  02642a7d, Stage 5 calibration present, 18/18 merge-time checks SUCCESS, no outstanding gates; push-to-main CI on
  4aa9dc52 MAIN GREEN; post_merge_prune PRUNED CLEAN. scripts/check_shallow_wrappers.py on main@4aa9dc52: 246/310
  wrappers across 4566 functions in 498 files (ratio 0.0539, ratchet 0.0765), still above the 3% target. Bean stays
  in-progress: the easy pool of private single-call wrappers outside live-flow areas is nearly exhausted, so the next
  step is a maintainer keep-or-justify decision on the remaining public seams, registered callbacks and multi-call
  predicates (and a solo window for tightening the ratchet, because scripts/check_shallow_wrappers.py is a ratchet
  path), not another inlining slice.
- 2026-12-08T12:45:12Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): slice 14 (#688) took a
  39.6 min flow (2,374.1 s) and 51.1 min from approval to merge to remove 4 of 249 wrappers (0.09 points of 5.47%). The
  <3% target needs about 108 more removals; at this rate that is 27 more flows, and the slice 14 note says the
  single-call pool is nearly exhausted. The remaining gap on aspect 2 therefore depends on the justify-or-keep decision
  for seams (a recorded allowlist that the ratchet script does not count), not on more inlining slices; suggest asking
  the maintainer for that decision before launching slice 15. The audit's AST metric reads 215 (4.8%), a different count
  (bean 0840).
- 2026-12-08T22:17:19Z: Fifth-merge audit (`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`): the audit's AST count
  of shallow wrappers on HAC rose `215 -> 217` (`4.8%`) between `origin/main@4aa9dc527` and `bc9eec7d` (merges
  `#689`-`#693`, `+27` functions); no inlining slice ran in the window. The target's own script count was not
  re-measured (bean `0840`).
- 2026-12-10T00:24:41Z: Drafted Slice 15 intent todo/intent-0713-hac-inline-shallow-wrappers-s15.json (coverage
  todo/intent-coverage-0713-hac-inline-shallow-wrappers-s15.json, prototype
  todo/prototype-hac-inline-shallow-wrappers-s15.patch), slug hac-inline-shallow-wrappers-s15, 3 files:
  flow/review_resume_salvage.py, plan_paths.py, flow/calibrate_stale_warning.py. Inlines 4 single-call, single-call-site
  wrappers (_is_renamed_by_touch_set_matcher, _is_untracked_directory, _is_under_plans, WarningSeams.lister_for);
  shallow wrappers 256 -> 252/310 (ratio 0.0536). Base a291d30a4c884d5e1faa4b7a617ddcd0436dcadf; full suite 14822
  passed, 10 skipped, 0 failed; uv run task lint exit 0. Callers checked with git grep -w: each removed name has one
  call site in its own module and no other reference; holon intent-check Missing none (companions unaffected).
  launch_readiness: No overlap for 3 file(s); coverage_refusal None. Remaining: about 4 more single-call candidates
  exist only in files owned by other flows (ci_head_reruns.py) or as multi-call/seam wrappers; the 3% target still needs
  the keep-or-justify decision. Not launched.
- 2026-12-10T00:34:14Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): HAC's own
  ratchet reads 257/4,713 (5.45%), up from 256 at 21:53Z. Per maintainer direction 2026-12-10, size the next slices as
  large increments: 257 to under 100 in one turn, then to 0, falling back to smaller slices only if a large one proves
  too hard.
- 2026-12-10T01:34:31Z: PR #741 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/741), head c19b5347a8
  (review approved on d1ef597b34), approved 3/3 consensus at review iteration 1 (posted as COMMENTED after the author
  self-approval 422), calibrated
  plans/I-1796862468-hac-inline-shallow-wrappers-s15/P-1796862502-CLA-CO5.5_calibration.md, model
  claude-agent/claude-opus-5-5, CI 19/19 pass, MERGEABLE/CLEAN
- 2026-12-10T02:52:00Z: Wave 1 drafted on HAC base 94b05dce (checker 257/310). The 10 parallel slices are disjoint
  (checked patch against patch) and each passed launch_readiness --bean 0713 (exit 0, No overlap). Each intent is
  todo/intent-0713-<slug>.json with its coverage file, and the patches are in the session scratchpad. | Slice | Files |
  Change in count | Full suite passed | Kept | | --- | --- | --- | --- | --- | | flow-core | 13 | -8 | 14824 |
  partial_head._execution_id, check_token_scopes | | runtime-config | 18 | -8 | 14824 | store_name, store_command,
  legacy_token_file_path | | runners-plan | 13 | -8 | 14826 | none | | cli-agents | 16 | -6 | 14824 | target_branch,
  is_default_branch_worktree, default_model_for, _run_git_cmd | | root-misc | 19 | -11 | 14826 | with_commit,
  _run_id_of, 3 BaseCiSeams defaults, classify, review_report_dispositions._cell | | flow-review | 11 | -12 | 14824 |
  needs_ci_registration, DeltaRepo.diff/changed_paths | | scripts | 18 | -20 | 14824 | seconds_between, job_key,
  ceiling_for, changed_paths, comment_body, 4 comment finders, github_fetcher, with_reason, printable | | sync-failures
  | 11 | -8 | 14824 | failing_ids_from_output, _can_sync_worktree | | ledger-planner | 17 | -8 | 14824 | pending_dir_for
  | | calibration | 19 | -13 | 14824 | 3 metrics to_dict, is_delivered_record | The parallel slices remove 103; with s15
  that is 107, so the count lands near 150. hac-shallow-w1-flow-exports (43 files, -15, 14809 passed) is prototyped but
  on hold until the maintainer approves changing flow/lazy_exports.json. Next steps, each designed only, with no
  prototype until its blockers merge: - Blocked-files slices: - After hac-s5-ci-queue-not-budget: ci_final_head_rerun
  _bookkeeping_only, _code_unchanged and _timing_gate_only, plus ci_reverify._failed_details. - After
  hac-s4-ci-line-at-verdict: parse_numstat, undisposed_finding_ids and returned_verdict_count. - After
  hac-unchanged-diff-recheck: DeltaRepo.merge_commits and review_generation. - After PR 739: ledger_commit
  _set_ledger_commit_suppressed and _is_review_push_batching, plus fragments.is_ledger_commit_path. - After s15:
  calibrate_stale_warning poster_for/editor_for and plan_paths is_plan_segment/_is_safe_intent_path. - After the
  0793/0424 flow: _any_reviewer_objects. - After both pr-draft-v2 and s5-ci-queue: resolve_review_ci_wait_seconds. -
  Total about -18. - Solo ratchet slice, run last: - flow/pipeline.py before_stage, _skipped_by_flag,
  _run_child_pipeline and format_minutes. - runner_spec_for (its test, test_no_init_logic.py, is a ratchet path). -
  module_budget_config limit_for/is_excluded. - check_self_explaining spans_any_line/is_docstring. - Lower
  DEFAULT_MAX_WRAPPER_COUNT/RATIO to the measured count. - About -10. - Without lazy_exports.json changes wave 1 ends
  near 122. Getting under 100 needs flow-exports A (-15) and a part B covering about 25 of the remaining 40 exported
  flow wrappers (plan_metrics, parse_metrics, _fetch_branch_prefix_error, _append_ledger_row, pending_check_names,
  review_policy x3, check_log_text, host_git, root_intent, answered_by_id, fingerprints_match,
  _has_conflict_marker_lines, mergeability_policy x2, bare_detail, not_pushed_record, next_poll_interval,
  skipped_record, resolve_scoped x2, standalone_context, at_flow_start, _sub_intent_depth_error, among others). With
  both it ends near 82. Wave 2 (about 82 to 0) holds the wrappers judged not removable without hurting readability or a
  seam: - Multi-caller named helpers: normalise_agent_id, utc_now_z, utc_now, base_branch_name, load_checkpoint,
  _read_ledger_rows, short_sha, run_gh, run_execute_stage, at_stage_boundary, pr_head_sha, push_branch,
  find_github_token, _run_gh, _get_repo, sample_reference, RunLockHolder.to_json, plus the kept helpers listed in the
  table. - Protocol and framework hooks: GitHubAdapter ci_checks, mergeability, post_review, post_comment, rerun_failed
  and rerun_run (Forge protocol); pr_lifecycle_view, pr_mark_draft and pr_post_comment; AgentRunner build_command x2;
  StageTimer.now/summary; flow **dir**; ReviewTargetError.**init**; doctor run. - Closures and stage helpers:
  Intent/Plan/ExecuteStage fail; the nested warn x3, probe, dispatch, verdict and _run closures; save_checkpoint;
  approved. Reaching 0 honestly needs one maintainer decision: either narrow the checker to true pass-throughs
  (arguments are only the parameters or constants), or give each group real structure (a stage-failure base, finder
  records, a fragment-path value object, a stream_json attribute instead of the build_command override). Gaming the
  checker with lambdas, @property or partial is ruled out.
- 2026-12-10T03:11:35Z: PR #743 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/743), head
  b50973d17d24696e3b8ae7d8e88f018e7a28be2e, review consensus APPROVED, calibrated
  (plans/I-1796869155-hac-shallow-w1-runtime-config/P-1796869234-CLA-CO5.5_calibration.md, EV 33.53 predicted / 32.93
  actual), model claude-agent/claude-opus-5-5, CI 19/19 pass, MERGEABLE/CLEAN
- 2026-12-10T03:17:52Z: PR #745 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/745), head
  0fb2d060bd02b4fc257650c9a66cf7fd5b80d5c9, approved (review loop consensus 3/3, 0/0/0), calibrated
  (plans/I-1796868818-hac-shallow-w1-flow-core/P-1796868912-CLA-CO5.5_calibration.md, execution head 9d0f4cdef77f),
  model claude-opus-5-5, final head CI success, MERGEABLE/CLEAN; slice hac-shallow-w1-flow-core
- 2026-12-10T03:23:20Z: #741 merged (s15, 256 to 252)
- 2026-12-10T03:23:48Z: PR #748 head bad72692 (approved 3/3 on 1f573c7a; only ledger and calibration commits after
  approval; CI green on final head), approved, calibrated
  plans/I-1796869382-hac-shallow-w1-runners-plan/P-1796869420-CLA-CO5.5_calibration.md, model claude-opus-5-5
- 2026-12-10T03:28:22Z: PR #749 (hac-shallow-w1-root-misc, wave 1 root misc slice) head fe6e2230fa3c; approved (review
  consensus 3/3 APPROVED, 0 critical/important/nit); calibrated
  (plans/I-1796869577-hac-shallow-w1-root-misc/P-1796869680-CLA-CO5.5_calibration.md, ΔEV -0.77); model
  claude-agent/claude-opus-5-5; MERGEABLE/CLEAN, 18/18 CI SUCCESS
- 2026-12-10T03:45:13Z: Maintainer decision 2026-12-10: the shallow-wrapper cut may edit flow/lazy_exports.json
  (regenerated via the export-map tool, one slice holding it at a time). Wave 2 does both: restructure the remaining
  groups where it improves the design (stage-failure base, finder table, ledger-path object, runner attribute) and
  tighten the checker to count only true pass-throughs.
- 2026-12-10T03:47:00Z: Maintainer decisions recorded 2026-12-10. (1) The wrapper cut may change flow/lazy_exports.json.
  It must be regenerated with `uv run python -m sandbox_executor.flow_export_map --write`, and only one flow may hold
  the file at a time. (2) Wave 2 does both: restructure the groups where the design clearly improves, then tighten the
  checker to true pass-throughs in a final solo slice. Flow-exports part B (designed; prototype once its blockers merge;
  holds lazy_exports.json after flow-exports A merges): - B1, 15 names. It waits on flow-exports A plus these wave 1
  slices: - answered_by_id: flow-core (intent_questions) - fingerprints_match: flow-core (calibrate_staleness) -
  _fetch_branch_prefix_error: flow-core (stages/execute) - pending_check_names: sync-failures (fixed_run_failures) -
  check_log_text: sync-failures (stage5_test_failure) - host_git: sync-failures (base_files) - _append_ledger_row:
  sync-failures (plan_refresh, test_admission) - review_policy is_self_approval_rejection, comment_posted_output,
  comment_failed_output: flow-review (review_post) - root_intent: root-misc (admission_order) -
  _has_conflict_marker_lines: ledger-planner (ledger/**init**, reconcile) - plan_metrics: calibration and ledger-planner
  (calibration_predicted, planner_helpers) - parse_metrics: calibration and ledger-planner (planner, planner_helpers,
  test_planner_helpers), and remove it from EXTRA_EXPORTS - run_gh: cli-agents, flow-review and sync-failures
  (review_loop, merge, test_admission). It has 20 callers, so drop it if it is only a factory call. - B2, 12 names,
  after the running flows that hold their files: - bare_detail, not_pushed_record, next_poll_interval, skipped_record:
  hac-s5-ci-queue-not-budget - mergeability_policy not_a_repository_result and local_error_result, standalone_context,
  adapter pr_lifecycle_view, pr_mark_draft, pr_post_comment: hac-pr-draft-until-calibrated-v2 - delta_review_limits
  resolve_scoped_review_max_lines and resolve_scoped_review_context_bytes: hac-unchanged-diff-recheck - Expected: about
  -25 under the current rule. Refined checker measurement: a scratch predicate run on HAC main c44abf49 (current rule:
  253 wrappers). - A function counts as a true pass-through when its single statement returns, awaits or evaluates
  exactly one call. The callee must be a plain name or attribute chain. Every argument must be a parameter, an attribute
  of a parameter (for example self.x), a constant or UPPER_CASE module constant, or a *args/**kwargs forward. - Under
  that rule the count is 61. About 29 of those are removed by the wave 1 slices and flow-exports A, and about 15 more by
  part B, the blocked-files slices and the solo ratchet slice. That leaves about 17 for wave 2: AgentRunner and
  AntigravityAgentRunner build_command, pass_at_1.utc_now, StageTimer.now, the actual, deltas and predicted to_dict,
  doctor run, load_checkpoint, pipeline save_checkpoint, IntentStage.fail, PlanStage.fail, ExecuteStage._fail,
  check_token_scopes, github_token._run_gh, review_report_dispositions._cell and ci_durations_collect.job_key. Wave 2
  slice plan (designed; prototype after wave 1 merges, one full suite at a time): - W2-stage-failure: IntentStage.fail,
  PlanStage.fail and ExecuteStage._fail become one StageAttempt base (stage, context, start_time). It owns the body of
  dispatch._stage_failure as its fail method, so no stage repeats the forwarding. check_token_scopes folds into a named
  preflight step list the base runs. Touches lazy_exports.json (dispatch exports _stage_failure), so it is a lazy
  holder. - W2-runner-stream-json: AgentRunner gets a stream_json class attribute (True on AntigravityAgentRunner),
  compose_cmd reads it, and both build_command methods are deleted. Callers and tests call compose_cmd(model, prompt). -
  W2-calibration-serialisation: CalibrationReport.to_dict serialises its model fields with dataclasses.asdict, and
  EntropyFactors keeps its real to_dict. The to_dict methods on actual, deltas and predicted are deleted, along with
  scripts SelfExplainingCounts.to_dict, which goes in the ratchet slice. - W2-clock: utc_now, used by 13 admission and
  benchmark callers and patched by tests, becomes an injected now parameter (a Clock seam) on the admission and
  benchmark entry points. Inside StageTimer, StageTimer.now is replaced by direct self._clock() calls. -
  W2-checkpoint-store: load_checkpoint and pipeline save_checkpoint go through one CheckpointStore. Callers use
  FlowCheckpoint.load or store.save, and the 30 test call sites are retargeted. It touches pipeline.py and
  lazy_exports.json, so it runs solo-ish. - W2-cli-and-gh: the doctor run is registered directly as the subcommand
  handler. github_token._run_gh becomes a GhCli runner that also owns the decode and error mapping its callers repeat
  (approval_invalidation, ci_head_checks, fixed_run_failures, main_baseline_guard, mounts). The tests' monkeypatch path
  changes to the runner. - W2-tables: review_report_dispositions._cell and ci_durations._cell become one
  markdown_row(cells) renderer that escapes every cell. job_key folds into a DurationRow key builder. The four
  self_explaining_comments finders become a FINDERS table of CommentSyntax(extractor, heredocs) records with one
  findings_for(syntax, text). - W2-ledger-layout: pending_dir_for, the fragment path and the ledger-stem rules become
  one LedgerFragmentLayout value object. route, fragments and calibration_follow_up_ledger all ask it. - W2-checker
  (solo, last, ratchet file): scripts/check_shallow_wrappers.py counts only true pass-throughs as defined above, with
  unit tests for each argument kind. Its ceiling becomes the measured count, target 0. That needs every restructure
  above merged first. - Anything the restructures leave that is still a true pass-through is inlined or aliased in
  W2-checker's preceding slice. No lambdas, @property, partial or padding to dodge the checker.
- 2026-12-10T04:12:32Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): wave 1 cut the
  target ratchet from 253 to 218 of 4,678 functions (4.66%; audit AST 221 to 190). #743, #745, #748 and #749 have
  merged; #744, #752, #753 and #754 are open. The under-100 large increment is on track. #744 spent 6 review iterations,
  5 of them full re-reviews on an unchanged diff, plus one halt (beans 0409, 0901).
- 2026-12-10T04:19:55Z: #743 #745 #748 #749 merged (wave 1 runtime-config, flow-core, runners-plan, root-misc)
- 2026-12-10T04:19:58Z: PR #744 (Holon-Agentic-Coder/holon-agentic-coder), head
  f8362e545584028f426e32d9f05a8725f3ec225a, APPROVED (review loop iteration 6: 3/3 zero-finding reviewers on consensus),
  calibrated (plans/I-1796869490-hac-shallow-w1-cli-agents/P-1796869575-CLA-CO5.5_calibration.md, EV 33.53 predicted /
  32.98 actual), model claude-opus-5-5 via claude-agent, CI green on final head, MERGEABLE/CLEAN
- 2026-12-10T04:22:04Z: Blocked-a and exports-b2 prototyped on main d6a45866 (218): blocked-a -8 to 210 (14863 passed,
  lint 0; 8 files); exports-b2 -8 to 210 (14856 passed, lint 0; 22 files, regenerates lazy_exports.json). exports-b2
  shares ci_final_head.py and ci_reverify.py with blocked-a and lazy_exports.json, review_restart.py,
  test_flow_export_map.py with flow-exports, so it launches after both merge. Left for the ratchet slice: parse_numstat,
  _bookkeeping_only, _set_ledger_commit_suppressed, _is_review_push_batching, is_ledger_commit_path. Kept with reasons:
  resolve_review_ci_wait_seconds, is_plan_segment, next_poll_interval, pr_lifecycle_view.
- 2026-12-10T04:35:59Z: PR #753 head f37283e93952f30f726a1e95a131c2e951be71d1; review consensus approved (3 reviewers, 0
  critical/important/nit); calibrated
  (plans/I-1796873204-hac-shallow-w1-flow-review/P-1796873263-CLA-CO5.5_calibration.md, EV predicted 34.66 actual
  33.93); model claude-opus-5-5 via claude-agent; 18/18 CI SUCCESS; MERGEABLE/CLEAN
- 2026-12-10T04:43:47Z: PR #754, head 3308bed589964ec5f3d97d90e6d5ec7e4fc46ee5, review APPROVED 3/3 (approval carried
  over from 1b70bffd by PR-own fingerprint), final head CI success, calibrated (calibration
  plans/I-1796873400-hac-shallow-w1-sync-failures/P-1796873458-CLA-CO5.5_calibration.md, EV 38.48 predicted / 35.40
  actual), MERGEABLE/CLEAN, model claude-opus-5-5
- 2026-12-10T04:51:29Z: PR #752 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/752), head
  47a162d316b4f8261415ac851cce349b3cbfcd67, review approved (3 reviewers 0/0/0, consensus at iteration 2), calibrated
  (plans/I-1796872852-hac-shallow-w1-scripts/P-1796872914-CLA-CO5.5_calibration.md, calibrated branch
  E-1796873218-CLA-CO5.5/calibrated), model claude-opus-5-5, MERGEABLE/CLEAN, CI green on final head
- 2026-12-10T04:53:36Z: #753 merged (wave 1 flow-review)
- 2026-12-10T04:57:54Z: #744 merged (wave 1 cli-agents)
- 2026-12-10T04:57:55Z: PR #755 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/755), head
  5ad92f0582ceba92eb7d575fa3d87863b5985fa6; approved (review loop consensus); calibrated
  (plans/I-1796873469-hac-shallow-w1-ledger-planner/P-1796873528-CLA-CO5.5_calibration.md, EV predicted 28.20 actual
  25.28); model claude-agent/claude-opus-5-5; MERGEABLE/CLEAN, final head CI success
- 2026-12-10T05:35:57Z: PR #758 (I-1796876872-hac-shallow-w1-blocked-a), head 8611a3955eeff15af90f4aae3fce594d5ff44fc5,
  approved 3/3 (Review Loop consensus, iteration 1), calibrated
  (plans/I-1796876872-hac-shallow-w1-blocked-a/P-1796876931-CLA-CO5.5_calibration.md, EV predicted 34.23 / actual
  33.99), 18/18 CI green, MERGEABLE/CLEAN, not draft, model claude-opus-5-5 (claude-agent)
- 2026-12-10T05:41:19Z: #752 #754 #755 merged (wave 1 scripts, sync-failures, ledger-planner)
- 2026-12-10T06:15:33Z: PR #759 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/759), head
  a96a620e68c16b7cce36d8fbae4201d9b550b50b, review APPROVED 3/3 (0/0/0), calibrated
  plans/I-1796876906-hac-shallow-w1-flow-exports/P-1796876961-CLA-CO5.5_calibration.md (EV 45.05 predicted / 49.71
  actual), CI 18/18 green, MERGEABLE/CLEAN, model claude-agent claude-opus-5-5
- 2026-12-10T06:39:08Z: Slice plan re-sized for risk-adjusted EV per slot-hour (maintainer decision). Main e24677dd: 164
  wrappers. In flight: calibration-v2 #765 (-14), blocked-a #758 (-8), flow-exports #759 (-15), which leaves about 127.
  The remaining cut is 4 flows instead of about 12. Each row gives predicted EV (calibration EV units; wave 1 slices of
  6 to 13 wrappers predicted about 33.5), changed-file estimate, P(clean finish), slot-hours, and risk-adjusted EV per
  slot-hour. (1) hac-shallow-exports-b = B1 + B2 + freed leftovers, 29 names, 109 files name them, about 55 changed;
  launches once #758 and #759 merge; names whose files are still in #757, #761, #762, #763 or #765 at launch move to the
  ratchet slice; holds lazy_exports.json; about -25 to 102; EV 55, P 0.70, 2.0 h, 19/h. The earlier exports-b2 intent is
  superseded and its patch is reused as the starting point. (2) hac-shallow-w2-flow = stage-failure base + checkpoint
  store + runner stream_json + clock + the pipeline.py wrappers from the old ratchet slice; holds lazy_exports.json and
  pipeline.py, so it runs after exports-b; about -14, about 60 files; EV 65, P 0.55, 2.5 h, 14/h. (3)
  hac-shallow-w2-leaf = calibration serialisation + GhCli runner and doctor handler + markdown_row and FINDERS table +
  LedgerFragmentLayout; disjoint from w2-flow and runs beside it; about -12, about 35 files; EV 55, P 0.70, 2.0 h, 19/h.
  (4) hac-shallow-ratchet, solo and last: the refined true-pass-through checker with per-argument-kind tests, the
  ratchet-path script wrappers (runner_spec_for, module_budget_config, check_self_explaining,
  SelfExplainingCounts.to_dict), any leftovers, and the ceiling set to the measured count; about 12 files; EV 50, P
  0.80, 1.5 h, 27/h. The old w1 ratchet and W2-checker slices are merged into this one, since both edit the ratchet file
  and must run solo. Expected end: below 100 under the current rule after (1) and (2); after (4) the refined count is
  near 0.
- 2026-12-10T07:04:07Z: #758 merged (hac-shallow-w1-blocked-a); bean stays open, more slices remain.
- 2026-12-10T07:22:03Z: PR #765 (head 951689e416eec9df8d20b70146012bcf20dc4c53), approved 3/3 at review iteration 2,
  calibrated (plans/I-1796881183-hac-shallow-w1-calibration-v2/P-1796881258-CLA-CO5.5_calibration.md, dEV -3.52), model
  claude-opus-5-5 on claude-agent, supersedes closed #756
- 2026-12-10T07:34:58Z: #759 merged (hac-shallow-w1-flow-exports); bean stays open, more slices remain.
- 2026-12-10T07:36:20Z: Intent hac-shallow-w2-leaf (pre-launch forward-test record; base e8a70e2b): concerns 1 (uniform
  wrapper restructure) across 4 non-test source dirs (src root, flow/github, cli/commands, scripts) in 2 packages; 21
  files, +209/-153 (362 lines); checker 141 to 133, refined 37 to 34; full suite 14915 passed, lint 0; predicted EV 40;
  P(clean) 0.80; slot-hours 1.5; F3 (lambda 94.7, mu 1, entropy 25.2, Q 0) = (40 - 94.7*0.20 - 25.2)/1.5 = -2.7; F4 (w_m
  1, M 1 h) = 40*0.80/(1.5+1) = 12.8. LedgerFragmentLayout moved to hac-shallow-exports-b (it shares
  ledger/fragments.py). Calibration serialisation moves to the ratchet slice (calibration files were held by the
  calibration-v2 flow).
- 2026-12-10T07:51:55Z: Intent hac-shallow-exports-b (pre-launch forward-test record; base 2b740fcf): concerns 1
  (uniform wrapper removal) across 7 non-test source dirs (src root, cli/commands, entrypoint, flow, flow/github,
  flow/review, ledger) in 1 package; 36 files, +217/-238 (455 lines); checker 141 to 127 (15 removed, 1 predicate
  added), refined 37 to 30; full suite 14900 passed, lint 0; predicted EV 48; P(clean) 0.78; slot-hours 2.0; F3 (lambda
  94.7, mu 1, entropy 25.2, Q 0) = (48 - 94.7*0.22 - 25.2)/2.0 = 1.0; F4 (w_m 1, M 1 h) = 48*0.78/(2.0+1) = 12.5.
  Includes LedgerFragmentLayout and an IntSetting value object for the scoped-review limits. Moved to the ratchet slice
  because running flows edit their modules: not_pushed_record, _bookkeeping_only, skipped_record,
  _is_review_push_batching.
- 2026-12-10T07:59:59Z: #765 merged (hac-shallow-w1-calibration-v2); bean stays open, more slices remain.
- 2026-12-10T08:49:04Z: PR #770, head 09c2c468 (09c2c46849ac1f605eb17c4e1d81d0f3c08080de), approved by consensus review,
  calibrated (calibration report in PR diff), model claude-opus-5-5
- 2026-12-10T09:16:32Z: PR #775 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/775), head
  6f688b6dfc1ed5ba2a154c675157bfd0940a2ddb, review approved (consensus: 3 reviewers, 0 critical/important/nit),
  calibrated (calibrated branch; report in PR diff), model claude-opus-5-5 via claude-agent, MERGEABLE/CLEAN, CI all
  SUCCESS
- 2026-12-10T09:36:02Z: Intent hac-shallow-w2-flow (pre-launch forward-test record; base 07d12253 = main c9cad497 plus
  the exports-b and w2-leaf heads; launches only after exports-b merges, since it regenerates lazy_exports.json too; no
  file shared with w2-leaf): concerns 1 (uniform wrapper restructure) across 5 non-test source dirs (src root,
  benchmark, calibration, flow, flow/stages) in 1 package; 28 files, +135/-144 (279 lines); checker 106 to 97, refined
  21 to 13; full suite 14933 passed, lint 0; predicted EV 45; P(clean) 0.78; slot-hours 1.8; F3 (lambda 94.7, mu 1,
  entropy 25.2, Q 0) = (45 - 94.7*0.22 - 25.2)/1.8 = -0.6; F4 (w_m 1, M 1 h) = 45*0.78/(1.8+1) = 12.5. Moved to the
  ratchet slice (callers in files held by running flows): _stage_failure, ExecuteStage._fail, check_token_scopes,
  StageTimer.summary, format_minutes, pr_head_sha, _sub_intent_depth_error; the agent runner stream_json and the
  checkpoint store also wait (agent_runner.py and flow/checkpoint.py are held).
- 2026-12-10T09:46:59Z: Post-merge 2026-12-10: PR #770 (merge 66e0d8e2, head 09c2c468) is the hac-shallow-w2-leaf slice
  (gh runners of github_token, ci_head_checks and approval_invalidation share GhCli; doctor run, markdown_row and a
  CommentSyntax table replace the flagged leaf wrappers). Acceptance is not met: the shallow_wrappers target below 3%
  and its ratchet, and the w1 slices, remain open. Bean stays in-progress.
- 2026-12-10T10:29:29Z: Intent hac-shallow-sweep-final (pre-launch forward-test record; solo sweep per the maintainer's
  sweep decision; base 84d6b64c = main 8e00d8ae plus the exports-b head): concerns 1 (uniform true-pass-through removal
  plus the checker narrowing) across 10 non-test source dirs (src root, benchmark, calibration, cli, cli/commands, flow,
  flow/github, flow/review, flow/stages, scripts) in 2 packages; 93 files, +460/-495 (955 lines); old-rule checker 106
  to 84; new rule (true pass-throughs) 21 to 5 with the ceiling at 5 (ratio 0.0011); full suite 14952 passed, lint 0;
  predicted EV 60; P(clean) 0.70; slot-hours 3.0; F3 (lambda 94.7, mu 1, entropy 25.2, Q 0) = (60 - 94.7*0.30 -
  25.2)/3.0 = 2.1; F4 (w_m 1, M 1 h) = 60*0.70/(3.0+1) = 10.5. Kept true pass-throughs with reasons: AgentRunner and
  AntigravityAgentRunner build_command (the pre-flight probe argv must stay plain text), resolve_review_ci_wait_seconds
  (one rule, 6 callers), host_git (default runner adapter), job_key (shared by three scripts). Holders to drain before
  the window: open PRs #767 (review_restart, stages/calibrate, target_sync_hooks), #769 (loop_iteration), #774
  (cli/**init**), #775 (ci_final_head, lazy_exports.json, ledger_commit, two tests), #776 (test_flow_cli), #777
  (checkpoint, stages/review, test_context), #778 (merged_head_routing), #779 (ci_final_head_rerun, conflict_gate,
  local_tests, empty_diff_outcome, stages/execute); parked intent adjudicated-nit-turn-v2 (loop_iteration).
- 2026-12-10T12:03:20Z: 2026-12-10T12:03:20Z Post-merge: HAC PR #775 (hac-shallow-exports-b, merge 2c1083d2, head
  6f688b6d) merged via queue. Its acceptance items are verified on origin/main: the removed names are gone from
  apps/sandbox-executor/src, LedgerFragmentLayout and IntSetting exist, and lazy_exports.json was regenerated. Flow
  worktree and branches pruned (post_merge_prune PRUNED CLEAN). Rebuild after sync (sandbox_executor src is COPY-ed into
  the images): install-holon exit 0, holon/base image sha256:64f4a556db27. Main CI on 2c1083d2 was still pending (Test -
  Unit queued, Test - Stress running, Run Make queued) when checked. Bean stays in-progress: slice-only, and the wider
  Acceptance is not done. Remaining: the other hac-shallow-w1-* slices, hac-shallow-sweep-final (solo) and
  hac-shallow-w2-leaf, and the checker has not reached the 3% target.

## Acceptance

- The audit's shallow-wrapper list is reviewed; wrappers that only forward to one call are inlined, others are kept only
  where they are a public seam (re-export, Protocol adapter, test seam).
- `shallow_wrappers` drops below 3% and a ratchet pins it.
- Sliced per package so each flow stays within module budgets; `uv run pytest` green.

- hac-shallow-w1-scripts: the 32 shallow wrappers listed for the repository scripts (CI duration, bookkeeping, timing,
  self-explaining, self-doc, macOS relevance, module-budget label) plus git.py and entrypoint/executor/pre_push.py are
  inlined at their call sites, folded into their caller or given real substance with no behaviour change (any kept
  wrapper is reported with its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and
  lint pass.
- hac-shallow-w1-flow-review: the 15 shallow wrappers listed for the flow/review and flow/github modules (local tests,
  CI routing and noise reruns, review posting, delta review git, carried settlement, conflict merge, refused-head
  rollback, merge, head reruns) are inlined at their call sites, folded into their caller or given real substance with
  no behaviour change (any kept wrapper is reported with its seam reason); the shallow-wrapper checker reports the
  slice's drop and the full suite and lint pass.
- hac-shallow-w1-flow-core: the 10 shallow wrappers listed for the flow checkpoint, checkpoint store, staleness, partial
  head, intent questions, conflict classes, plan scope guard and execute stage modules plus scripts/normalise_ledgers.py
  are inlined at their call sites, folded into their caller or given real substance with no behaviour change (any kept
  wrapper is reported with its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and
  lint pass.
- hac-shallow-w1-sync-failures: the 10 shallow wrappers listed for the test-failure recording and classification,
  conflict resolver verification, admission state, plan refresh, target sync branch and Stage 5 test failure modules are
  inlined at their call sites, folded into their caller or given real substance with no behaviour change (any kept
  wrapper is reported with its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and
  lint pass.
- hac-shallow-w1-ledger-planner: the 9 shallow wrappers listed for the ledger package (fragments, merged, promote,
  reconcile, rows), planner helpers and worktree head are inlined at their call sites, folded into their caller or given
  real substance with no behaviour change (any kept wrapper is reported with its seam reason); the shallow-wrapper
  checker reports the slice's drop and the full suite and lint pass.
- hac-shallow-w1-calibration: the 17 shallow wrappers listed for the calibration package and calibration_* modules
  (actual evidence, predicted metrics, EV, format, outcome) and benchmark/pass_at_1.py are inlined at their call sites,
  folded into their caller or given real substance with no behaviour change (any kept wrapper is reported with its seam
  reason); the shallow-wrapper checker reports the slice's drop and the full suite and lint pass.
- hac-shallow-w1-runtime-config: the 11 shallow wrappers listed for the budget timer, Stage 5 CI budget, calibrate sync,
  preflight cooldown, preflight model error, Claude keychain and token migration modules are inlined at their call
  sites, folded into their caller or given real substance with no behaviour change (any kept wrapper is reported with
  its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and lint pass.
- hac-shallow-w1-cli-agents: the 10 shallow wrappers listed for the CLI options and execute command, git_flow, launcher
  env files, agent capabilities, agent attribution, Claude credential and entrypoint/review_loop.py are inlined at their
  call sites, folded into their caller or given real substance with no behaviour change (any kept wrapper is reported
  with its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and lint pass.
- hac-shallow-w1-runners-plan: the 8 shallow wrappers listed for the runner specs, decomposition rule, changed markdown
  and turns modules are inlined at their call sites, folded into their caller or given real substance with no behaviour
  change (any kept wrapper is reported with its seam reason); the shallow-wrapper checker reports the slice's drop and
  the full suite and lint pass.
- hac-shallow-w1-root-misc: the 18 shallow wrappers listed for the small root modules (env registry, review finding
  outcomes, e2e teardown, coherence launcher, naming, plan EV sync, ref names, touch-set overlap, base CI capacity and
  gate, knowledge promotion rules and stable envelope, local LLM, review report dispositions) are inlined at their call
  sites, folded into their caller or given real substance with no behaviour change (any kept wrapper is reported with
  its seam reason); the shallow-wrapper checker reports the slice's drop and the full suite and lint pass.
- hac-shallow-w1-flow-exports: the 15 lazily exported flow wrappers whose callers sit outside every other slice
  (clean_test_name, token_type, is_current_version, is_review_restart, held_run_lock_paths, already_reconciled,
  checkpoint_exists, leftover_paths, _worst_severity, sync_before_review_iteration, plan_id_of, child_checkpoint_path,
  reviewers_sandboxed, active_flow_branch, conflict_code_resolver) are removed with no behaviour change and the flow
  export map is regenerated from its generator.
- hac-shallow-w1-blocked-a: the shallow wrappers whose files were held by flows that have since merged
  (ci_final_head_rerun, ci_reverify, review_finding_outcomes, budgets, calibrate_stale_warning, plan_paths) are inlined,
  folded or pointed at their target with no behaviour change; the shallow-wrapper checker reports the slice's drop and
  the full suite and lint pass.
- hac-shallow-exports-b: the remaining lazily exported flow wrappers and the wrappers freed by merged flows (the review
  policy outputs, the PR draft and comment helpers, the mergeability policy results, the CI detail and record helpers,
  the ledger row and conflict-marker helpers, the plan metric parsers, the scoped review limits and the like) are
  removed in one flow with no behaviour change, one ledger fragment layout value object owns the pending directory and
  fragment paths, and the flow export map is regenerated from its generator; names whose files are still held by an open
  PR at launch move to hac-shallow-ratchet.
- hac-shallow-sweep-final (solo sweep, last; absorbs the w2-flow and ratchet slices): every true pass-through (a
  function that only forwards its parameters, their attributes or constants to one call) is inlined, aliased to its
  target or folded into a unit that owns the behaviour, with no behaviour change: stage failure goes through one
  stage-attempt unit for every stage, the flow checkpoint owns load and save, the clock is injected, and the deferred
  flow, calibration and script wrappers are removed; scripts/check_shallow_wrappers.py counts exactly those true
  pass-throughs with unit tests per argument kind, every kept one carries a stated reason, and the ceiling is pinned at
  the measured count.
- hac-shallow-w2-leaf: the leaf wrapper groups are restructured in one flow with no behaviour change: one gh runner owns
  the gh call and its environment for the token lookup and the flow GitHub checks, the doctor command registers its real
  handler, one markdown row renderer replaces the per-report cell helpers, the CI duration rows own their series and
  ceiling keys, and a comment-finder table replaces the per-format finder functions.

## Progress

- Progress (`2026-12-05T10:05:49Z`): [HAC PR #588](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/588)
  (`0c8b5e6363`) (22 wrappers) and [HAC PR #591](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/591)
  (`49301886e6`) (11 wrappers) merged 2026-12-05 (READY), ratcheting `scripts/check_shallow_wrappers.py`. Remaining:
  shallow_wrappers below 3%.

## Resolution

- Slices 11–13 delivered and merged into `main`:
  - Slice 11 ([PR #673](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/673) `b0ece79a`, head
    `322a1d6c`, `APPROVED` on `27da54f6`, 18/18 CI `SUCCESS`, Stage 5 calibration
    `plans/I-1796649229-hac-inline-shallow-wrappers-s11/P-1796649258-ANA-G4N_calibration.md`): inlined private
    single-call shallow wrappers in `claude_token_migration.py`, `launcher/root_ca.py`, `submodule_gitfile.py`, and
    `scripts/{ci_bookkeeping_api,ci_merge_push_imports,module_budget_config}.py`.
  - Slice 12 ([PR #670](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/670) `75341dff`, head
    `1a37df9a`, `APPROVED` on `cf328c1a`, 18/18 CI `SUCCESS`, Stage 5 calibration
    `plans/I-1796649226-hac-inline-shallow-wrappers-s12/P-1796649252-ANA-G4N_calibration.md`): inlined private
    single-call shallow wrappers in `entrypoint/executor/repair.py`, `flow/in_flight_liveness.py`,
    `flow/review/local_tests.py`, `intent_assumption_rules.py`, `intent_scope_check.py`, and `touch_set.py`.
  - Slice 13 ([PR #671](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/671) `76aac2ee`, head
    `8471bc31`, `APPROVED` on `e1a65012`, 18/18 CI `SUCCESS`, Stage 5 calibration
    `plans/I-1796649231-hac-inline-shallow-wrappers-s13/P-1796649261-ANA-G4N_calibration.md`): inlined private
    single-call shallow wrappers in `entrypoint/review_loop.py`, `flow/stages/calibrate.py`, `intent_scope_graph.py`,
    `launcher/containers.py`, `review_request.py`, and `runners/pi.py`.
  - Slice 14 ([PR #688](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/688) `4aa9dc52`, head
    `35933343`, `APPROVED` on `02642a7d`, 18/18 CI `SUCCESS`, Stage 5 calibration
    `plans/I-1796728187-hac-inline-shallow-wrappers-s14/P-1796728217-ANA-G4N_calibration.md`): inlined private
    single-call shallow wrappers in `benchmark/pass_at_1.py`, `entrypoint/partial_resume.py`,
    `flow/stages/plan_decision.py`, and `flow/stages/plan_scope_guard.py`.
- Remaining: bean stays `in-progress` toward the `<3%` shallow-wrapper target.
