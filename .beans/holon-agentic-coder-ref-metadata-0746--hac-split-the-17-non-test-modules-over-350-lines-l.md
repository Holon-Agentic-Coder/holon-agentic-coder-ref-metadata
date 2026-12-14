---
# holon-agentic-coder-ref-metadata-0746
title: "HAC: split the 17 non-test modules over 350 lines (local_llm 858, review_ensemble 828, turns 805 first)"
status: in-progress
type: task
priority: normal
tags:
  - self-improvement
  - hac
  - modularity
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-14T03:22:57Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

HAC@9935ff189: **17** non-test modules over 350 lines (14 over 400) against a default budget of 350; largest
`local_llm.py` 858, `review_ensemble.py` 828, `turns.py` 805, `agent_runner.py` 662, `scaffold.py` 651, `git_flow.py`
620, `entrypoint/review_loop.py` 615, `review_report.py` 613, `e2e_harness.py` 500, `preflight.py` 496. No open bean
covers them (0684 completed; 0719 is coherence). Modularity stays at 8.5.

### Proposed change

Split by responsibility, one module per flow, verbatim moves plus imports, as the coherence splits #116, #119, #122,
#124 did (each 11 to 14 min, first-pass approval). Each split prunes its own override in the same PR (see 0537).

- 2026-12-05T14:38:10Z: Blocked on maintainer (CF-0137 check, driver 2026-12-05): the acceptance item 'stale overrides
  removed with each split' needs edits to holon-config/hygiene/module_budgets.json, which is frozen
  (scripts/module_budget_freeze.py fails any change without the intent module_budget_change field or the maintainer-only
  module-budget-change label) and no standing maintainer approval for shrink-only override edits in split flows is
  recorded (see 0537 evidence). No flow launched. Unblock options: (a) maintainer grants standing shrink-only approval
  for split flows, or (b) re-scope acceptance so splits leave overrides and 0537 prunes them. Slice ready once
  unblocked: local_llm.py, turns.py, git_flow.py, review_report.py are in no open HAC PR (#592, #599-#608) and no local
  flow touch set.
- 2026-12-10T00:34:15Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): HAC still has
  17 non-test modules over 350 lines (15 over 400). Large increments per maintainer direction 2026-12-10: 17 to under 6
  in one turn, then to 0.
- 2026-12-10T04:15:26Z: Intent drafted: todo/intent-0746-hac-split-scaffold-executor-run.json (slug
  hac-split-scaffold-executor-run; 7 files). Slice: scaffold.py 656 -> 186 (scaffold_prompts.py 317,
  scaffold_world.py 161) and entrypoint/executor/run.py 369 -> 334 (entrypoint/executor/prompt.py 40); over-350 modules
  17 -> 15; overrides left in place (budget-file edits need maintainer authorisation). Prototype on HAC main c44abf49:
  full uv run task test 14841 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-split-scaffold-executor-run.patch; launch_readiness --bean 0746 exit 0, no overlap; holon
  intent-check Missing none. Not launched. Blocked for this wave (prototyped, dropped): ledger/rows.py (held by running
  hac-shallow-w1-ledger-planner, seen only by hand: ledger/ blind spot); redaction.py (cli/**init**.py and local_llm.py,
  both held, import its URL helpers); flow/pipeline.py (a new flow/ module makes lazy_exports.json stale, a top-level
  helper module adds a flow package cycle); agent_runner.py and review_report.py (need edits to held importers and to
  the broad-except and direct-env-reads ratchet tests); turns, review_ensemble, local_llm, entrypoint/review_loop,
  git_flow, preflight, e2e_harness, git, flow/stages/execute, scripts/ci_timing_gate.py held by 0713 wave 1 and other
  open flows. Next slice after wave 1 merges: rows (commit trailers + row schema split, keep the broad except in
  rows.py), redaction (URL helpers), pipeline with a lazy-export regeneration, then a solo slice for
  agent_runner/review_report with ratchet-cap moves.
- 2026-12-10T05:48:57Z: PR #760 head e45a1e3ca4a95832d49c2454c262aafecbaaa80b; approved (3-reviewer ensemble, 0
  critical/important/nit, covers 06d382d; head moved to calibration commit after approval, CI green on final head);
  calibrated (plans/I-1796877558-hac-split-scaffold-executor-run/P-1796878153-CLA-CO5.5_calibration.md, in PR diff);
  model claude-opus-5-5 (claude-agent); MERGEABLE/CLEAN, not draft
- 2026-12-10T07:34:58Z: #760 merged (hac-split-scaffold-executor-run).
- 2026-12-10T07:43:06Z: Round-16 drafter: three split intents, disjoint, ready to run beside each other. (1)
  todo/intent-0746-hac-split-git-flow-worktrees.json: git_flow.py 611 -> 264 (git_flow_overlays 109, git_flow_worktrees
  260), CLI command callers and 7 tests repointed; predicted EV 50, 18 files, 849 lines, 2 concerns (source dirs),
  P(clean) 0.75, 1.6 slot-h; F1 31.1, F2 23.3, F3 -2.5, F4 14.9 (Q 0.01 h, lambda 94.7, mu 1, band entropy 30.36, M 0.9
  h). (2) todo/intent-0746-hac-split-ledger-rows-ci-timing.json: ledger/rows.py 474 -> 340 (row_schema,
  commit_trailers), scripts/ci_timing_gate.py 357 -> 292 (ci_timing_record); predicted EV 45, 13 files, 503 lines, 2
  concerns (source dirs), P(clean) 0.85, 1.2 slot-h; F1 37.2, F2 31.6, F3 16.1, F4 17.7 (Q 0.01 h, lambda 94.7, mu 1,
  band entropy 11.26, M 0.95 h). (3) todo/intent-0746-hac-split-redaction-e2e-harness.json: redaction.py 440 -> 336
  (url_authority, settings_redaction), e2e_harness.py 499 -> 203 (e2e_failure_classes, e2e_retry); predicted EV 48, 14
  files, 881 lines, 3 concerns (source dirs), P(clean) 0.78, 1.4 slot-h; F1 34, F2 26.6, F3 11.3, F4 15.9 (Q 0.01 h,
  lambda 94.7, mu 1, band entropy 11.26, M 0.95 h). Over-350 modules 15 -> 10 when all three merge. Full suite on the
  four disjoint prototypes of this round together on HAC main 2b740fcfd: NPM_CONFIG_OFFLINE=true uv run task test 14916
  passed, 10 skipped, 0 failed; task lint green (wrappers 141/310, mypy 480 files clean); each patch alone imports and
  passes its own tests with the ratchets. launch_readiness --bean exit 0, No overlap, no Refused; ledger/ paths checked
  by hand against open PRs (#764, #765) and live flow worktree diffs. Not launched. Patches todo/prototype-<slug>.patch.
  Blocked (prototyped, not drafted): turns.py stops at about 460 (test_silent_except_pass_guard pins process_name in
  turns.py; needs a solo ratchet slice); entrypoint/review_loop.py stops at about 480 (sys.exit and broad excepts
  pinned, test_review_loop_budget_guard patches review_loop.run_cmd); git.py 410 split (git_ref_lookup,
  git_diff_queries) waits for the git_flow slice because git_flow_worktrees imports resolve_ref; local_llm 846 -> 692
  and preflight 513 -> 341 prototype in todo/prototype-hac-split-local-llm-preflight.patch waits for this round (shares
  local_llm.py, test_preflight.py, test_url_authority_and_delimiters.py) and for e2e_guards.py/cli/doctor_env.py to free
  up.
- 2026-12-10T08:56:42Z: PR #771 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/771), head
  659452435100d47b055338316a00ad98bfd3f5ca, approved (3-reviewer consensus, 0 critical/important/nit), calibrated
  (plans/I-1796888730-hac-split-git-flow-worktrees/P-1796888804-CLA-CO5.5_calibration.md, EV predicted 46.30 actual
  48.13), CI green 18/18, MERGEABLE/CLEAN, not draft, model claude-opus-5-5 via claude-agent
- 2026-12-10T09:14:24Z: Drafter 2026-12-10: turns.py (891) split re-checked: any cut under 350 moves process_name (or
  the authoring helpers, whose importers include review_ensemble.py and entrypoint/review_loop.py, now held by
  hac-mypy-baseline-to-16) and so edits tests/test_silent_except_pass_guard.py (whole-tree ratchet: caplog on
  turns.**name**, turns.process_name, turns.subprocess). launch_readiness refuses a ratchet edit while any flow or open
  PR holds a scan-root file, so it stays a final solo slice: process_table.py (~215: _proc_table.._ps_command,
  descendant_*, PS_TIMEOUT_SECONDS, COMMAND_DISPLAY_CHARS), turn_streams.py (stream kinds, _StreamReader,
  _extract_reader_lines, _join_readers), turn_process.py
  (TurnConfig/TurnRequest/_resolve_turn_request/_spawn_turn_process/_terminate_group/build_turn_env),
  turn_supervision.py (state, polling, breach, drain), turns.py keeps TurnResult, run_turn and the authoring helpers
  (~240); tests that call turns._poll_progress etc. repoint to the new modules. Not drafted.
- 2026-12-10T09:21:42Z: PR #772 head f910085c375b4f632e8fb3eee0ca29614425f75d; approved (review loop consensus);
  calibrated (plans/I-1796888740-hac-split-ledger-rows-ci-timing/P-1796888821-CLA-CO5.5_calibration.md in PR diff);
  model claude-opus-5-5 on claude-agent; MERGEABLE/CLEAN, 18 checks green
- 2026-12-10T09:46:59Z: Post-merge 2026-12-10: PR #771 (merge 8b59226a, head 65945243) splits git_flow.py (611 to about
  264 lines) into git_flow_overlays.py and git_flow_worktrees.py. Acceptance item 'no HAC non-test module over 350
  lines' is not met: the other over-350 modules remain (turns.py is the largest, about 891; its split is a final solo
  slice). Bean stays in-progress.
- 2026-12-10T10:17:36Z: PR #774, head a6af82a12951c3235442391671886dd69b59516b, review approved (consensus after one
  iteration CHANGES_REQUESTED nit resolved), calibrated (EV predicted 47.38 actual 47.69), model claude-opus-5-5, CI
  green, MERGEABLE/CLEAN
- 2026-12-10T12:15:16Z: Post-merge: PR #774 (split redaction e2e harness, merge commit 3b56276b5) merged, splitting
  redaction.py and e2e_harness.py below 350 lines. Remaining: the other over-350 HAC non-test modules in the acceptance
  list; bean stays in-progress.
- 2026-12-10T12:53:07Z: PR #772 merged 2026-12-10T12:46:43Z (merge 8dca346e8): hac-split-ledger-rows-ci-timing.
  Delivered: ledger/rows.py 474 -> 340 (row_schema.py, commit_trailers.py), scripts/ci_timing_gate.py 357 -> 292
  (ci_timing_record.py). Remains open: first acceptance item not delivered; other over-350 modules still to split
  (git_flow.py, turns.py, review_ensemble.py, local_llm.py, agent_runner.py, scaffold-free remainder per the 2026-12-10
  audit list, not re-measured here).
- 2026-12-10T16:48:14Z: Intent drafted: todo/intent-0746-hac-split-preflight.json (slug hac-split-preflight; 11 files:
  preflight.py 513 -> 341, new preflight_output.py 113 and preflight_probe_cmd.py 87, preflight_outage.py,
  review_failure.py, flow/calibrate_retry.py imports repointed, 5 tests repointed; local_llm untouched). Prototype on
  HAC main 88476499 (todo/prototype-hac-split-preflight.patch): full uv run task test 15006 passed, 10 skipped, 0
  failed; task lint exit 0 (stale 548 override left, reported removable). launch_readiness --bean 0746 exit 0, no
  overlap, no Refused. Predicted EV 40, P(clean) 0.85. Not launched.
- 2026-12-10T17:56:46Z: Re-cut v2 drafted: todo/intent-0746-hac-split-preflight-v2.json (slug hac-split-preflight-v2, 12
  files) after v1 halted in Stage 4 (review budget 4 exhausted; test_url_authority_and_delimiters.py still called
  preflight.build_probe_docker_cmd out of scope). v2 adds that test and repoints both calls to preflight_probe_cmd;
  whole-tree search for every moved name (from-import, attribute access, patch strings) found no other out-of-scope
  reference; no re-export shim. Prototype todo/prototype-hac-split-preflight-v2.patch on 88476499: full suite 15006
  passed, 10 skipped, 0 failed; lint exit 0. launch_readiness exit 0, no Refused, no overlap with open PRs #782-#791 (v1
  flow excluded as superseded). EV 40, P(clean) 0.88. Not launched.
- 2026-12-10T20:02:41Z: PR #792 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/792), head 82c4e3f,
  approved (3 reviewers, consensus at review iteration 3), calibrated (calibration report in PR diff), model
  claude-opus-5-5, CI green, MERGEABLE/CLEAN
- 2026-12-10T23:36:27Z: Post-merge: PR #792 (merge 9b0af6de, head 82c4e3fa) merged 2026-12-10T23:28:08Z: preflight.py
  513 -> 342 lines; preflight_output.py 113 and preflight_probe_cmd.py 87 added; 6 test/ref files repointed. main CI
  green (main_ci_check MAIN GREEN). Remains open: acceptance not met: turns.py, review_ensemble.py, local_llm.py,
  agent_runner.py, scaffold.py remainder and other over-350 HAC modules still to split; stale preflight override (548)
  left in holon-config/hygiene/module_budgets.json (frozen file, not edited). Bean stays in-progress.
- 2026-12-11T00:20:07Z: Intent drafted: todo/intent-0746-hac-split-local-llm.json (slug hac-split-local-llm, HAC, 17
  files): local_llm.py 846 -> 303 by verbatim moves into new local_llm_json.py (82), local_llm_container.py (315),
  local_llm_health.py (202); importers e2e_guards.py, cli/doctor.py, cli/doctor_env.py, launcher/containers.py,
  launcher/container_env.py and 9 tests repointed; no re-export; no ratchet file edited. Prototype
  todo/prototype-hac-split-local-llm.patch on HAC main d4ee233b9: full suite 15095 passed, 10 skipped, 0 failed; lint
  exit 0; patch applies on main e8d27e31d and lint (incl. ty check) passes there. launch_readiness --bean 0746 exit 0
  (also with --base origin/main), no Refused, no overlap. EV 45, P(clean) 0.85. Not launched.
- 2026-12-13T21:43:03Z: Post-merge: PR #802 (hac-split-local-llm, merge e4958809, head 02cb8b4d, APPROVED on 48f92d91,
  calibrated plans/I-1797169277-hac-split-local-llm/P-1797169295-PIA-Q3AOM_calibration.md, 18/18 CI SUCCESS) splits
  local_llm.py to 304 lines via local_llm_container.py (310), local_llm_health.py (202), and local_llm_json.py (83); PR
  #803 (hac-split-pipeline-execute, merge 000afc21, head 70dd4ef7, APPROVED on 975870ad, calibrated
  plans/I-1797169258-hac-split-pipeline-execute/P-1797169276-PIA-Q3AOM_calibration.md, 18/18 CI SUCCESS) splits
  flow/pipeline.py to 339 lines (pipeline_budget.py 32, pipeline_replan.py 93) and flow/stages/execute.py to 318 lines
  (execute_outcome.py 155). Bean stays in-progress: 6 modules >350L remain (all 5 remaining slices drafted).
- 2026-12-13T22:51:21Z: Launched hac-split-turns slice on pi-agent / Qwen4-35B-A3B-oQ4e-mtp (Slot 3).
- 2026-12-13T23:13:56Z: Flow hac-split-agent-runner halted (PR #852 on hold): diagnose the flow failure and resume from
  the checkpoint
- 2026-12-13T23:42:08Z: Flow hac-split-turns completed (PR #1044, ready).
- 2026-12-13T23:46:19Z: Flow hac-split-turns halted (PR #1044 on hold): diagnose the flow failure and resume from the
  checkpoint
- 2026-12-13T23:58:30Z: PR #1044 merged (eeff911); closure unverified (Bean 0746 cannot close: 1 of 2 acceptance item(s)
  have no merged PR in the coverage ledger:).
- 2026-12-14T00:09:39Z: Flow hac-split-agent-runner halted (PR #852 on hold): diagnose the flow failure and resume from
  the checkpoint
- 2026-12-14T00:13:15Z: Flow hac-split-agent-runner halted (PR #852 on hold): diagnose the flow failure and resume from
  the checkpoint
- 2026-12-14T00:20:33Z: Flow hac-split-review-report-git halted: diagnose the flow failure and resume from the
  checkpoint
- 2026-12-14T01:48:39Z: Flow hac-split-entrypoint-review-loop completed (PR #1375, ready).
- 2026-12-14T03:22:57Z: PR #1375 merged (75a90dd); closure unverified (Bean 0746 cannot close: 1 of 2 acceptance item(s)
  have no merged PR in the coverage ledger:).

## Acceptance

- No HAC non-test module over 350 lines; no override raised; stale overrides removed with each split.

## Acceptance (slice: hac-split-scaffold-executor-run)

- scaffold.py and entrypoint/executor/run.py are each at most 350 lines (186 and 334 on the prototype, from 656 and 369)
  by verbatim moves into scaffold_prompts.py (PLANNER_TEMPLATE, EXECUTOR_TEMPLATE, REVIEW_LOOP_TEMPLATE),
  scaffold_world.py (RULESET_PYTHON, RULESET_GENERIC, CONSTRAINTS_MD, METRICS_README, ENTROPY_CONFIG, EV_CONFIG,
  SYSTEM_ENTROPY_CONFIG) and entrypoint/executor/prompt.py (ExecutionPromptInputs, build_execution_prompt), each new
  module under 350 lines; no budget override is raised and no behaviour changes.

## Gain and cost

Moves HAC Modularity towards 9.5. About ten small flows; touch sets are disjoint so several can run at once.

## Resolution
