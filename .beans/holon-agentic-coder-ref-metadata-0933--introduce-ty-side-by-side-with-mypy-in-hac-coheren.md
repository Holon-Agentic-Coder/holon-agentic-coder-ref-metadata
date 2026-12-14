---
# holon-agentic-coder-ref-metadata-0933
title: "Introduce ty side by side with mypy in HAC, Coherence and the harness, then retire mypy once ty is clean"
status: completed
type: task
priority: normal
created_at: 2026-12-10T22:25:23Z
updated_at: 2026-12-13T21:43:03Z
---

## Notes

Maintainer decision 2026-12-10: keep mypy; add Astral's ty (1.0, 1 Dec 2026) beside it in every repo (HAC, Coherence,
harness). Both run in lint and CI. Once ty reports no errors and is a blocking gate, mypy is removed in a later slice
(maintainer confirmed 2026-12-10: remove mypy, not ty). This is the first use of the compatibility principle: a new tool
lands beside the old one, both pass, then the old one retires.

HAC home: the lint and typecheck tasks, CI workflow and typing ratchet tests of each repo.

- 2026-12-10T22:31:14Z: Harness slice (ty side by side with mypy): ty==1.4.0 pinned in the dev group; [tool.ty] mirrors
  mypy (src.include = mypy files, environment.extra-paths = mypy_path, python 3.12, terminal.error-on-warning = true, no
  rules disabled). ty runs beside mypy in the pre-commit staged check (staged_validation.run_ty, --error-on-warning) and
  the Test - Hygiene workflow (uv run ty check --error-on-warning); tests/test_type_gate.py pins both. First run: 33
  diagnostics (17 errors, 16 warnings); now 0, mypy unchanged and clean. Fixes, no suppressions added: 14
  @contextmanager returns Iterator[X] -> Generator[X] (deprecated overload); main_ci_check_runs redundant '' fallback
  dropped; new_bean tests the rendered tag lines, not a maybe-lazy Iterable; post_merge_prune_intents matches only on a
  non-empty prefix (no str|Match union); run_holon_flow reconfigures only io.TextIOWrapper streams; test helpers take
  Mapping/annotated dicts instead of invariant dict mismatches. Removed 3 mypy ignores ty flagged (run_holon_flow
  union-attr, test_bean_progress arg-type by widening blocked_by to object, test_suite_lock arg-type by
  dataclasses.replace). Suppressions: none. HAC home: each repo's lint/typecheck task, CI workflow and typing ratchet
  tests.
- 2026-12-10T22:32:38Z: Coherence slice drafted (coh-ty-beside-mypy): ty==1.4.0 measured on coh main 9ec514a = 39
  diagnostics in 17 files (31 errors, 8 warnings: invalid-argument-type 22, invalid-assignment 3, missing-attribute 3,
  incompatible-method-override 2, no-matching-overload 1, deprecated 6, redundant-cast 2). Prototype fixes all in code
  across 22 files (+134 -71): ty blocking with error-on-warning, mypy untouched and clean, 8 mypy-coded ignores removed,
  none added; one suppression: hybrid_cache.py deprecated (reserved module). Task typecheck-ty, Makefile lint and
  hygiene CI step beside mypy; tests/test_ty_gate.py pins ty==1.4.0. Full suite 2783 passed. Readiness: only blocker is
  overlap with coh PR #181 (pyproject.toml, README.md, ratchet hold). EV 0.55, P(clean) 0.8. Intent
  todo/intent-0933-coh-ty-beside-mypy.json, prototype todo/prototype-coh-ty-beside-mypy.patch.
- 2026-12-10T22:38:04Z: HAC ty-beside-mypy intent drafted (todo/intent-0933-hac-ty-beside-mypy.json, slug
  hac-ty-beside-mypy; prototype todo/prototype-hac-ty-beside-mypy.patch, 26 files). ty==1.4.0 on main: 509 diagnostics
  in 119 files (invalid-type-form 460 from one type[Any] class decorator on FlowContext; invalid-argument-type 16,
  missing-union-attribute 11, deprecated 11, missing-attribute 3, not-callable 3, invalid-assignment 2,
  not-subscriptable 1, invalid-explicit-return 1, redundant-cast 1). On PR #787 head (mypy baseline to 0) plus the
  generic decorator: 29 in 20 files, all fixed in code; 2 per-line suppressions with why (context.py **init** patch,
  pr_patch_paths escape_decode stub mismatch). ty blocking in lint (before mypy) and a hygiene CI step;
  error-on-warning; mypy untouched. Prototype on 8101cbb65: full suite 14981 passed/10 skipped (127 s, suite lock), lint
  green. Readiness: only refusal is the pyproject.toml overlap with PR #787, which this slice depends on; launch after
  #787 merges. EV 45, P(clean) 0.80. Not launched.
- 2026-12-10T22:43:05Z: Acceptance 'A check fails when the repos' ty pins differ' delivered in 8a5f952:
  .agents/scripts/check_ty_pins.py reads the ty pin from the harness pyproject.toml and each target's freshly fetched
  origin/main:pyproject.toml via git -C apps/<repo>/.git (no main worktree checkout); fails on differing pins, a
  non-'==' pin, a repo pinning ty twice, or an unreadable pyproject (fail closed); a repo without ty is 'TY NOT YET
  ADOPTED' and passes (compatibility principle). Wired as post-pr-merge Step 1d beside the other cross-repo check
  (check_required_checks, Step 1c), since harness CI has no target checkouts and pre-commit should not fetch. Invariant
  one-ty-version-across-repos (enforced, on-demand). Today: harness ty==1.4.0, HAC and coh not yet adopted. Tests:
  tests/test_check_ty_pins.py (15); full harness suite 1174 passed.
- 2026-12-10T23:13:31Z: HAC ty-beside-mypy re-cut on main 48138c586 (after #787/#788/#789): ty==1.4.0 = 492 diagnostics
  in 113 files (invalid-type-form 463, deprecated 11, invalid-argument-type 10, missing-union-attribute 5,
  redundant-cast 1, not-callable 1, missing-attribute 1); 29 in 20 files after the generic FlowContext decorator. Same
  design (2 per-line suppressions with why, ty blocking beside mypy, test_ty_gate.py pins ty==1.4.0) plus one new fix:
  intent_prototype_patch.apply_patch takes Sequence[str] (LiteralString list variance, from #788). 27 files. Prototype
  full suite via suite_lock: 15097 passed/10 skipped (139 s); lint green (ty clean, mypy clean in 492 files). Readiness
  with --prototype: pass, no open-PR overlap. EV 45, P(clean) 0.80. Not launched.
- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z state: harness done (3295da7 ty 1.4.0 beside mypy in pre-commit and
  CI, 22:33Z; 8a5f952 check_ty_pins). Coherence: intent-0933-coh-ty-beside-mypy drafted 22:32Z, not launched. HAC: first
  launch refused at the driver's pre-flight for a stale prototype (CF-0208); re-cut intent-0933-hac-ty-beside-mypy
  drafted 23:13Z (27 files, clears 492 ty diagnostics) and launched 23:15:05Z; it states no compatibility or retirement
  condition in its assumptions or constraints and still passes the compatibility check (bean 0934). Gap:
  ecosystem_audit's static_typecheckers_configured knows only mypy and pyright (measure_codebase_supply_chain.py), so
  the harness reports typecheckers=[mypy] although ty gates it; add ty detection before any repo retires mypy, or Aspect
  4 reads as no type checker. Also noted: mypy pins differ (HAC mypy==1.19.1, Coherence mypy==2.4.1). HAC home: each
  repo's pyproject.toml and CI; the audit detector moves with the audit port (0887).
- 2026-12-10T23:45:38Z: PR #793 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/793), head
  d71125dfe22eab5897878f9667ef9c3f7bc1b7ee, review approved (consensus), calibrated
  (plans/I-1796944528-hac-ty-beside-mypy/P-1796944559-CLA-CO5.5_calibration.md), CI all pass, MERGEABLE/CLEAN, model
  claude-opus-5-5 via claude-agent
- 2026-12-11T00:09:17Z: PR #793 merged into main (f31c0f20): HAC ty==1.4.0 dev pin and ty check run in test-hygiene
  beside mypy. Remains: harness/coherence pin-match check outcome, per-finding resolution list, coherence slice, and
  mypy removal later slice; bean stays open.
- 2026-12-11T00:21:05Z: Re-cut as coh-ty-beside-mypy-v2 on Coherence main d568ad7 (v1 retired: worktree removed, local
  and remote I-1796947537-coh-ty-beside-mypy/* and flow-coh-ty-beside-mypy branches deleted, diff saved to
  todo/retired-coh-ty-beside-mypy-v1.patch). Fresh ty 1.4.0 measurement with --python .venv over mypy's files (src,
  tests, scripts): 40 diagnostics in 18 files (32 errors, 8 warnings), the 40th being scripts/ci_timing_verdict.py:113
  missing-attribute on the test_offenders.**test** marker. v2 adds scripts/ci_timing_verdict.py and
  scripts/ci_timing_gate.py to scope, renames test_offenders to slow_test_offenders (also in
  tests/test_ci_timing_gate.py) and deletes the marker and its ignore; ty include = [src, tests, scripts]. Prototype (24
  files, +200 -84, 9 type: ignore removed, none added): ty 'All checks passed!', mypy no issues in 239 files, ruff, lint
  and uv lock --check pass, full suite 2849 passed, 9 deselected under suite_lock. launch_readiness --bean 0933 exit 0,
  no overlap, no Refused. Intent todo/intent-0933-coh-ty-beside-mypy-v2.json, prototype
  todo/prototype-coh-ty-beside-mypy-v2.patch, coverage todo/intent-coverage-0933-coh-ty-beside-mypy-v2.json. Not
  launched.
- 2026-12-13T11:23:57Z: HAC flow running (epoch I-1797160751? see flow-hac-ty-beside-mypy.log); coh re-cut epoch v3 flow
  completed with PR #185 all-green draft awaiting review
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z: HAC #793 merged (f31c0f20); COH PR #184 unmergeable due to CF-0216
  trailers; COH PR #185 (coh-ty-beside-mypy-v3) open and approved/calibrated; HAC intent-0933 re-ran unnecessarily on
  2026-12-13T11:18:54Z (693.7 s wasted, tracked in bean 0943); ecosystem_audit.py still reports typecheckers=[mypy] for
  both HAC and harness.
- 2026-12-13T13:55:03Z: PR #185 (753b608a) merged; TY PIN OK across harness, HAC, Coherence; only later mypy-retirement
  slices remain (bean 0933 kept open until mypy is fully removed).
- 2026-12-13T14:13:55Z: ecosystem_audit now detects ty in measure_codebase_supply_chain.py (_TY_TOOL_RE matching
  [tool.ty] and word-bounded ty invocations while ignoring .ty_cache); verified static_typecheckers_configured=['mypy',
  'ty'] across holon-agentic-coder, holon-coherence, and holon-agentic-coder-ref-metadata (unit tests in
  tests/test_ecosystem_audit.py).
- 2026-12-13T15:29:04Z: Harness mypy-retirement slice: removed mypy>=1.13 and [tool.mypy] from pyproject.toml (updated
  uv.lock), removed mypy step from .github/workflows/test-hygiene.yml (and .github/workflows/README.md), removed
  run_mypy from .agents/scripts/staged_validation.py (keeping run_ty blocking with --error-on-warning), and updated
  tests/test_type_gate.py and .agents/invariants.yml so ty==1.4.0 is the sole blocking type checker in the harness; HAC
  and Coherence mypy-retirement slices still remain.
- 2026-12-13T20:12:36Z: HAC PR #806 (hac-retire-mypy-v2, head 700d46f7) READY: 3/3 APPROVED (0/0/0), calibrated
  (Predicted EV 62.87 / Actual 55.07), 18/18 CI green, MERGEABLE/CLEAN, certified in 5-PR HAC batch #802 #803 #804 #806
  #807 on origin/main 08bafd21. Closes 0933 once both #806 and Coherence #186 merge.

## Acceptance

- ty is pinned to the same exact version (ty==1.4.0) as a dev dependency, with config in pyproject.toml, in HAC,
  Coherence and the harness (maintainer, 2026-12-10); mypy stays unchanged.
- A check fails when the repos' ty pins differ.
- `uv run task lint` (or the repo's equivalent) and CI run ty beside mypy; ty reports no errors and fails the gate on
  any new error.
- Every ty finding fixed or suppressed is listed with its reason; no blanket ignores.
- A later slice removes mypy only after ty is blocking and clean in that repo, as the maintainer confirmed (2026-12-10).

## Resolution

Completed across all three repositories (`holon-agentic-coder-ref-metadata`, `holon-agentic-coder`, and
`holon-coherence`) with `ty==1.4.0` pinned identically as the sole blocking type checker and `mypy` retired:

- **Harness (`holon-agentic-coder-ref-metadata`)**:
  - Landed `ty==1.4.0` side by side with `mypy` in `3295da7` and cross-repo pin guard `.agents/scripts/check_ty_pins.py`
    in `8a5f952`.
  - Retired `mypy` in `b9ad892` (`pyproject.toml`, `uv.lock`, `.github/workflows/test-hygiene.yml`,
    `.agents/scripts/staged_validation.py`, `tests/test_type_gate.py`, `.agents/invariants.yml`).
- **HAC (`holon-agentic-coder`)**:
  - Side-by-side adoption delivered via [PR #793](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/793)
    (`f31c0f20`).
  - `mypy` retired via [PR #806](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/806)
    (`hac-retire-mypy-v2`, merged `9a3ffbaf041c0e5c6c9a9249666476cc41a6b486`): removed `mypy==1.19.1` and `[tool.mypy]`
    from `pyproject.toml`, updated `uv.lock`, removed `Type check with mypy` from `.github/workflows/test-hygiene.yml`,
    updated `README.md` and `apps/sandbox-executor/tests/test_ty_gate.py`, and deleted
    `apps/sandbox-executor/tests/test_typecheck_gate.py`.
  - `pr_readiness.py 806 --repo Holon-Agentic-Coder/holon-agentic-coder --record`: head
    `700d46f73ecc4f15ec2a83f00baa8266dda7ecd1`, consensus `APPROVED` on `1e2bc64c`, 18/18 CI `SUCCESS`, Stage 5
    calibration `calibrate=success` (`plans/I-1797186884-hac-retire-mypy-v2/P-1797186921-PIA-Q3AOM_calibration.md`).
  - `intent_coverage.py --bean 0933 --check-closure --pr 806 --slug hac-retire-mypy-v2` exited `0`.
- **Coherence (`holon-coherence`)**:
  - Side-by-side adoption delivered via [PR #185](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/185)
    (`753b608a`).
  - `mypy` retired via [PR #186](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/186) (`coh-retire-mypy-v2`,
    merged `8ca0908094c64fa1aad7f626b2277acee26cda74`): removed `mypy==2.4.1`, `typecheck` task, and `[tool.mypy]` from
    `pyproject.toml`, updated `uv.lock`, `Makefile`, `.github/workflows/test-hygiene.yml`, `README.md`,
    `.github/workflows/README.md`, `holon-config/hygiene/whole_tree_ratchets.json`,
    `tests/test_whole_tree_ratchets_registry.py`, and `tests/test_ty_gate.py`, and deleted `tests/test_mypy_strict.py`
    and `tests/test_typecheck_gate.py`.
  - `pr_readiness.py 186 --repo Holon-Agentic-Coder/holon-coherence --record`: head
    `20373f57e5129fd3c9ce4677ce6d471e5a53336a`, consensus `APPROVED` on `ae19f749`, 12/12 CI `SUCCESS`, Stage 5
    calibration `calibrate=success` (`plans/I-1797177141-coh-retire-mypy-v2/P-1797177160-PIA-Q3AOM_calibration.md`).
- **Cross-Repo Pin Verification**: `uv run python .agents/scripts/check_ty_pins.py` confirmed `TY PIN OK: ty==1.4.0`
  across harness, `holon-agentic-coder`, and `holon-coherence`.
