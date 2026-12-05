---
# holon-agentic-coder-ref-metadata-0763
title: "coherence merge_consecutive_roles drops tool_calls and writes None content"
status: todo
type: bug
priority: normal
tags:
  - coherence
created_at: 2026-12-05T12:51:43Z
updated_at: 2026-12-05T14:58:52Z
---

## Notes

Confirmed on holon-coherence `main` 5b3e6ef by the bean 0745 flow (re-read on `origin/main` 5b3e6ef in a throwaway
worktree).

- `merge_consecutive_roles` (`src/holon_coherence/providers/_common.py:109`) folds same-role neighbours through
  `_merge_two_messages` (`_common.py:93-106`), which merges only `content` and `parts`:
  - `tool_calls` on the second message is dropped (never copied into `prev`), so an assistant turn followed by a
    tool-calling assistant turn loses its tool calls.
  - When either side's `content` is `None` (typical for a tool-calling assistant message), the string branch at
    `_common.py:100` builds `f"{prev_content}\n\n{curr_content}"` and writes a literal `"None"` into `content`.

- **Held-out benchmark open-defect tasks**: these defects are open-defect tasks in the coherence held-out benchmark
  added by the bean 0745 flow (holon-coherence PR #132). Fixing them raises coherence pass@1; once they are fixed the
  benchmark needs new real open defects (verified on main, never synthetic) so pass@1 stays below saturation (the bean
  0745/0715 rule). The fixing flow must update the matching benchmark task expectations in the same change.
- 2026-12-05T14:58:52Z: Audit 2026-12-05T14-54-27Z: the coherence held-out benchmark task merge_roles_keeps_tool_calls
  (held_out_defect_handlers.py) is one of the 5 failing tasks at 50f52d0 (pass@1 30/35); fixing this bean moves it.

## Acceptance

- Merging two same-role messages keeps every `tool_calls` entry from both, in order.
- A `None` (or missing) `content` on either side is skipped, never rendered as `"None"`; two `None` contents stay
  `None`.
- Regression tests through `uv run pytest` fail on 5b3e6ef and pass after the fix.
- The held-out benchmark task for this defect is updated to pass, and new real open-defect tasks (or a recorded
  follow-up) keep coherence pass@1 below saturation.

## Resolution
