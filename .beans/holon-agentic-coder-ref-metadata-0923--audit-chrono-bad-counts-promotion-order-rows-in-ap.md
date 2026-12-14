---
# holon-agentic-coder-ref-metadata-0923
title:
  "Audit: chrono_bad counts promotion-order rows in append-only canonical ledgers (Coherence 16, unfixable in place)"
status: completed
type: task
priority: normal
created_at: 2026-12-10T11:41:18Z
updated_at: 2026-12-13T14:13:54Z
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

- [x] chrono_bad counts only out-of-order rows within one intent (or appended since the previous audit) and compares
      timestamps at a common precision; the historical total is reported as a separate signal.
- [x] A test covers a fragment promoted after later rows and the same instant written at two precisions.
- [x] Re-running the audit on Coherence main reports the 16 historical rows separately and chrono_bad 0 for current
      rows.

## Resolution

- Updated `.agents/skills/ecosystem_audit/scripts/measure_agent_loop_ledger.py`:
  - `count_chronological_violations(rows, *, since=None)` now filters to rows at or after `since` when `window_since` is
    supplied, groups rows by intent (direct `intent_id`, `id` starting with `I-`, `I-*` branch/target/path fields, or
    `execution_id` mapped via `_build_execution_intent_map`), and compares timestamps at their coarser common precision
    (`_ts_step_microseconds` / `_truncate_to_step`) after UTC normalization.
  - Added `count_raw_chronological_violations(rows)` to preserve the ungrouped, all-time raw historical violation count.
- Wired `chronological_violations_historical` through `measure_agent_loop_knowledge.py` (`inspect_holon_knowledge`),
  `measure_agent_loop.py` (passing `window_since`), and `ecosystem_audit_aspects.py` (Aspect 10 summary now prints both
  `chrono_bad=<current>` and `chrono_hist=<historical>`).
- Added `test_chronological_violations_separates_history_promotions_and_precisions` in
  `tests/test_ecosystem_audit_imports_and_ledger.py` covering historical rows, cross-intent promoted fragments,
  two-precision timestamps for the same instant, genuine same-intent out-of-order rows, and Aspect 10 signal rendering.
- Re-measured on detached worktrees: `holon-coherence` (`753b608a2`) reports `chrono_bad=0` and `chrono_hist=16`;
  `holon-agentic-coder` (`08bafd214`) reports `chrono_bad=0` and `chrono_hist=0`.
