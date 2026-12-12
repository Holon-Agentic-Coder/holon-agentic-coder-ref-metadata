---
# holon-agentic-coder-ref-metadata-0706
title: "Coherence: remove all 27 unittest imports; the suite is pytest only"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:17:02Z
updated_at: 2026-12-05T12:33:39Z
---

## Notes

The 2026-12-04T02:53:39Z ecosystem audit counts 27 `unittest` imports in holon-coherence (HAC is at 0 after bean 0176),
holding coherence Verification at 8.6.

## Acceptance

- No `unittest` import or `unittest.TestCase` subclass remains in holon-coherence; tests use plain pytest functions,
  fixtures and `monkeypatch`/`pytest-mock`.
- A hygiene test fails on any `unittest` reference in tracked files (ledgers, `plans/`, `executions/` excluded).
- Test count does not drop; `uv run pytest` is green.

## Progress

- Progress (`2026-12-04`): [PR #110](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/110)
  (`coh-pytest-only`, intent `I-1796361580`, merge commit `63993a5b`, head `4f0975bb`, review `APPROVED` on `6763c4cf`,
  Stage 5 calibration `plans/I-1796361580-coh-pytest-only/P-1796361615-CLA-CO5.5_calibration.md`, 12/12 CI `SUCCESS`)
  merged into `main`: 12 test modules (proxy unit tests and small root-level tests) migrated off `unittest.mock` to pure
  pytest, plus the ratcheting guard `tests/test_no_unittest_references.py` (shrink-only allowlist; provenance paths
  excluded). Bean stays `in-progress`. Remaining:
  - Migrate the 16 allowlisted files: `docs/methods/openbrain_memory.md`, `tests/commands/conftest.py`,
    `tests/commands/test_ab_test.py`, `tests/commands/test_agents.py`, `tests/commands/test_ca.py`,
    `tests/commands/test_docker_ops.py`, `tests/commands/test_endpoints.py`, `tests/commands/test_metrics.py`,
    `tests/commands/test_runner.py`, `tests/commands/test_start.py`, `tests/commands/test_start_web.py`,
    `tests/commands/test_web_token.py`, `tests/test_cli.py`, `tests/test_coherence.py`, `tests/test_mitm_addon.py`,
    `tests/test_proxy_lifecycle.py`; shrink the allowlist to empty as each lands.
  - Consolidate the duplicated `_Recorder` test helper (now defined in `tests/test_build_image.py`,
    `tests/test_pre_commit_check.py` and `tests/commands/test_stop.py`) into one shared fixture.
- Progress (`2026-12-05T10:05:49Z`):
  [coherence PR #112](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/112) (`73d257d10e`)
  (`coh-pytest-only-b2`, READY) merged 2026-12-05: 10 more test modules plus `docs/methods/openbrain_memory.md` migrated
  off unittest, shared `tests/recorder.py` Recorder replaces three `_Recorder` copies, allowlist shrunk to 5. Remaining
  (final batch, `todo/intent-0706-coh-pytest-only-b3.json`): `tests/commands/test_docker_ops.py`,
  `tests/commands/test_runner.py`, `tests/commands/test_start.py`, `tests/test_cli.py`, `tests/test_proxy_lifecycle.py`.
  The never-started `flow-coh-pytest-only-b3` worktree (at stale `63993a5`, no commits, no checkpoint) was removed;
  relaunch from current main.
- Progress (`2026-12-05T10:27:50Z`):
  [coherence PR #118](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/118) (`a58dc6dd`, bean 0711) split
  `tests/commands/test_start.py` (974L to 139L) and moved its `unittest.mock` use verbatim into three new modules, so
  the allowlist on main now holds 8 files: `tests/commands/test_docker_ops.py`, `tests/commands/test_runner.py`,
  `tests/commands/test_start.py`, `tests/commands/test_start_docker_diagnostics.py`,
  `tests/commands/test_start_host_wiring.py`, `tests/commands/test_start_proxy_ready.py`, `tests/test_cli.py`,
  `tests/test_proxy_lifecycle.py` (about 150 mock call sites in the start modules to move to `monkeypatch`). Batch b3 is
  unblocked (no open coherence PR holds these files), but `todo/intent-0706-coh-pytest-only-b3.json` is stale: it lists
  5 files, assumes `test_start.py` is 974L and plans a `start_fakes.py`; re-scope it to the 8 files (and
  `tests/mitm_addon_doubles.py` only if needed) before launch. Bean 0711 closes when b3 lands.
- Progress (`2026-12-05T11:06:46Z`): b3 split into two sequential flows. b3-start (`coh-pytest-only-b3-start`, intent
  `I-1796468715`, claude-agent/opus) launched on main `a58dc6d` for `tests/commands/test_start.py`,
  `test_start_docker_diagnostics.py`, `test_start_host_wiring.py`, `test_start_proxy_ready.py`, `test_docker_ops.py`
  (105 tests collected before; full suite 2140/2148), shrinking the allowlist to 3. b3-final (`test_runner.py`,
  `tests/test_cli.py`, `tests/test_proxy_lifecycle.py`, 152 tests, empties the allowlist) launches after b3-start
  merges, since both edit the guard file.
- Progress (`2026-12-05T11:20:51Z`): b3-start done:
  [coherence PR #120](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/120) (`coh-pytest-only-b3-start`, head
  `50099b5`) APPROVED 3/3 in review iteration 1 with 0 critical/important/nit findings, Stage 5 calibration
  `plans/I-1796468715-coh-pytest-only-b3-start/P-1796468736-CLA-CO5.5_calibration.md` in the PR diff, CI 12/12 green,
  MERGEABLE/CLEAN; awaiting maintainer merge. Collected tests: 5 modules 105 before / 105 after, full suite 2140/2148
  before / 2140/2148 after; allowlist 8 to 3. Next: once #120 merges, launch b3-final from
  `todo/intent-0706-coh-pytest-only-b3-final.json` (copy `todo/intent-coverage-0706-b3-final.json` over
  `todo/intent-coverage-0706.json` first; re-measure the 152-test floor on the new main). Bean 0711 closes when b3-final
  lands.

- Progress (`2026-12-05T11:53:52Z`):
  [coherence PR #120](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/120) merged 2026-12-05T11:46:09Z as
  `eb322c1` (head `50099b5e`, APPROVED on `9662505a`, calibration
  `plans/I-1796468715-coh-pytest-only-b3-start/P-1796468736-CLA-CO5.5_calibration.md`, 12/12 CI, main CI green on the
  sweep head). Allowlist on main is now 3: `tests/commands/test_runner.py`, `tests/test_cli.py`,
  `tests/test_proxy_lifecycle.py`. Not closed: b3-final (`todo/intent-0706-coh-pytest-only-b3-final.json`) is unblocked
  and empties the allowlist.

- Progress (`2026-12-05T11:57:50Z`): b3-final launched (flow `coh-pytest-only-b3-final`, claude-agent/claude-opus-5-5,
  intent branch `I-1796471744-coh-pytest-only-b3-final/_`) on coherence main `cff1cd0` (#125; main CI green).
  Re-measured in the flow worktree: 3 modules 152 tests, full suite 2173/2181; intent floor updated from a58dc6d to
  cff1cd0. Bean 0711 closes when this lands.

- Progress (`2026-12-05T12:18:07Z`): b3-final
  [coherence PR #127](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/127) APPROVED 3/3 at review iteration
  2 (iteration 1: 2 Nits R1-F1, R3-F1, both applied by the resolver) and calibrated
  (`plans/I-1796471744-coh-pytest-only-b3-final/P-1796471769-CLA-CO5.5_calibration.md` in the PR diff; EV predicted
  -1.25, actual -0.56). Head `1f56dc7`, 12/12 CI green, MERGEABLE/CLEAN; awaiting maintainer merge. ALLOWLIST is an
  empty frozenset; collected tests: 3 modules 152 before / 152 after, full suite 2173/2181 before / after; 3 modules
  2012 to 1882 lines. On merge close this bean and bean 0711.

## Resolution

Delivered in four batches: [coherence PR #110](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/110)
(`63993a5b`), [coherence PR #112](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/112) (`73d257d10e`),
[coherence PR #120](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/120) (`eb322c1`) and the final batch
[coherence PR #127](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/127), merged into `main` (`2695b18`,
2026-12-05T12:28:37Z; head `1f56dc7a`, review `APPROVED` on `235f125b`, 12/12 CI `SUCCESS`):

- **Key Architectural Deliverables**: `tests/commands/test_runner.py`, `tests/test_cli.py` and
  `tests/test_proxy_lifecycle.py` moved off `unittest.mock` to pytest `monkeypatch`/fixtures;
  `tests/test_no_unittest_references.py` `ALLOWLIST` is now an empty `frozenset()`, so no tracked file (ledgers,
  `plans/`, `executions/` excluded) references `unittest`.
- **Verification & Tests**: no test lost (3 modules 152/152, full suite 2173/2181 before and after); the guard fails on
  any new `unittest` reference and on stale allowlist entries.
- **Holon Flow Traversal**: all 5 stages done (consensus 3/3 at iteration 2, both Nits applied; Stage 5 calibration
  `plans/I-1796471744-coh-pytest-only-b3-final/P-1796471769-CLA-CO5.5_calibration.md`). Main CI green on sweep head
  `5b3e6efd`; flow branches pruned (PRUNED CLEAN).
