---
# holon-agentic-coder-ref-metadata-0790
title: "Coherence: add new real open-defect tasks to held-out benchmark"
status: completed
type: task
priority: normal
tags:
  - coherence
  - benchmark
  - self-improvement
created_at: 2026-12-07T00:11:20Z
updated_at: 2026-12-08T10:58:48Z
---

## Notes

Coherence PRs [#146](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/146) (bean `0762`, merge `09c9ebed`)
and [#147](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/147) (bean `0763`, merge `5cc09778`) fixed the
remaining 5 open defects on Coherence `main` (`5cc09778`), taking the held-out benchmark pass@1 to 35/35 (100%
saturation). Per the bean 0745 / 0715 rule, new verified real open-defect tasks observed on current `main` (`5cc09778`
or later) — never synthetic defects — must be added to keep held-out pass@1 below saturation.

- 2026-12-07T00:19:29Z: Fifth-merge audit (2026-12-07T00:14:33Z): ecosystem_audit.py confirmed holon-coherence@5cc09778
  reached pass_at_1 = 1.0 (35/35, up from 30/35 via COH #146 + #147), pulling COH Aspect 11 down 9.2 -> 9.1 on benchmark
  saturation.
- 2026-12-07T01:55:20Z: Fifth-merge audit (2026-12-07T01:48:29Z): holon-coherence@97201a6ed remains saturated at
  pass_at_1 = 1.0 (35/35) after COH #150 and #151; recommend prioritizing above normal to restore non-saturated eval
  signal.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): holon-coherence@20a311a78 remains saturated at
  pass_at_1 = 1.0 (35/35) after COH #152; recommend priority bump to high to restore non-saturated eval signal.
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): holon-coherence@20a311a78 remains saturated at
  pass_at_1 = 1.0 (35/35); recommend priority bump to high to restore eval signal.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): holon-coherence@20a311a78 remains saturated at
  pass_at_1 = 1.0 (35/35) with 0 new Coherence merges in window (PR #153 still OPEN); recommend priority bump to high to
  restore non-saturated eval signal.
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): confirmed holon-coherence@d64ba5740 (post COH #153)
  remains saturated at pass_at_1 = 1.0 (35/35). Recommend bump to high.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): confirmed holon-coherence@d64ba5740 remains saturated
  at pass_at_1 = 1.0 (35/35); recommend bump to high.
- 2026-12-07T20:57:42Z: Fifth-merge audit (2026-12-07T20-51-56Z): confirmed holon-coherence@d64ba5740 remains saturated
  at pass_at_1 = 1.0 (35/35) for an 8th consecutive audit; recommend bump to high.
- 2026-12-08T10:28:46Z: Flow coh-heldout-new-open-defects readied (antigravity-agent/gemini-4-neon) on coherence
  origin/main d64ba57: benchmark still 35/35; six real open defects reproduced by probe on d64ba57 and logged as beans
  0822 (scrub_payload aws_secret_access_key and github_token, scrub_string refresh_token/id_token query and URL userinfo
  password), 0823 (merge_consecutive_roles merges tool results with different tool_call_id) and 0824 (safe_int
  OverflowError on infinity). Scope: held_out_defect_tasks.py, held_out_defect_handlers.py,
  tests/test_held_out_suite_tasks.py; target 35/41 = 0.853659. intent-check: missing none; proposed companions
  held_out_suite.py, held_out_tasks.py, pass_at_1.py not added (registration needs no edit there; listed out of scope).
  launch_readiness: no overlap. Bean-logging half of acceptance item 3 is delivered in the harness by beans 0822-0824.
- 2026-12-08T10:41:03Z: Stages 1-3 done in 11 min (plan P-1796725771-ANA-G4N EV 10.04, execution E-1796725911-ANA-G4N, 3
  source/test paths, no re-plan); coherence PR #154 open, Stage 4 review iteration 1 running. Diff scan: only the three
  scope files plus flow artefacts; one # why: comment, no docstrings.
- 2026-12-08T10:48:18Z: Coherence PR #154 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/154) approved 3/3
  at review iteration 1 (0 critical, 0 important, 0 nit) and calibrated (EV predicted 10.04, actual 11.61;
  plans/I-1796725744-coh-heldout-new-open-defects/P-1796725771-ANA-G4N_calibration.md in the PR diff). Head 14e04629,
  12/12 CI checks green, MERGEABLE/CLEAN, flow 18.6 min on antigravity-agent/gemini-4-neon with no fallback, re-plan or
  resolver run. Diff: held_out_defect_tasks.py, held_out_defect_handlers.py, tests/test_held_out_suite_tasks.py plus
  flow artefacts; no docstrings, one # why: comment. Awaiting maintainer merge; close via post-pr-merge. Fix beans for
  the six scored defects: 0822, 0823, 0824.

## Acceptance

- Audit current Coherence `main` (`5cc09778` or later) to identify and verify new real open defects (never synthetic).
- Add verified open-defect tasks and handlers to the Coherence held-out benchmark so pass@1 drops below 100% saturation.
- Log or link corresponding defect beans for each newly added open-defect task, and verify `uv run pytest` passes with
  the updated benchmark suite.

## Resolution

Delivered via [PR #154](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/154) and merged into `main`
(`df6a9c7c`):

- **Key Architectural Deliverables**: six real open-defect tasks (reproduced by probe on `d64ba57`, none synthetic)
  added to the held-out benchmark in `src/holon_coherence/benchmark/held_out_defect_tasks.py` (+24) with their handlers
  in `held_out_defect_handlers.py` (+47), taking the suite from 35 to 41 tasks (intended pass@1 35/41 = 0.853659, below
  saturation; not re-measured in this post-merge run).
- **Linked defect beans**: the six scored defects stay open as fix beans `0822` (scrub_payload / scrub_string leave four
  secret shapes), `0823` (merge_consecutive_roles merges tool results with different tool_call_id) and `0824` (safe_int
  / to_int OverflowError on infinity).
- **Verification & Tests**: `tests/test_held_out_suite_tasks.py` extended (+18); `pr_readiness.py --record`: READY, head
  `14e04629`, consensus APPROVED 3/3, calibration ok, 12/12 CI checks SUCCESS at merge; `main_ci_check.py`: MAIN GREEN
  on `df6a9c7c`.
- **Holon Flow Traversal**: flow `coh-heldout-new-open-defects` completed all 5 stages (Intent -> Plan
  `P-1796725771-ANA-G4N` -> Execute `E-1796725911-ANA-G4N` -> Review Loop, 1 iteration -> Calibration
  `plans/I-1796725744-coh-heldout-new-open-defects/P-1796725771-ANA-G4N_calibration.md`, EV predicted 10.04, actual
  11.61).
