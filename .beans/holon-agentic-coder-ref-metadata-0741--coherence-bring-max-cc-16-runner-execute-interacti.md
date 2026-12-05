---
# holon-agentic-coder-ref-metadata-0741
title:
  "Coherence: bring max CC 16 (runner.execute_interactive_process) and max nesting 7
  (openai._extract_messages_system_texts) to CC 15 and nesting 4"
status: todo
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - complexity
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T11:50:46Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

`holon-coherence@55c0576`: max CC **16** in `src/holon_coherence/commands/runner.py` `execute_interactive_process` (line
94); max nesting **7** in `src/holon_coherence/providers/openai.py` `_extract_messages_system_texts` (line 227; next is
`providers/_common.py` `extract_item_text` at 6). Bean 0707 (completed) cleared `evaluation.py` and 0709's
`normalize_anthropic_request` is no longer in the top ten (now CC 13 or lower), so the hotspots moved. Complexity &
control flow stays at 8.9 (bar: CC <= 15, nesting <= 4).

### Acceptance

- No function in `src/` or `scripts/` above CC 15 or nesting 4, by early returns and extracted helpers, no behaviour
  change.
- A shrink-only complexity ratchet test covers coherence (mirror HAC's), and `uv run pytest` is green.

### Gain and cost

Moves coherence Complexity from 8.9 to about 9.5. Two small flows (runner, openai) of about 12 min each.

## Resolution
