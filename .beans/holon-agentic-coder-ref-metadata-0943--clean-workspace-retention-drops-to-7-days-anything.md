---
# holon-agentic-coder-ref-metadata-0943
title: "Clean-workspace retention drops to 7 days: anything older than 7 days in .subagent is deleted"
status: in-progress
type: task
priority: normal
created_at: 2026-12-12T12:41:07Z
updated_at: 2026-12-12T12:43:55Z
---

## Notes

Maintainer directive (2026-12-12): the `.subagent` archive retention window drops from 30 days to 7 days; anything older
than 7 days is deleted, not kept as a grace-period archive.

- 2026-12-12T12:43:17Z: Retention window dropped to 7 days per maintainer directive; bean filed from the
  workspace-cleanup session
- 2026-12-12T12:43:55Z: Retention window dropped to 7 days per maintainer directive; bean filed from the
  workspace-cleanup session

## Acceptance

- `DEFAULT_ARCHIVE_RETENTION_DAYS` is 7 in `clean_workspace_common.py`
- the `--retention-days` CLI help text and the `clean_workspace` SKILL.md example state the 7-day window
- `uv run pytest tests/test_clean_workspace.py` passes

## Resolution
