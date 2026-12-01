---
# holon-agentic-coder-ref-metadata-0647
title: "Default antigravity model gemini-4-neon is rejected by the installed holon CLI"
status: todo
type: bug
priority: normal
tags:
  - harness
  - holon-agentic-coder
created_at: 2026-12-01T00:31:21Z
updated_at: 2026-12-01T00:31:21Z
---

## Notes

Evidence (2026-11-30T23:13Z and 2026-12-01T00:30Z):

- `holon doctor --agent antigravity-agent --model gemini-4-neon` returns "Unrecognised model 'gemini-4-neon' for
  antigravity-agent. Supported: gemini-3.8-flash, -medium, -high".
- `holon models` after reinstall at HAC `148b0c90c` still lists no gemini-4 model; the antigravity list is detected from
  the local session, and `gemini-4` appears nowhere in HAC source.
- Yet `AGENTS.md`, `.agents/holon-flow.md`, the holon_flow skill and `.agents/scripts/slot_keeper.py` `DEFAULT_MODEL`
  name `gemini-4-neon` (ladder neon -> argon -> hydrogen -> 3.8-flash), and earlier flow state files record model
  `gemini-4-neon`.

Open question: either detection drops the model while quota is exhausted, or the wrapper maps it. Confirm how earlier
runs resolved `gemini-4-neon`.

Proposed fix:

- Make holon accept the ladder models, or fix the harness defaults to a model holon accepts.
- Add a check that the default model in `slot_keeper.py` is accepted by `holon models --json`.

## Resolution
