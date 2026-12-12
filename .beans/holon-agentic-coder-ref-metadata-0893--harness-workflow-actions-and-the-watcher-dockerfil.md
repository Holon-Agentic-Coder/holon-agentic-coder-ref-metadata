---
# holon-agentic-coder-ref-metadata-0893
title: "Harness workflow actions and the watcher Dockerfile FROM are unpinned: 4 to 0 with a check"
status: completed
type: task
priority: normal
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:32:52Z
updated_at: 2026-12-10T00:39:30Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- `.github/workflows/test-hygiene.yml`: `actions/checkout@v7` (line 25), `actions/setup-node@v7` (line 30),
  `astral-sh/setup-uv@v5` (line 50) are pinned to tags, not commit SHAs.
- `.agents/watcher/Dockerfile` line 2: `FROM python:3.13-slim` with no digest.
- HAC and Coherence: 0 unpinned actions, 0 unpinned `FROM`.

### Port or patch

Patch; copy HAC's pin rule. HAC home: the HAC hygiene workflow's pin check.

### Size: large increments

One turn: 4 to 0 plus a check that fails CI on any new unpinned `uses:` or `FROM`.

## Acceptance

- [x] Every `uses:` in harness workflows is pinned to a full commit SHA and every Dockerfile `FROM` to a digest.
- [x] A check in `Test - Hygiene` fails on an unpinned `uses:` or `FROM`, with a test under `tests/`.

## Resolution

Pinned checkout, setup-node and setup-uv to full commit SHAs (`# why: <version>` suffix as HAC does) and the watcher
`FROM` to a digest; `tests/test_pinned_dependencies.py` fails on any unpinned `uses:` or `FROM`, registered as the
`pinned-ci-dependencies` invariant. The check runs in `Test - Hygiene` through its pytest step.
