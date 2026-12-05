---
# holon-agentic-coder-ref-metadata-0740
title: "Flow pre-flight refuses to launch or resume a flow on a target whose main CI is red, except the main-red fix"
status: completed
type: feature
priority: high
tags:
  - self-improvement
  - harness
  - flow
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T11:58:04Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

- Between 10:05Z and 11:06Z on 2026-12-05, with HAC `main` red (bean 0727, fix PR #597 open), five HAC flows were
  launched or resumed: 0478 `hac-reviewers-skip-ci-wait`, 0702 `hac-resolver-flaky-rerun`, 0715
  `hac-heldout-open-defects`, 0717 `hac-touchset-prose-bullets`, 0723 `hac-supersede-pr-admission` (0722 the same,
  CF-0121).
- Each Stage 3 executor saw the red collection error and patched `flow_export_map.py` and
  `tests/flow/review/test_loop_modules.py` outside its touch set. Executor turns: 2776.8 s, 2953.4 s, 2972.8 s, 2238.6
  s, 3213.6 s (**236 min**), then re-plans of 484.7, 145.4, 166.9, 185.8 and 191.2 s (**19.6 min**), then Stage 3
  admission refused every one on overlap with #597 (`todo/flow-hac-*.log`, 11:02Z to 11:06Z). All five parked.
- CF-0121, CF-0122, CF-0124, CF-0125, CF-0126, CF-0127: six coordinator-failure rows in one hour for the same cause.
- `post-pr-merge` Step 1b (`main_ci_check.py`, bean 0726) prints `HOLD LAUNCHES: <repo>`, but that is prose for the
  coordinator; nothing enforces it, and it says "new flow" so resumes are not covered.

### Proposed change

In `run_holon_flow.py` pre-flight (launch and `--checkpoint` resume), read the latest push-to-`main` CI of the target
(reuse `main_ci_check.py`). When it is red, refuse with exit 2 and the failing jobs, unless the intent is marked as the
main-red fix (for example `--main-red-fix <bean>` matching the open critical bean). Pending CI waits (bounded) or
refuses. Engine-side companion: 0735 (tell the executor which failures are pre-existing).

### Acceptance

- A launch or resume against a red target `main` exits non-zero before Stage 1 with the failing jobs named.
- The main-red fix flow still launches; a green or recovered `main` launches normally.
- pytest covers red, green, pending and the fix-flow exemption; registered in `.agents/invariants.yml`.

### Gain and cost

Gain: about 256 min of executor and planner time in this one incident, five parked flows and six CF rows. Cost: one `gh`
call per launch and a small pre-flight function with tests.

## Resolution

Done in the harness. New `.agents/skills/holon_flow/scripts/flow_main_ci.py` reads the target's `origin` GitHub repo,
the head of `main` and its check runs through `main_ci_check.settled_ci`. `run_holon_flow.py` runs it as step
`preflight:main-ci` before any worktree is made, for launches and resumes alike (`--checkpoint`, `--from-stage`): red
exits 2 naming the failing jobs; pending after 600 s exits 2; unreadable CI fails closed. `--main-red-fix <bean>`
exempts only a flow whose bean is open and `critical`. Registered as `flow-refuses-red-target-main` in
`.agents/invariants.yml`; tests in `tests/test_flow_main_ci.py` (failed before: module missing). Live check: HAC `main`
`9935ff18` is refused (5 failing jobs), coherence `main` passes. Documented in the holon_flow and post_pr_merge skills.
