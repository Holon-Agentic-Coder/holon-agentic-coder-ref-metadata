---
# holon-agentic-coder-ref-metadata-0806
title: "holon-agentic-coder main red after PR #665: unit (macos-latest, shard 1 of 2)"
status: scrapped
type: bug
priority: critical
tags:
  - main-red
  - post-merge
created_at: 2026-12-07T14:17:53Z
updated_at: 2026-12-07T15:50:03Z
---

## Notes

Found by the post-pr-merge main CI check on `Holon-Agentic-Coder/holon-agentic-coder`.

- Merged head: `e5ee26ef51f1109b1a988f7da4bf92defdb7ca87`
- Failing jobs: unit (macos-latest, shard 1 of 2)
- First red: PR #665 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/665)
- Sweep: #662, #663, #665, #666, #667
- Breaking commit: a3b02765c6736d855f8b9d60225ba5f8cf345df6

Hold new flow launches on `Holon-Agentic-Coder/holon-agentic-coder` until this is fixed; fix it with a flow off current
`origin/main`.

## Acceptance

## Resolution

Scrapped: not a code regression. `unit (macos-latest, shard 1 of 2)` on push run `47830993575` (and `shard 2 of 2` on
scheduled run `47835136401`) were cancelled pre-step (`steps: []`, zero test failures) due to a GitHub hosted
`macos-latest` runner-capacity backlog. Both `47830993575` and `47835136401` passed on rerun, and `main_ci_check.py`
confirmed `MAIN GREEN` on `e5ee26ef`.
