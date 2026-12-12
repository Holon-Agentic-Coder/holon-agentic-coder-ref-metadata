---
# holon-agentic-coder-ref-metadata-0530
title: "Add static type checker to CI, prune redundant self-doc tests, legacy shims, and root clutter"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - typing
  - clean-code
  - hygiene
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-07T11:32:41Z
---

## Problem

Despite 98.3% return type annotations, CI runs no static type checker (`mypy`/`pyright`). Meanwhile, 9 redundant
per-module `*_self_doc.py` test files duplicate `test_repo_self_doc.py`, legacy compatibility barrels and per-request
`sys.modules` probes add maintenance overhead, unused experimental modules with unclosed SQLite connections sit at the
package root, and misleading names mask metric/parity semantics.

## Evidence

- No `mypy` or `pyright` step in `.github/workflows/`.
- 9 redundant hardcoded `*_self_doc.py` files (922 LOC) duplicating `tests/test_repo_self_doc.py`.
- `src/holon_coherence/proxy/steps/_compat.py:25-67` probes `sys.modules["holon_coherence.mitm_addon"]` on every
  request; oversized re-export barrels in `cli.py:7-162`, `commands/__init__.py`, `mitm_addon.py`, `proxy/__init__.py`,
  and 10 legacy Anthropic wrappers in `payload_cleaner.py:10-17,77-137`.
- Unused experimental modules at package root: `openbrain_memory.py` (unclosed SQLite connections at lines `21,48,81`),
  `rag_indexer.py`, `ringer_orchestrator.py`.
- `src/holon_coherence/proxy/dashboard.py:6-383`: 378-line inline HTML/CSS/JS string literal.
- Overstated parity names `_check_semantic_parity` / `"100% Structural Equivalence"`
  (`ab_testing/evaluation.py:185,307-326`) that only inspect non-empty messages and final role; triple rate aliases
  (`*_tps`, `*_throughput_tps`, `*_speed_tps`) in `proxy/metrics.py:135-142`; dual CLI arg parsing (`cli.py:187-222` vs
  `commands/agents.py:390-454`).

## Proposed Change

1. Add `mypy` or `pyright` to CI and resolve any surfaced type errors.
2. Delete the 9 redundant `*_self_doc.py` test files while keeping `tests/test_repo_self_doc.py` authoritative.
3. Migrate callers off legacy re-export shims/`_compat.py` and retire `proxy/steps/_compat.py` and `payload_cleaner.py`
   legacy wrappers.
4. Move experimental modules (`openbrain_memory.py`, `rag_indexer.py`, `ringer_orchestrator.py`) into
   `holon_coherence/experimental/` (or delete if obsolete) and wrap SQLite usage in context managers.
5. Extract `proxy/dashboard.py`'s inline HTML/CSS/JS to a static asset file, rename `_check_semantic_parity` /
   `"100% Structural Equivalence"` to reflect structural validation accurately, consolidate duplicate TPS field aliases,
   and unify CLI argument parsing.

## Acceptance Criteria

- CI runs `mypy` or `pyright` with zero errors on `src/` and `tests/`.
- Zero redundant `*_self_doc.py` files remain; `_compat.py` per-request probing is removed.
- Package root contains only active core modules and `dashboard.py` loads its HTML asset cleanly.

## Notes

- Target repository: `holon-coherence` (evaluated at `HEAD 18084f3`).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- Audit refresh (`2026-11-27`, `ce39bf34d`): redundant `*_self_doc.py` files grew from `9` (`922` LOC) to `10` (`1,202`
  LOC) across `#58`–`#65`; `unittest.TestCase` migration finished in PR `#64` (`0` subclasses remain, only
  `unittest.mock` left).
- Progress (`2026-11-27`): [PR #71](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/71)
  (`coherence-parity-and-hygiene`, merge commit `f958f9a0`) merged into `main`, addressing `ab_testing/evaluation.py`,
  `openbrain_memory.py`, `rag_indexer.py`, and repo hygiene tests. Bean remains `in-progress` for remaining slices
  (e.g., `dashboard-html-asset` and CI type-checking).
- Progress (`2026-11-27`): [PR #67](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/67)
  (`coherence-dashboard-html-asset`, merge commit `63a6bf3f`) merged into `main`, extracting `proxy/dashboard.py`'s
  inline HTML/CSS/JS template into static package resource `src/holon_coherence/proxy/dashboard.html` loaded via
  `importlib.resources` (`render_dashboard_html()`) with `tests/proxy/test_dashboard.py` verification. Bean remains
  `in-progress` for CI `mypy`/`pyright`, redundant `*_self_doc.py` prune, and `_compat.py` retirement.
- Progress (`2026-11-27`): [PR #86](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/86)
  (`coherence-prune-self-doc`, merge commit `6976c7b783`, head `b92afe33`, review `APPROVED` on `eb8e443b`, Stage 5
  calibration `plans/I-1795794388-coherence-prune-self-doc/P-1795794410-ANA-G4N_calibration.md`, `10/10` CI `SUCCESS`)
  merged into `main`, deleting the 9 redundant per-module `*_self_doc.py` test files while keeping
  `tests/test_repo_self_doc.py` and updating `tests/test_scripts_self_doc.py`. Bean remains `in-progress` for CI
  `mypy`/`pyright`, `_compat.py` / legacy shim retirement, `ringer_orchestrator.py` cleanup, and CLI arg parsing.

- Progress (`2026-12-01`, flow `coherence-mypy-src-gate`, intent `I-1796084001`): parked at Stage 4 (review) after
  iteration 5. Reviewers approved 3/3 (`APPROVED`, 0 open findings) but consensus stayed blocked on R1-F1..R3-F1, a
  second `[[tool.mypy.overrides]]` that the resolver could not apply without touching `mitm_addon.py`,
  `proxy/routing.py`, `proxy/steps/_compat.py` and `proxy/wire_log.py` (outside the touch set; assumption A1 was false).
  Checkpoint kept at
  `apps/holon-coherence/flow-coherence-mypy-src-gate/.holon/flow/checkpoint-coherence-mypy-src-gate.json`; resume from
  checkpoint only after the maintainer re-scopes the four modules or the override.

- Progress (`2026-12-01`): [PR #102](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/102)
  (`coherence-mypy-src-gate`, intent `I-1796099274`, merge commit `c1bee7f0`, head `77c86182`, review `APPROVED` on
  `73d9c732`, Stage 5 calibration `plans/I-1796099274-coherence-mypy-src-gate/P-1796099296-CLA-CO5.5_calibration.md`,
  `10/10` CI `SUCCESS`) merged into `main`: pinned `mypy==2.4.1`, minimal `[tool.mypy]` with no overrides, and
  `mypy src` appended to the `lint` task run by the hygiene job; the 16 `src/` errors fixed in 9 modules. Supersedes the
  parked `I-1796084001` attempt (PR #100 closed; its branches deleted). Bean remains `in-progress`: `mypy` over
  `tests/`, removal of `_compat.py` per-request `sys.modules` probing and legacy re-export shims/`payload_cleaner.py`
  wrappers, `ringer_orchestrator.py`/`openbrain_memory.py` still at package root, and unified CLI arg parsing.

- Progress (`2026-12-04`): [PR #109](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/109)
  (`coh-typecheck-ci`, intent `I-1796361649`, merge commit `9e6d6d79`, head `db995735`, review `APPROVED` on `04313f88`,
  Stage 5 calibration `plans/I-1796361649-coh-typecheck-ci/P-1796361684-CLA-CO5.5_calibration.md`, 12/12 CI `SUCCESS`)
  merged into `main`: `[tool.mypy]` now checks `src` and `tests` (`mypy_path = "src"`, `explicit_package_bases`,
  `files`), with one shrink-only `ignore_errors` override baseline of the 26 erroring `tests`/`scripts` modules, a
  `typecheck` task, and `tests/test_typecheck_gate.py` guarding the ratchet. Bean stays `in-progress`. Remaining:
  - A dedicated `mypy` CI step (separate from the `lint` task) now that
    [PR #108](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/108) released `.github/workflows/`.
  - Shrink the 26-module `ignore_errors` baseline to zero.
  - Retire `proxy/steps/_compat.py` per-request `sys.modules` probing, legacy re-export shims and `payload_cleaner.py`
    wrappers.
  - Package-root cleanup (`ringer_orchestrator.py`, `openbrain_memory.py`) and unified CLI arg parsing.

- Progress (`2026-12-05T10:05:49Z`):
  [coherence PR #113](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/113) (`1d24d1ad6e`)
  (`coh-mypy-ci-step`, READY) merged 2026-12-05: dedicated "Type check with mypy" CI step; `lint` task no longer runs
  mypy; ignore baseline shrunk 26 -> 9 modules. Remaining: the 9 `ignore_errors` test modules
  (`tests.commands.test_start`, `test_stop`, `proxy.test_addon_pipeline_parity`, `test_ab_testing_domain`,
  `test_coherence`, `test_metrics_aggregation`, `test_mitm_addon`, `test_mitm_addon_lifecycle`, `test_mitm_addon_sse`),
  `_compat.py` probing and legacy shims, package-root cleanup.

- Progress (`2026-12-05T11:10:39Z`): flow `coh-mypy-tests-subset` launched (claude-agent/opus, coherence base `a58dc6d`,
  intent `I-1796468916`): fix the 52 mypy errors in the last 7 `ignore_errors` test modules (`test_stop`,
  `test_addon_pipeline_parity`, `test_ab_testing_domain`, `test_coherence`, `test_metrics_aggregation`,
  `test_mitm_addon_lifecycle`, `test_mitm_addon_sse`), delete the override and close the gate in
  `tests/test_typecheck_gate.py`. Touch set disjoint from the 0706 b3 and 0719 translation flows.

- Progress (`2026-12-05T11:21:38Z`):
  [coherence PR #121](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/121) (`coh-mypy-tests-subset`, head
  `75c0cfb`) READY: review APPROVED 3/3 at iteration 1 (0 findings, 0 Nits), Stage 5 calibration
  `plans/I-1796468916-coh-mypy-tests-subset/P-1796468936-CLA-CO5.5_calibration.md` in the PR diff (EV predicted -1.29,
  actual 0.03), 12/12 CI green, MERGEABLE/CLEAN. Deletes the `ignore_errors` override (0 modules ignored) and closes the
  gate in `tests/test_typecheck_gate.py`; fixes are annotations and `typing.cast`, no `type: ignore`. Awaiting
  maintainer merge. Remaining after merge: `_compat.py` probing and legacy shims, package-root cleanup, unified CLI arg
  parsing.

- Progress (`2026-12-05T11:53:52Z`):
  [coherence PR #121](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/121) merged 2026-12-05T11:46:27Z as
  `51e7096` (head `75c0cfb0`, APPROVED on `fe7e1837`, calibration
  `plans/I-1796468916-coh-mypy-tests-subset/P-1796468936-CLA-CO5.5_calibration.md`, 12/12 CI, main CI green on the sweep
  head): `ignore_errors` override deleted, so mypy runs with zero errors on `src/` and `tests/` in a dedicated CI step
  (AC 1 met; self-doc prune met by #86). Not closed: `proxy/steps/_compat.py`, `ringer_orchestrator.py` and
  `openbrain_memory.py` are still on main `cff1cd0` (AC 2 `_compat.py` probing, AC 3 package root).
- 2026-12-07T00:21:53Z: Launched Coherence slice flow coh-retire-steps-compat (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green Coherence main 5cc09778; retires proxy/steps/_compat.py per-request sys.modules
  probing and updates step imports and test patch targets.
- 2026-12-07T00:41:19Z: PR #148 (coh-retire-steps-compat) halted at Stage 4 iter 1 because
  src/holon_coherence/proxy/wire_log.py:175 still probes sys.modules.get('holon_coherence.mitm_addon') and
  tests/proxy/test_wire_log.py:189 still patches it (omitted from v1 scope); logged CF-0149 and launching v2 re-cut
  (coh-retire-steps-compat-v2, --supersedes 148).
- 2026-12-07T01:45:10Z: Post-merge: COH PR #151 (coh-retire-steps-compat-v2, merge commit e3cbfe3a) merged
  2026-12-07T01:41:21Z: deleted src/holon_coherence/proxy/steps/_compat.py and removed all per-request
  sys.modules['holon_coherence.mitm_addon'] probing across proxy/steps/ and proxy/wire_log.py, updating step/addon
  imports and test patch targets. Readiness (pr_readiness.py --record): head caa7265b (MERGED), APPROVED on 62100d13,
  Stage 5 calibrate=success (plans/I-1796604139-coh-retire-steps-compat-v2/P-1796604168-ANA-G4N_calibration.md), gates
  consensus=ok, calibration=ok, pipeline=ok, 12/12 CI SUCCESS. Bean stays in-progress: ringer_orchestrator.py /
  openbrain_memory.py package-root cleanup and unified CLI arg parsing remain.
- 2026-12-07T10:30:55Z: COH #148 closed (superseded by #151); launched Coherence flow coh-experimental-package
  (todo/intent-0530-coh-experimental-package.json) under gemini-4-neon to move openbrain_memory.py, rag_indexer.py, and
  ringer_orchestrator.py into src/holon_coherence/experimental/.
- 2026-12-07T10:35:36Z: PR #153 (coh-experimental-package) completed all 5 stages (APPROVED 3/3 on 82c36d0f, 12/12 CI
  green, calibrated EV 5.74/7.30 delta +1.56, pr_readiness READY).

## Resolution

All three Acceptance Criteria delivered across [PR #67](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/67),
[PR #71](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/71),
[PR #86](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/86),
[PR #102](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/102),
[PR #109](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/109),
[PR #113](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/113),
[PR #121](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/121),
[PR #151](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/151), and completed by
[PR #153](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/153) (`d64ba57406e6e9350ee0074db9431ff446be3d94`,
head `47ed5f92cf2135d05c31a9cddc9f199d3443ae0b`, merged `2026-12-07T11:16:08Z`; `MAIN GREEN` on `d64ba574`):

- **AC 1 (CI type checking)**: Dedicated `mypy` step runs with zero errors across `src/` and `tests/` (`#102`, `#109`,
  `#113`, `#121`).
- **AC 2 (Self-doc & `_compat.py` prune)**: Redundant `*_self_doc.py` test files removed (`#86`),
  `proxy/steps/_compat.py` deleted and per-request `sys.modules` probing removed (`#151`).
- **AC 3 (Package root & dashboard asset)**: `proxy/dashboard.py` HTML/CSS/JS extracted to static `dashboard.html`
  (`#67`), `ab_testing/evaluation.py` parity naming and SQLite handling fixed (`#71`), and unused experimental modules
  (`openbrain_memory.py`, `rag_indexer.py`, `ringer_orchestrator.py`) moved into `src/holon_coherence/experimental/`
  (`#153`, updating `src/holon_coherence/__init__.py` and tests `test_coherence.py`, `test_except_narrowing.py`,
  `test_package_root_imports.py`, `test_rag_indexer.py`, `test_settings.py`, `test_shallow_wrapper_ratchet.py`).
- **Holon Flow Traversal (#153)**: Consensus `APPROVED` (3/3) on `82c36d0f`, `12/12` CI `SUCCESS`, Stage 5 calibration
  completed (`plans/I-1796638405-coh-experimental-package/P-1796638432-ANA-G4N_calibration.md`, EV `5.74` predicted /
  `7.30` actual, delta `+1.56`, Bug EV Drag `0.00`).
- **Non-AC Note**: `commands/agents.py` flag parsing was already extracted to `commands/agent_flags.py` /
  `commands/agent_help.py` under bean `0719`; legacy `cli.py` re-exports, `payload_cleaner.py` wrappers, and
  `proxy/metrics.py` TPS aliases remain outside the 3 closed Acceptance Criteria.
