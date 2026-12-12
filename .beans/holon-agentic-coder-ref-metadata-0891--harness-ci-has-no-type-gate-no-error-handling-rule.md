---
# holon-agentic-coder-ref-metadata-0891
title: "Harness return typing is 83.4% with no type checker: 144 untyped functions to 0 with a mypy gate"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:31:40Z
updated_at: 2026-12-10T06:43:40Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- 722 of 866 harness functions have a return type (83.4%); no `mypy` or `pyright` configured; 60 `sys.exit` calls, 8
  direct env reads. HAC and Coherence: 100% with a mypy gate.

### Port or patch

Patch: typing is mechanical, survives a port unchanged, and the gate protects the harness until bean 0887's port lands.

### Size: large increments

144 untyped functions to 0 in at most two turns: turn 1 types `.agents/scripts/` and lands `mypy` in pre-commit and
`Test - Hygiene` with a baseline (144 to under 50); turn 2 types `.agents/skills/*/scripts/` and `tests/` and drops the
baseline (to 0).

## Acceptance

- [x] 100% of harness functions have a return type.
- [x] `mypy` runs over `.agents/` and `tests/` in pre-commit and `Test - Hygiene` and passes with no baseline file.

## Resolution

Done in one turn (both planned turns at once), no baseline.

- Return typing: 1,036 of 1,904 harness functions untyped (source and tests; 144 of 866 in source by the audit's count)
  to 0 of 2,297 (the splits of 0890/0894 added functions). 767 trivial returns came from ruff's ANN autofix; the rest,
  plus parameter annotations on public functions, fixtures and fakes, were typed by hand. New shared types:
  `timestamps.LineTimes`/`BeanEntry`, `post_merge_prune_intents.PullSource`, `host_power.PowerHolder`.
- mypy: 156 errors (with `check_untyped_defs`) to 0 over 164 files, no `# type: ignore` added. A few real type faults
  were fixed on the way (`run_holon_flow.parse_intent_file` declared `dict[str, str]` for JSON with booleans,
  `limit_reset.describe`'s registry type, impossible non-matches raising `ValueError` instead of `AttributeError`).
  Flow-used scripts changed by annotation only; `--help` of the flow and commit scripts is byte-identical.
- Gates: `[tool.mypy]` in `pyproject.toml` (`files = [".agents", "tests"]`, `check_untyped_defs`, mypy in the dev
  group); `Test - Hygiene` runs `uv run mypy`; ruff selects `ANN201`, `ANN202`, `ANN204`, `ANN205`, `ANN206`;
  `staged_validation.py` runs mypy (`--follow-imports=silent`) on staged harness Python and `check_code_shape.py` fails
  on a missing return annotation in a staged blob, so the pre-commit hook and `harness_commit.py` refuse untyped or
  ill-typed code. Tests: `tests/test_type_gate.py`; registered as the `typed-harness` invariant. 1,039 tests pass.
