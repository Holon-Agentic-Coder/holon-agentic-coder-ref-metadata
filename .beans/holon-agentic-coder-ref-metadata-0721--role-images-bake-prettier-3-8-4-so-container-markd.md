---
# holon-agentic-coder-ref-metadata-0721
title:
  "Role images bake prettier@3.8.4 so container markdown formatting and the resolver markdown gate disagree with CI's
  prettier"
status: todo
type: task
priority: normal
created_at: 2026-12-04T08:07:26Z
updated_at: 2026-12-04T08:07:26Z
---

## Notes

## Resolution

## Problem

Found while drafting the hac-format-plan-markdown intent. `apps/sandbox-executor/Dockerfile` installs `prettier@3.8.4`
globally, so inside the role containers bare `npx prettier` / `npx --yes prettier` runs 3.8.4, while CI's unpinned
`npx prettier --check "**/*.md"` runs the registry latest (3.10.2 on 2026-12-04). Confirmed with
`docker run --rm --entrypoint sh holon/agent-claude:latest -c 'npx --yes prettier --version'` (3.8.4) vs
`npx --yes prettier@latest --version` (3.10.2). The hac-format-plan-markdown flow fixes the plan and calibration path
(calibration_format fallback) and adds a Stage 4 host repair for the flow's own plans/executions markdown, but these
stay on 3.8.4:

- `formatting.converge_prettier` pins `PRETTIER_SPEC = "prettier@3.8.4"` (Stage 3 formats touched markdown with it).
- `entrypoint/review_markdown_gate.py` runs bare `npx prettier` (the resolver's pre-push gate checks with 3.8.4).
- `execution_notes_format.py` runs `LINT_DOCS_PRETTIER` (bare `npx --yes prettier`) in the executor container.

## Acceptance Criteria

- [ ] Container-side markdown formatting and the resolver markdown gate run the same Prettier as CI lint-md (no 3.8.4
      pin), with a test pinning the resolution.
