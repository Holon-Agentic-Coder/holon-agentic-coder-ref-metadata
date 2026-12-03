---
# holon-agentic-coder-ref-metadata-0692
title: "Harness: tighten measure_codebase.py typechecker regex so .mypy_cache does not false-match mypy"
status: todo
type: bug
priority: normal
created_at: 2026-12-03T23:07:51Z
updated_at: 2026-12-03T23:08:37Z
---

## Problem

`.agents/skills/ecosystem_audit/scripts/measure_codebase.py:19` defines
`_MYPY_TOOL_RE = re.compile(r"\[tool\.mypy\b|mypy")` and
`_PYRIGHT_TOOL_RE = re.compile(r"\[tool\.pyright\b|pyright|basedpyright")`. Because `mypy` has no word/path boundary,
scanning `holon-agentic-coder/pyproject.toml` matches `-name ".mypy_cache"` in the `clean` task (`pyproject.toml:28`),
causing `ecosystem_audit.py` to falsely report `static_typecheckers_configured: ["mypy"]` even though
`holon-agentic-coder` has zero `[tool.mypy]` configuration and zero `mypy`/`pyright` CI checks (`0533`).

## Proposed Change

1. Update `_MYPY_TOOL_RE` and `_PYRIGHT_TOOL_RE` in `.agents/skills/ecosystem_audit/scripts/measure_codebase.py` so
   `pyproject.toml` requires `[tool.mypy` / `[tool.pyright` (or word-bounded tool invocation excluding `.mypy_cache` /
   cache globs), and workflow matching likewise ignores cache directory names.
2. Add a regression unit test in `tests/test_ecosystem_audit.py` confirming `pyproject.toml` containing `.mypy_cache` in
   a `clean` command produces `static_typecheckers_configured == []`.

## Acceptance Criteria

- [ ] `ecosystem_audit.py` reports `static_typecheckers_configured == []` on `holon-agentic-coder` while `[tool.mypy]` /
      `[tool.pyright]` and CI `mypy`/`pyright` invocations continue to be detected.
- [ ] `uv run pytest tests/test_ecosystem_audit.py` passes.

## Notes

- Harness-side bug discovered during the `holon-agentic-coder@063d0f67d` fifth-merge ecosystem audit (see Bean `0533`
  note).

## Resolution
