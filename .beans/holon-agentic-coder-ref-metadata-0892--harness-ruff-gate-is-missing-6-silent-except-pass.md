---
# holon-agentic-coder-ref-metadata-0892
title: "Harness ruff gate is missing: 6 silent except-pass, 11 broad catches and 1 unittest import to 0"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:32:52Z
updated_at: 2026-12-10T06:00:35Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- 6 silent `except ...: pass` and 11 broad `except Exception` in harness Python (0 bare); 1 `unittest` import in
  `tests/test_ecosystem_audit.py` against the `uv run pytest` only rule. HAC and Coherence: 0 silent, 0 unittest.
- The harness ruff config does not enable `BLE`, `S110`, `S112` or a `TID251` ban on `unittest`.

### Port or patch

Patch: a config change plus small fixes; each fixed handler ports unchanged.

### Size: large increments

One turn: turn the rules on fail-closed and fix all 18 findings (18 to 0).

## Acceptance

- [x] ruff `BLE001`, `S110`, `S112` and `TID251` (banned `unittest`) are on for `.agents/` and `tests/`.
- [x] 0 silent `except ...: pass`, 0 `unittest` imports; every broad catch is narrowed or carries a `# why:`.

## Resolution

One turn, fail-closed from the start (18 findings to 0).

- Silent `except ...: pass` 6 to 0 (`clean_workspace.py` 3, `bean_progress.py`, `flow_base_ci.py`,
  `run_holon_flow._notify_outcome`), each now a `contextlib.suppress` with the same behaviour.
- Broad catches 11 to 8, every one narrowed or carrying a `# why:`: `clean_workspace.run_cmd` narrowed to
  `(OSError, subprocess.SubprocessError, ValueError)`, `limit_reset._zone` to `(KeyError, ValueError, OSError)`; the
  rest (`run_holon_flow.py` 6, `runner_image.registry_reachable`, `harness_commit` re-raise) keep their behaviour with a
  `# why:` (the flow scripts change only by refactor while flows run).
- `unittest` imports 1 to 0: `tests/test_clean_workspace.py` uses `monkeypatch` with `tests/call_stub.py`.
- Gates: `pyproject.toml` selects `BLE`, `S110`, `S112`, `TID251` (bans `unittest` and `unittest.mock`), run by the
  `Test - Hygiene` ruff step; `.agents/scripts/check_code_shape.py` fails on any `except ...: pass` (typed ones too,
  which ruff's untyped S110 misses), run on staged blobs by `staged_validation.py` (pre-commit hook and
  `harness_commit.py`) and over the tree by `tests/test_check_code_shape.py`; registered as the
  `explicit-error-handling` invariant.
