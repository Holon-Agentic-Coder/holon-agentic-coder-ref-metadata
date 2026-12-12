---
# holon-agentic-coder-ref-metadata-0923
title:
  "Audit: chrono_bad counts promotion-order rows in append-only canonical ledgers (Coherence 16, unfixable in place)"
status: todo
type: task
priority: normal
created_at: 2026-12-10T11:41:18Z
updated_at: 2026-12-10T11:43:41Z
---

## Notes

Aspect 10 (Coherence 8.0, its largest gap in `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`) counts
`chrono_bad=16` from `count_chronological_violations` in
`.agents/skills/ecosystem_audit/scripts/measure_agent_loop_ledger.py`, which flags any canonical ledger row whose
`created_at` is earlier than the row before it. On Coherence main `e16dd73` all 16 are in
`holon-knowledge/ledger/executions.jsonl` (lines 51-436, 2026-10-30 to 2026-11-24): 14 are rows promoted from pending
fragments after later rows were appended (4-30 min earlier than the previous row) and 2 are the same instant written at
two precisions (`08:05:47.692Z` after `08:05:47.692887+00:00`). The ledgers are append-only, so the rows can never be
reordered and the count can never fall; HAC reads 0 only because its rows happened to land in order. The signal
therefore penalises Coherence permanently for history and says nothing about current provenance.

Fix: count a violation only within one intent's rows (or only rows appended since the last audit), compare timestamps at
a common precision, and report the historical count separately; add a test with the two Coherence shapes. Harness-only
change (audit skill scripts and their tests). HAC home: HAC's ledger checks once the audit moves into the target
(`holon status` / knowledge checks).

- 2026-12-10T11:43:41Z: Logged by a Coherence intent drafter: the Aspect 10 chrono_bad=16 gap has no code fix in
  Coherence (append-only rows); harness-only audit-metric change. No intent drafted.

## Acceptance

- [ ] chrono_bad counts only out-of-order rows within one intent (or appended since the previous audit) and compares
      timestamps at a common precision; the historical total is reported as a separate signal.
- [ ] A test covers a fragment promoted after later rows and the same instant written at two precisions.
- [ ] Re-running the audit on Coherence main reports the 16 historical rows separately and chrono_bad 0 for current
      rows.

## Resolution
