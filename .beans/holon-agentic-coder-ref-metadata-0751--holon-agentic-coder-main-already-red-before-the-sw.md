---
# holon-agentic-coder-ref-metadata-0751
title: "holon-agentic-coder main already red before the sweep: Workspace survival (ubuntu-latest)"
status: scrapped
type: bug
priority: critical
tags:
  - main-red
  - post-merge
created_at: 2026-12-05T12:08:39Z
updated_at: 2026-12-05T12:09:53Z
---

## Notes

Found by the post-pr-merge main CI check on `Holon-Agentic-Coder/holon-agentic-coder`.

- Merged head: `268a5962e1ac73fb774c62a9cfd5e1dba2b62443`
- Failing jobs: Workspace survival (ubuntu-latest)
- First red: main was already red before the sweep
- Sweep: #597
- Breaking commit: 268a5962e1ac73fb774c62a9cfd5e1dba2b62443

Hold new flow launches on `Holon-Agentic-Coder/holon-agentic-coder` until this is fixed; fix it with a flow off current
`origin/main`.

## Resolution

Scrapped as a duplicate of critical bean 0737: the only red job on `268a5962` is Workspace survival with the 0737
signature (test_flow_default_branch_worktree.py review --local tests); the maintainer accepted it when merging #597.
