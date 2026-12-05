---
# holon-agentic-coder-ref-metadata-0706
title: "Coherence: remove all 27 unittest imports; the suite is pytest only"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T05:17:02Z
updated_at: 2026-12-05T10:06:01Z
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

## Resolution
