---
# holon-agentic-coder-ref-metadata-0743
title: "Coherence: 100 percent return typing and sys.exit only at the CLI entry point"
status: in-progress
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - clean-code
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T13:11:37Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

coherence@55c0576: return typing **98.8%** (790 of 800 functions), **30** `sys.exit` calls in non-test code, 5 direct
env reads; mypy now covers all of `src` and `tests` with no ignore baseline (#121). Clean code stays at 8.6 (bar: 100%
typing, typed settings, exits only at the CLI boundary). HAC equivalents are 0534 (sys.exit) and 0223 (env).

- 2026-12-05T13:11:37Z: slice 1 launched: flow coh-exit-boundary-return-typing (claude-agent/opus). Scope: 100% return
  typing in src/ and scripts/ (10 functions) plus sys.exit moved to cli.main via a typed error for agent_flags,
  docker_ops, runner, container image and lifecycle, with return-annotation and sys.exit ratchets. Left for slice 2:
  commands/start.py's two sys.exit calls (held by PR #130), kept as the only ratchet allowance.

## Acceptance

- Every function has a return annotation; a test fails on a new unannotated function.
- `sys.exit` appears only in the CLI entry point(s); commands return exit codes or raise a typed error the entry point
  maps; a shrink-only count test guards it.
- No behaviour change; `uv run pytest` and mypy green.

## Gain and cost

Moves coherence Clean code from 8.6 to about 9.5. One or two flows.

## Resolution
