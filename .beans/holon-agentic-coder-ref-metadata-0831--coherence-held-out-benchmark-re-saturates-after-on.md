---
# holon-agentic-coder-ref-metadata-0831
title: "Coherence held-out benchmark re-saturates after one more fix (40/41); keep a floor of open-defect tasks"
status: completed
type: task
priority: normal
tags:
  - benchmark
  - holon-coherence
  - self-improvement
created_at: 2026-12-08T11:44:56Z
updated_at: 2026-12-08T13:57:55Z
---

## Notes

Logged by the fifth-merge self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md`). Target
repository: `holon-coherence` (`src/holon_coherence/benchmark/`), through the Holon flow.

- **Evidence:** bean `0790` (coherence `#154`, `df6a9c7c9`) added six open-defect tasks and took held-out pass@1 from
  `1.0 (35/35)` to `35/41`. Two flows later (`#155` scrubbing, `#156` tool results) the audit at `a105ef4f2` measures
  `0.97561 (40/41)`: five of the six new tasks pass after two merges, within `47 min` of the benchmark being opened up.
  The one task still failing is taken to be the defect logged as `0824` (inferred from the three defect beans
  `0822`-`0824` logged with `0790`; the benchmark report gives only the counts); when that merges the benchmark reads
  `41/41` and stops measuring anything again, which is the state `0790` was opened to end.
- **Cause:** tasks are added by a one-off bean; nothing keeps a floor of failing tasks or flags the benchmark when the
  floor is crossed.
- **Proposed change:** (1) the benchmark report carries `open_tasks` (failing on the measured commit) next to
  `pass_at_1`; (2) a fixed floor (proposed: `5` open tasks, to be confirmed by the maintainer) is checked by the audit,
  which reports `SATURATED` and names this bean when `open_tasks` is below it; (3) each coherence defect bean logged
  from now on adds its failing case to the held-out tasks before the fix is launched, so the supply follows the defects
  found. No synthetic tasks: every task is a real defect observed on `main`.
- **Expected gain:** Aspect 11 for coherence keeps a signal that can move (score `9.3` now, `9.1` when saturated).
- **Cost:** a small benchmark change in coherence plus a line in the audit script; one recurring step per defect bean.
- **Related:** `0790` (completed), `0822`, `0823` (merged), `0824` (the last open task), `0826` (coherence flows run one
  at a time until it lands).
- 2026-12-08T12:44:57Z: Readiness on coherence origin/main 3d05016 (PR #158 merged, main CI green, no open coherence PR,
  no flow worktree): throwaway detached probe measures the benchmark at 41/41 (saturated). Eight real open defects
  reproduced there and logged as fix beans 0833 (scrub_payload webhook_secret, camelCase githubToken), 0834
  (scrub_string fragment access_token, leading form password, empty-user URL password), 0835 (scrub_headers bytes
  pairs), 0836 (merge_consecutive_roles dict content) and 0837 (is_usable_host_address IPv4-mapped bridge). Discarded
  prototype of the change: benchmark 49 total, 41 passed, open_tasks 8, pass_at_1 0.836735; 2594 tests pass, typecheck
  passes, lint needs one line wrapped. Flow coh-heldout-open-task-floor (antigravity-agent/gemini-4-neon), intent
  todo/intent-0831-coh-heldout-open-task-floor.json, scope pass_at_1.py, held_out_defect_tasks.py,
  held_out_defect_handlers.py, tests/test_pass_at_1_benchmark.py, tests/test_held_out_suite_tasks.py (all five stated as
  required in the Touch Set; none is a ratchet path; whole_tree_ratchets.json has list scan_roots and ratchet_paths).
  intent-check: missing none; proposed companions held_out_tasks.py, **main**.py, held_out_suite.py not added
  (registration and CLI need no edit; listed out of scope). launch_readiness exit 0. Floor of 5 is the bean's proposal,
  not yet confirmed by the maintainer; 8 tasks added for margin. Bean ids cannot be written into target task
  descriptions (targets never name tracker ids): the task-to-bean mapping is held in beans 0833-0837. Acceptance item 2
  (audit SATURATED line and test) is a harness edit, excluded from the intent in todo/intent-coverage-0831.json.
  saturated again, 1.0 (41/41) on coherence origin/main 3d050163d after #158 (bean 0824) fixed the last failing task, 39
  min after this bean was written. Five new coherence defect beans (0833-0837) were opened at 12:44Z; adding their
  failing cases as held-out tasks before fixing them would restore the floor.
- 2026-12-08T12:49:52Z: Harness half delivered (acceptance item 2): held_out_benchmark.py reads open_tasks from the
  report (or derives total - passed) and, for a repository with a floor recorded in
  .agents/held_out_open_task_floors.json (holon-coherence: floor 5, bean 0831; --open-task-floors overrides),
  ecosystem_audit.py marks a count below the floor SATURATED with the bean, in the Held-out pass@1 snapshot row, the
  Aspect 11 signals, the JSON and on stderr. tests/test_ecosystem_audit_held_out.py covers a report at the floor (not
  saturated) and one below it (SATURATED), the file validation and an end-to-end audit run; harness suite 774 passed.
  SKILL.md documents the floor and the rule that a defect bean adds its failing held-out case before its fix flow is
  launched. Flow: Stage 1-2 done (plan P-1796733956-ANA-G4N, EV 12.17), Stage 3 admitted with no overlap (no
  ratchets-config refusal).
- 2026-12-08T12:59:56Z: Stages 1-3 done on antigravity-agent/gemini-4-neon (execution E-1796734121-ANA-G4N, 5 paths,
  2591 tests pass in the container); coherence PR #159 opened as draft. Stage 4 iteration 1 parked_quota: all three
  reviewers exited with RESOURCE_EXHAUSTED 429 'Individual quota reached', account-wide, reset 2026-12-13T10:28Z (no
  finding, no code fault). Wrapper limit-wait stopped (it was only sleeping until the reset). Per the
  maintainer-approved runner switch relayed by the coordinator on 2026-12-08, resuming from the checkpoint at Stage 4 on
  claude-agent/claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-08T13:15:56Z: Flow coh-heldout-open-task-floor completed all 5 stages: coherence PR #159
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/159), head 011a009a, ready (not draft), MERGEABLE/CLEAN,
  12/12 CI checks pass on the final head. Stage 4 consensus APPROVED 3/3 (0/0/0) at iteration 2 on
  claude-agent/claude-fable-5-2 after the checkpoint resume (no stall-budget error); Stage 5 calibration
  plans/I-1796733925-coh-heldout-open-task-floor/P-1796733956-ANA-G4N_calibration.md in the PR diff (EV predicted 12.17,
  actual 14.47). Own diff is the five scope files plus flow artefacts; no docstrings or comments added. Measured on the
  PR head in a throwaway detached worktree: total 49, passed 41, open_tasks 8, pass_at_1 0.836735; the eight failing
  tasks are exactly those of beans 0833-0837. Awaiting maintainer merge; bean stays in-progress until post-pr-merge.
  Open for the maintainer: confirm the floor of 5 (recorded in .agents/held_out_open_task_floors.json).

## Acceptance

- The coherence benchmark report states how many held-out tasks fail on the measured commit.
- The ecosystem audit prints `SATURATED` for a repository whose open-task count is below the recorded floor and names
  the open bean; a test covers a report at the floor and one below it.
- The held-out set has at least the floor of failing tasks on coherence `origin/main` when this bean closes, each one a
  real defect with its bean id in the task description, and `uv run pytest` passes in the target.

## Resolution

Delivered via [PR #159](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/159) and merged into `main`
(`c58132cf`) by the maintainer:

- **Key Architectural Deliverables**: the held-out benchmark report (`src/holon_coherence/benchmark/pass_at_1.py`)
  carries `open_tasks` next to `pass_at_1`; eight open-defect tasks were added in `held_out_defect_tasks.py` and
  `held_out_defect_handlers.py`, each a real defect reproduced on `main` (fix beans `0833`-`0837`, which stay open). The
  harness half (audit `SATURATED` line, `.agents/held_out_open_task_floors.json`,
  `tests/test_ecosystem_audit_held_out.py`) landed earlier on the harness branch.
- **Verification & Tests**: `tests/test_pass_at_1_benchmark.py` and `tests/test_held_out_suite_tasks.py` extended;
  `pr_readiness.py --record`: head `011a009a`, gates consensus=ok, calibration=ok, pipeline=ok, 12/12 merge-time CI
  checks `SUCCESS`; push-to-main CI `MAIN GREEN` on `c58132cf`. The flow's own figure on the PR head (throwaway detached
  worktree, not re-measured after the merge): total 49, passed 41, `open_tasks` 8, `pass_at_1` 0.836735.
- **Holon Flow Traversal**: all 5 stages completed (flow `coh-heldout-open-task-floor`; Stages 1-3 on
  `antigravity-agent`/`gemini-4-neon`, Stage 4 resumed on `claude-agent`/`claude-fable-5-2` after the account-wide quota
  park, consensus APPROVED 3/3 at iteration 2; Stage 5 calibration
  `plans/I-1796733925-coh-heldout-open-task-floor/P-1796733956-ANA-G4N_calibration.md`, EV predicted 12.17, actual
  14.47).
- **Still open for the maintainer**: the floor of `5` open tasks in `.agents/held_out_open_task_floors.json` is this
  bean's proposal and is not yet confirmed. Acceptance deviation: the task descriptions do not carry bean ids (target
  repositories never name tracker ids); the task-to-bean mapping is held in beans `0833`-`0837`.
