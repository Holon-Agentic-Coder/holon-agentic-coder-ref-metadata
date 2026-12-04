---
# holon-agentic-coder-ref-metadata-0718
title: "HAC: task lint mypy fails on macOS: os.getxattr in git_flow.py is Linux-only"
status: todo
type: task
priority: normal
created_at: 2026-12-04T06:06:46Z
updated_at: 2026-12-04T06:06:46Z
---

## Notes

Seen 2026-12-04 by the bean 0684 driver: `uv run task lint` on macOS reports a mypy error in
`sandbox_executor/git_flow.py` (`os.getxattr` does not exist on darwin) although CI (ubuntu) passes. The mypy gate added
by PR #572 is therefore platform-dependent, and local lint is red on the maintainer's machine.

## Acceptance

- `uv run task lint` passes on macOS and Linux (e.g. a `sys.platform` guard mypy understands, or `platform = linux` in
  the mypy config with a reason).
- A test or CI matrix entry covers the macOS mypy run.

## Resolution
