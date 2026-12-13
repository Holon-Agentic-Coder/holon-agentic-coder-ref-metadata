---
# holon-agentic-coder-ref-metadata-0951
title: "Measure orchestrator_tokens_per_merged_pr from Antigravity transcripts in ecosystem_audit"
status: todo
type: task
priority: high
tags:
  - harness
  - self-improvement
  - observability
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:35:36Z
---

## Notes

Requested by the maintainer (2026-12-13) after measuring Antigravity orchestrator token burn across a full session
(coordinator + 68 spawned subagents, 5,559 turns: `29.59M` uncached `input_tokens`, `1,048.39M` `cache_read_tokens`,
`4.47M` `output_tokens`). Every Antigravity conversation logs exact per-turn `model`, `input_tokens`,
`cache_read_tokens`, and `output_tokens` on `PLANNER_RESPONSE` lines in
`~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl`, but `ecosystem_audit`
currently only measures target-repo ledger tokens (`tokens_per_verified_merge`) and is blind to host orchestrator spend.

HAC home: `apps/sandbox-executor/src/sandbox_executor/audit/` (next to `measure_agent_loop.py` port).

## Acceptance

- [ ] `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` aggregates Antigravity `transcript.jsonl`
      conversation trees over the audit window and reports `orchestrator_tokens_per_merged_pr` (uncached input, cache
      read, output, and total turns) alongside `tokens_per_verified_merge`.
- [ ] Breakdown splits orchestrator tokens by category (`coordinator`, `pollers`, `drafters`, `harness_workers`,
      `post_merge`, `audits`, `flow_drivers`) and by model.
- [ ] Missing or unreadable local transcript directories degrade cleanly to `NOT_MEASURED` without failing the audit.
- [ ] Unit tests under `uv run pytest` cover tree aggregation, category classification, window filtering, and
      `NOT_MEASURED` fallback.
- [ ] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution
