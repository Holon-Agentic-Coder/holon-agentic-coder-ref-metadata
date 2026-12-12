---
# holon-agentic-coder-ref-metadata-0919
title: "Coherence: mypy runs strict (498 strict errors to 0 outside modules under concurrent change)"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - typing
created_at: 2026-12-10T10:48:28Z
updated_at: 2026-12-10T22:01:20Z
---

## Notes

Aspect 4 (Clean code, Coherence 9.4 in `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`; the rubric asks for a
strict type checker over the whole tree). On Coherence main `a835388` mypy checks `src` and `tests` with a subset of
strict flags, nothing asserts strictness, and `mypy --strict src tests scripts` reports 498 errors in 52 files.

Fix (turn 1, this bean): `strict = true`; fix every strict error outside the modules other open work holds (annotations,
typed locals, generic parameters, imports from the defining module); one override block relaxes the strict-only flags
for 50 modules (held by open COH work, held out, or whole-tree ratchet tests) and a new `tests/test_mypy_strict.py`
freezes that list so it can only shrink. Turn 2 (solo, after coh-ledger-promotion-pr, coh-agent-profile-registry and
coh-single-owner-constants merge): add `scripts` to the mypy files list, type the ratchet tests and held modules, delete
the override. The first draft edited `tests/test_typecheck_gate.py`; launch_readiness refused it (whole-tree ratchet vs
scan roots held by PR #171/#172), so the slice now avoids every ratchet file. HAC home: Coherence's own typecheck gate
(HAC 0533 is the HAC counterpart).

- 2026-12-10T10:56:10Z: Intent drafted: todo/intent-0919-coh-mypy-strict-sweep.json (slug coh-mypy-strict-sweep,
  holon-coherence), coverage todo/intent-coverage-0919-coh-mypy-strict-sweep.json. Prototype on COH main a835388 (patch
  todo/prototype-coh-mypy-strict-sweep.patch): 33 files (1 new), +545 -289, 1 concern (strict typing sweep, uniform
  mechanical). Full uv run task test 2690 passed, 9 deselected, 0 failed; ruff, ruff format, mypy (strict, no issues in
  216 files), budget check green; combined with 0920 and 0921 prototypes mypy clean and 2699 passed. launch_readiness
  --bean 0919 exit 0, No overlap; holon intent-check missing only the new test file. Touches no whole-tree ratchet file.
  Predicted EV 0.6 (COH scale), P(clean) 0.7, 1.75 slot-hours incl. 0.35 queue; F3 0.22, F4 0.15. Disjoint from 0918,
  0917, coh-ledger-promotion-pr, 0920 and 0921. Not launched.
- 2026-12-10T11:57:34Z: v2 re-cut drafted after Stage 4 halt on R2-F2 (scripts/check_no_harness_references.py outside
  scope): todo/intent-0919-coh-mypy-strict-sweep-v2.json (slug coh-mypy-strict-sweep-v2), coverage
  todo/intent-coverage-0919-coh-mypy-strict-sweep-v2.json, patch todo/prototype-coh-mypy-strict-sweep-v2.patch. Scope 35
  files (34 changed): adds scripts/check_no_harness_references.py (explicit scan_text re-export, test keeps
  checker.scan_text) and tests/test_promote_ledger_workflow.py (one typed local); override drops
  file_modes/test_single_owner_constants (R2-F1) and the five merged agent-profile/ledger-promotion modules (43
  relaxed); new test that every relaxed module exists. Prototype on COH e16dd73: mypy strict no issues in 218 files,
  ruff/format/budgets green, full suite 2736 passed, 9 deselected, 0 failed; combined with 0918/0920/0921 branch diffs
  mypy clean in 222 files. launch_readiness --bean 0919 --exclude-slug coh-mypy-strict-sweep exit 0, No overlap (only
  overlap is v1 PR #176 / flow coh-mypy-strict-sweep itself). EV 0.6, P(clean) 0.75, 1.5 slot-hours. Not launched.
- 2026-12-10T12:36:08Z: PR #177 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/177), head
  4253c65b407de361fcca6526dade903cd801dc3b, approved (3/3 reviewers, 0 open findings), calibrated
  (plans/I-1796904072-coh-mypy-strict-sweep-v2/P-1796904098-CLA-CO5.5_calibration.md), model
  claude-agent/claude-opus-5-5, MERGEABLE/CLEAN, CI green
- 2026-12-10T13:02:25Z: Merged via PR #177 (holon-coherence 709caed): turn 1 delivered (strict = true over src and
  tests, one relaxed override block, frozen-list test). Remaining for close: turn 2 (add scripts to the mypy files, type
  the ratchet tests and held modules, delete the override); acceptance item 1 not yet met over scripts. Stays
  in-progress.
- 2026-12-10T13:14:18Z: Turn 2 intent drafted: todo/intent-0919-coh-mypy-strict-sweep-final.json (slug
  coh-mypy-strict-sweep-final, holon-coherence), coverage todo/intent-coverage-0919-coh-mypy-strict-sweep-final.json,
  patch todo/prototype-coh-mypy-strict-sweep-final.patch. Prototype on COH main e25149d: 19 files, +108 -146, one
  concern (strict typing sweep). Relaxed modules 43 -> 9: stay relaxed commands.agent_help and commands.agents (held by
  flow coh-no-reexport-facades), ab_testing.turn_summary, commands.endpoints, container.docker_run_args and
  providers.anthropic (their implicit re-exports are read by files that flow holds, on main or on its branch), and
  ratchet tests test_complexity_baseline, test_module_budgets, test_typecheck_gate (whole-tree ratchets vs src/ held by
  PR #178). scripts not added to mypy files (needs test_typecheck_gate, a ratchet); scripts already strict-clean. mypy
  strict no issues in 222 files, ruff/format/budgets green (hybrid_cache 333/333), full suite 2768 passed, 9 deselected,
  0 failed; combined with PR #178 branch diff mypy clean in 223 files, suite 2775 passed. CF-0196/CF-0202: no
  cast/vars/type: ignore added; changed-helper callers named in assumption A6. launch_readiness --bean 0919 exit 0, No
  overlap, no Refused. EV 0.5 (COH scale), P(clean) 0.8, 1.25 slot-hours. Not launched.
- 2026-12-10T13:19:28Z: Turn 2 intent re-cut per coordinator: hybrid_cache.py and tests/test_hybrid_cache.py dropped
  (reserved with scrubbing and benchmark modules) and kept relaxed. Scope 17 files, +70 -107; relaxed 43 -> 11 (adds
  holon_coherence.hybrid_cache, tests.test_hybrid_cache to the 9). Prototype on COH e25149d: mypy strict no issues in
  222 files, ruff/format/budgets green, full suite 2768 passed, 9 deselected, 0 failed (suite_lock --workspace .).
  Combined with PR #178 head 36b80aea: ruff clean, mypy no issues in 223 files, suite 2775 passed. Patch and coverage
  refreshed; launch_readiness --bean 0919 exit 0, No overlap, no Refused. EV 0.45 (COH scale), P(clean) 0.8, 1.2
  slot-hours. Not launched.
- 2026-12-10T13:32:58Z: PR #180 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/180), head
  4fb2b2c114ece301b06f48f4ed2b0f04318fbdf0, approved (review loop consensus), calibrated
  (plans/I-1796908870-coh-mypy-strict-sweep-final/P-1796908901-CLA-CO5.5_calibration.md), model
  claude-agent/claude-opus-5-5, MERGEABLE/CLEAN, CI green. Turn 2 of 2: relaxed modules 43 -> 11

## Acceptance

- [ ] mypy runs with strict = true over its files and reports no issues.
- [ ] Only the modules under concurrent change (and the ratchet tests) are relaxed, in one override block whose module
      list a test freezes so it can only shrink.
- [ ] No runtime behaviour change; ruff, the module budget check and the full suite pass. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #180](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/180) and merged into `main`
(`05c447a8`), turn 2 of 2 (follows PR #177, `709caed`):

- **Key Architectural Deliverables**: `strict = true` holds over the mypy files; the relaxed override in
  `pyproject.toml` shrinks from 43 modules to the 11 held by open work or ratchet tests
  (`holon_coherence.ab_testing.turn_summary`, `commands.agent_help`, `commands.agents`, `commands.endpoints`,
  `container.docker_run_args`, `hybrid_cache`, `providers.anthropic`, `tests.test_complexity_baseline`,
  `tests.test_hybrid_cache`, `tests.test_module_budgets`, `tests.test_typecheck_gate`); `tests/test_mypy_strict.py`
  freezes that list as `RELAXED_STRICT_MODULE_ALLOWANCE`, so it can only shrink.
- **Verification & Tests**: main CI green on the merge commit (`main_ci_check.py`: MAIN GREEN; every non-macOS job on
  the merge commit passed, including unit, make, integration, hygiene, ledger-invariants, no-harness-references and
  docker-build). `pr_readiness.py --record` on head `4fb2b2c1`: consensus, calibration and pipeline gates ok.
- **Holon Flow Traversal**: intent `I-1796908870-coh-mypy-strict-sweep-final`, plan `P-1796908901-CLA-CO5.5`, execution
  `E-1796909047-CLA-CO5.5`; review verdict APPROVED; calibration success.
- **Open follow-up (not in this bean)**: adding `scripts` to the mypy files and deleting the override entry are blocked
  by the 11 held modules and the three ratchet tests; they belong to the work that releases those files.
