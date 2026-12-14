---
# holon-agentic-coder-ref-metadata-0775
title:
  "Launch-readiness script: run the scriptable pre-launch and pre-resume checks from CF-0133..CF-0141 instead of prose
  rules"
status: completed
type: task
priority: high
tags:
  - harness
  - coordination
created_at: 2026-12-05T14:58:19Z
updated_at: 2026-12-13T14:19:26Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (report
`docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md`). The coordinator failure ledger now has 142 rows and a 92.3%
repeat rate (intent-scope 48, brief 32, overlap-scheduling 22, readiness-check 13, resume-checkpoint 10). Today's
CF-0133..CF-0141 each added a prose rule; most can be checked by a script before `holon flow` starts. Proposed split:

| CF               | Check a script can run before launch or resume                                                                                                                                    | Existing bean to fold in                       |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| CF-0133, CF-0140 | Intersect intent scope (and the bean's unavoidable files) with every `flow-*` worktree's plan Touch Set, every parked checkpoint and every open PR's file list; refuse on overlap | 0628, 0545 (reuse `slot_keeper.first_overlap`) |
| CF-0137          | List unchecked acceptance items; refuse when one names a maintainer-only path (module budget file) with no recorded maintainer instruction                                        | 0685                                           |
| CF-0134          | On `--from-stage plan`, print which plan branch Stage 2 will adopt (newest complete) and require `--retire-plan` or confirmation                                                  | 0655                                           |
| CF-0135          | On `--from-stage plan` after an intent JSON edit, compare the I-branch intents row scope with the JSON scope; refuse and say "re-cut from intent" on mismatch                     | 0490                                           |
| CF-0139          | After Stage 2 and Stage 3, run the target's pinned Prettier (version read from its hygiene workflow) on the flow's own plans/ and executions/                                     | 0770, 0655                                     |
| CF-0138          | Intent adds a public name under the HAC `flow` package: require the lazy_exports.json regeneration line in the intent                                                             | 0648                                           |
| CF-0136          | Scope adds defs to an `__init__.py` (or a new file kind): list target tests that rglob or AST-walk that file kind                                                                 | 0648                                           |
| CF-0141          | Goal adds a network read to a PipelineEngine path: list `_FEATURE_WORKTREE_CWD_TESTS` from tests/conftest.py                                                                      | 0648                                           |

Stays prose (judgement): whether a test file really exercises a changed function (CF-0133 first half), and the wording
of a brief. Each of the 8 rows cost between one driver run (~5 min) and one 29.9-min executor turn today.

- 2026-12-05T15:03:52Z: slice 1 (overlap, CF-0133/CF-0140/CF-0142) delivered: .agents/scripts/launch_readiness.py --repo
  apps/<repo>|owner/name --files ...|--intent <json> [--exclude-slug] [--skip-pr] lists files held by open PRs (gh pr
  diff --name-only) and local flow-* worktrees (latest plan Touch Set, else diff vs origin/main), ignoring
  ledger/plans/executions/holon-knowledge; exit 1 overlap, 0 clear, 2 gh failure. run_holon_flow.py runs it as
  preflight:overlap on new launches only (not resumes; skipped with authorised --allow-overlap; --supersedes PRs
  exempt). Tests tests/test_launch_readiness.py; invariants.yml launch-readiness-overlap; documented in holon_flow
  SKILL.md and coordination.md. Bean 0773 scrapped as duplicate. Remaining: parked-checkpoint touch sets in the overlap
  check, run on resumes too, CF-0137 maintainer-only acceptance, CF-0134 resume plan-branch pick, CF-0135 I-branch scope
  freshness, CF-0139 pinned prettier after Stage 2/3, CF-0136/0138/0141 advisories, fold 0628/0545/0648/0655/0490/0685.
- 2026-12-05T15:06:22Z: launch_readiness counts superseded parked flows (e.g. coh-exit-boundary-return-typing,
  superseded by -ret-typing-v2) as holding files; needs a superseded marker (bean note or checkpoint field) so
  superseded flows are skipped, else they block until post-merge prune.
- 2026-12-05T15:15:15Z: Add an image-freshness check: compare holon/agent-* image label org.holon.source-commit with the
  installed host engine commit before any launch or resume (CF-0143, CF-0144: two launches refused today right after HAC
  merges).
- 2026-12-06T21:44:00Z: Fifth-merge audit (2026-12-06T21:38:10Z): (1) 5/5 launches at 21:14:47Z-21:14:53Z (0762, 0743,
  0779, 0754, 0780) stopped at 0.0s on intent-coverage (0762/0743/0779/0754/0780 logs show Creating flow worktree
  printed right after preflight stopped); (2) 2026-12-06T21:22:40Z merge sweep (COH #140-#142, HAC #615, #609) bypassed
  pr_readiness.py batch check (batch-readiness.jsonl empty since 2026-12-05T14:16:34Z), letting COH #141+#142 turn COH
  main red at 12617509.
- 2026-12-06T23:38:13Z: Fifth-merge audit (2026-12-06T23:29:16Z): 0785 (22:16:43Z), 0781 (21:38:55Z), and 0443s2
  (21:38:59Z) also hit 0.0s intent-coverage preflight stops (8/13 initial launches across this wave's logs), and the
  23:14Z sweep (#621/#623/#624) merged without a batch-readiness.jsonl row.
- 2026-12-07T00:19:29Z: Fifth-merge audit (2026-12-07T00:14:33Z): 3/3 new initial launches in this window (HAC #625, COH
  #146, COH #147) passed intent-coverage on first try (0 stops), though COH #145 was omitted from batch-readiness.jsonl
  row 17 (#143 #146 #147) and merged alongside them.
- 2026-12-07T01:55:21Z: Fifth-merge audit (2026-12-07T01:48:29Z): 14/14 initial launches passed intent-coverage cleanly,
  but COH #148 aborted in 0.0s at Stage 1 (missing assumption_validation/assumption_risk for A3 after worktree
  creation), CF-0146..CF-0149 logged 4 consecutive intent-scope halts (~72.9m lost, see 0794), and both merge sweeps
  bypassed batch-readiness.jsonl.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): 2/3 new launches (0786 COH 31s idle, 0733 HAC 25s
  idle) still stopped at 0.0s on intent-coverage before relaunch; 0733 and 0705 also passed launch_readiness
  preflight:overlap before Stage 3 refused both on PR #634 whole-tree ratchet (see 0796); HAC #631 and COH #152 merged
  without batch-readiness rows.
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): 1/6 initial launches (#636 at 01:54Z) hit a 0.0s
  intent-coverage stop (25s idle), while all 4 post-02:35Z launches (#637-#640) cleared preflight cleanly (0 stops, 0
  overlap refusals).
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): 15/16 new initial launches in window passed
  intent-coverage cleanly (1 stop on 0392), while CF-0150 (test file 900L headroom -> 0685) and 0772/0392 stale-image
  aborts after 493.8s/124.6s base-ci waits (-> 0696) occurred.
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): 5 concurrent 11:53Z launches (s9, s10, 0801,
  0802, 0803) hit 0.0s-0.5s intent-coverage preflight stops before retry; container-agent-stall-env hit Stage 3
  touch_set_violation on test_container_launch_characterisation.py (885.0s); resolver-historical-plans failed Stage 2
  twice on missing ## Touch Set (510.4s + 14.7s).
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): 6/14 initial launches (s9, 0803, 0801, s10, 0802,
  0747s5) hit 0.0s-0.5s intent-coverage preflight stops before retry; CF-0151 & CF-0152 raised intent-scope CF rows 54
  -> 56 (92.8% repeat rate); see 0807/0808 for flow_base_ci.py schedule + 600s gaps.
- 2026-12-09T14:42:29Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): CF-0175
  (launches 0865 and 0449 while the drafter full suite on their prototypes was still pending) cost real time: 0449
  (hac-convergence-pr-own-change) failed Stage 3 after 2,897 s on an out-of-touch-set edit (loop_iteration.py),
  re-planned, then Stage 4 halted at 14:31:08Z after 40.5 min on a resolver edit outside the scope
  (tests/test_review_dispatch.py). Proposed check: launch_readiness refuses an intent whose intent-coverage file has no
  full-suite result for its prototype at the current origin/main sha (pass count and exit code), so the CF-0175 rule
  fails closed instead of relying on the brief.
- 2026-12-09T21:58:57Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md):
  readiness-check repeats again. CF-0180 (18:41Z): bean 0876 was refused at preflight on its coverage file;
  launch_readiness does not run intent_coverage.coverage_refusal. CF-0175 (13:50Z): launched before the prototype full
  suite. Both are checks the wrapper or drafter already has, run by hand or skipped. Add to this bean: launch_readiness
  runs coverage_refusal and refuses an intent with no recorded full-suite verdict at the current base. The callers check
  for CF-0178 is bean 0884.
- 2026-12-09T23:12:56Z: Slice 2 (CF-0175, CF-0180) delivered: intent_coverage.full_suite_refusal refuses a new --bean
  launch whose todo/intent-coverage file has no passing full_suite record {base_sha, exit_code 0, passed > 0, failed 0}
  (run_holon_flow.py runs it after coverage_refusal; resumes skip it); launch_readiness.py --intent X --bean N now also
  runs coverage_refusal and full_suite_refusal, printing 'Refused (<check>): ...' and exiting 1. Invariant
  launch-needs-coverage-and-full-suite; tests in test_intent_coverage.py and test_launch_readiness.py. Main-CI capacity
  is bean 0885. Still open: overlap on resumes and parked checkpoints, CF-0137 maintainer-only acceptance, CF-0134
  plan-branch pick, CF-0135 I-branch scope freshness, CF-0136/0138/0141 advisories, CF-0139 pinned prettier after Stage
  2/3, a stale-base advisory for the full-suite base_sha, folding 0628/0545/0648/0655/0490/0685; the CF rows cannot be
  re-pointed because the ledger is append-only.

## Acceptance

- One entry point (for example `uv run python .agents/scripts/launch_readiness.py --intent <json> [--from-stage <s>]`)
  runs the checks in the table and exits non-zero with a named reason on the refusing ones (CF-0133/0140, 0137,
  0134, 0135) and prints advisories for the listing ones (CF-0136, 0138, 0141); the Prettier check (CF-0139) runs after
  Stage 2 and 3.
- `run_holon_flow.py` (holon-flow skill) calls it before every launch and resume; a test per CF row replays the recorded
  failure and expects the refusal or advisory.
- The overlapping beans in the table are linked or closed into this one; the CF rows' rules point to the script.

## Resolution

Completed all remaining CF-0133..CF-0141 checks and advisories across `.agents/scripts/launch_readiness.py`,
`.agents/scripts/launch_readiness_holders.py`, `.agents/scripts/launch_readiness_checks.py`,
`.agents/scripts/launch_readiness_resume.py`, `.agents/scripts/make_brief.py`, and
`.agents/skills/holon_flow/scripts/run_holon_flow.py`:

- CF-0133/CF-0140: `launch_readiness_holders.py` reads parked checkpoint scopes and plan touch sets
  (`.holon/flow/checkpoint-*.json`), skips superseded flows (`status == "superseded"`, `superseded`, `superseded_by`,
  `superseded_pull_requests`), and `run_holon_flow.py` runs `launch_refusal` on pre-review resumes (`from_stage` in
  `intent`/`plan`/`execute` and pre-execute checkpoints).
- CF-0137: `launch_readiness_checks.py` (`maintainer_only_acceptance_refusal`) refuses `--bean` launches when unchecked
  acceptance items positively name maintainer-only paths (`module_budgets.json`, `reserved_paths.json`) with no recorded
  maintainer instruction (`module_budget_change`).
- CF-0134/CF-0135: `launch_readiness_resume.py` (`plan_branch_pick_refusal`, `retire_plan_branch`,
  `intent_branch_scope_refusal`) prints the newest complete plan branch on `--from-stage plan`, requires
  `--confirm-adopt-plan` or `--retire-plan <branch>`, and refuses with `"re-cut from intent"` when the intent JSON scope
  diverges from the I-branch `intents.jsonl` row.
- CF-0139: `launch_readiness_resume.py` (`prettier_check_refusal`) reads the target's pinned Prettier version from
  `.github/workflows/test-hygiene.yml` and checks the flow's `plans/` and `executions/` markdown files;
  `run_holon_flow.py` invokes it after Stage 2 (`plan`) and Stage 3 (`execute`) and
  `launch_readiness.py --check-prettier` exposes it directly.
- CF-0136/CF-0138/CF-0141 & stale-base: `launch_readiness_checks.py` (`launch_advisories`) prints advisories for
  `__init__.py` hygiene tests, HAC `flow/` `lazy_exports.json` regeneration, `_FEATURE_WORKTREE_CWD_TESTS` in
  `conftest.py`, and stale `full_suite.base_sha` vs `origin/main`.
- Related beans (`0628`, `0545`, `0648`, `0655`, `0490`, `0685`) remain linked for their separate HAC-engine and
  `slot_keeper.py` work; replay tests for every CF row live in `tests/test_launch_readiness_checks.py`.
