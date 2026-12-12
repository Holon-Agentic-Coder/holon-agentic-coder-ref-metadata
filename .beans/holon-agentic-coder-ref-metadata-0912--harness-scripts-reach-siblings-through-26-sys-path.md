---
# holon-agentic-coder-ref-metadata-0912
title: "Harness scripts reach siblings through 26 sys.path inserts and 76 noqa E402: make them importable packages"
status: todo
type: task
priority: normal
tags:
  - harness
  - code-quality
created_at: 2026-12-10T07:11:16Z
updated_at: 2026-12-10T07:11:16Z
---

## Notes

Found by the 2026-12-10T07:06:42Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`, harness
Aspects 3 and 4).

After the 0890-0895 wave the harness has max CC 15 outside `run_holon_flow.run_flow` (66, ported by 0887), but its
`noqa` count rose from 57 to 85. Of those, **71 are `noqa: E402`** and 5 more are `noqa: E402, F401`: 26
`sys.path.insert/append` calls in 23 files put sibling script directories on the path before importing them, and
`pyproject.toml` repeats the same 11 directories in `[tool.mypy] mypy_path`. Every new split module (0894) needs one
more insert and one more `noqa`, so the count grows with modularity, and the import order is a hidden coupling.

Proposed change (one turn, mechanical): make `.agents/scripts` and each `.agents/skills/*/scripts` importable as
packages installed into the harness environment by `uv sync` (a `[tool.uv]` package entry or `[tool.setuptools]` package
dirs), keep path-run entry points working through one bootstrap module if any command needs it, and delete the inserts
and the `noqa: E402` markers. Expected gain: harness `noqa` 85 to under 15, Aspect 3 from 7.0 toward 8.5; cost about 25
files, low risk (imports only), tests already cover every script.

HAC home: these operations move into `holon-agentic-coder` packages (`apps/*/src/...`) as they are ported (0887); fix in
the harness now because the port is not scheduled for most scripts.

## Acceptance

- 0 `sys.path.insert`/`sys.path.append` in harness Python, except at most one bootstrap module with a `# why:`.
- 0 `noqa: E402` in harness Python; `ruff` E402 enabled with no per-file ignore.
- `[tool.mypy] mypy_path` lists no script directories, or the list is generated from one source.
- A gate (`check_code_shape.py` or ruff config) fails a new `sys.path` insert in harness Python.
- Every documented command in `.agents/` and the skills still runs (`uv run pytest` green; each SKILL.md command
  checked).
- Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution
