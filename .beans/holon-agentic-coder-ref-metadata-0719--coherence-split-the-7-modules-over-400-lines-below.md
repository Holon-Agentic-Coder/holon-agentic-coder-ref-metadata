---
# holon-agentic-coder-ref-metadata-0719
title: "Coherence: split the 7 modules over 400 lines below 350"
status: in-progress
type: task
priority: normal
created_at: 2026-12-04T07:42:39Z
updated_at: 2026-12-05T11:06:35Z
---

## Notes

The 2026-12-04T05:24:59Z audit: holon-coherence has 16 files > 200L, 10 > 350L and 7 > 400L, holding Modularity at 8.0
(target 9.5).

## Acceptance

- No holon-coherence non-test module exceeds 400 lines; each split module is cohesive and below 350 where natural.
- No behaviour change; `uv run pytest` green; module budgets not raised.

## Progress

- Progress (`2026-12-05T10:05:49Z`):
  [coherence PR #116](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/116) (`ad4227212f`)
  (`coh-split-large-modules`, READY) merged 2026-12-05: `providers/anthropic.py` 621L split into `anthropic_history.py`,
  `anthropic_cache_control.py`, `anthropic_cache_inject.py`; evaluation.py split by #111. Remaining > 400L on main
  `ad42272`: `container/lifecycle.py` 604, `commands/agents.py` 451, `providers/translation.py` 440, `commands/start.py`
  428, `commands/ab_test.py` 401.
- Progress (`2026-12-05T11:06:34Z`): translation slice launched as flow `coh-split-translation-provider`
  (claude-agent/opus, coherence base `a58dc6d`): `providers/translation.py` 440L into `translation_messages.py`,
  `translation_request.py`, `translation_response.py`, `translation_sse.py` with `translation.py` re-exporting the
  public API.

## Resolution
