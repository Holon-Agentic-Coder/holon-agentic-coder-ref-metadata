---
# holon-agentic-coder-ref-metadata-0748
title: "Claude runner token usage never reaches the ledgers; tokens per verified merge stays NOT_MEASURED"
status: todo
type: feature
priority: normal
tags:
  - self-improvement
  - hac
  - observability
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T11:50:47Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

Bean 0682 (completed) made the Antigravity runner emit token usage, but flows have run on `claude-agent` since
2026-12-04 (runner switch until 2026-12-08), and `tokens_median` is still null in both repositories:
`agent_loop.knowledge.tokens_median = null` for HAC@9935ff189 and coherence@55c0576, so "tokens per verified merge" is
NOT_MEASURED. Loop efficiency and Observability cannot be scored on cost.

### Acceptance

- The Claude runner reads token usage from the Claude Code result (input, output, cache read, cache write) and writes it
  into the execution and calibration ledger rows, as 0682 did for Antigravity.
- The audit reports a non-null `tokens_median` for a repository after one flow on the Claude runner.

### Gain and cost

Turns a NOT_MEASURED economics signal into a measured one for both repositories. One engine flow.

## Resolution
