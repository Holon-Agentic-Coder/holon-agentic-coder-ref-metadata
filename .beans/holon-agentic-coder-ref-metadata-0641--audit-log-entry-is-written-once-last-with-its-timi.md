---
# holon-agentic-coder-ref-metadata-0641
title: "Audit log entry is written once, last, with its timing table or an explicit supersede marker"
status: todo
type: task
priority: normal
created_at: 2026-11-30T23:14:42Z
updated_at: 2026-11-30T23:14:42Z
---

## Notes

Evidence: the 2026-11-28T00:03:59Z fifth-merge audit entry was written before its timing table; the subagent hit
RESOURCE_EXHAUSTED mid-write and the entry says "not completed" while a partial table follows (CF-0083). A half-written
entry makes the next count of five start from an incomplete baseline.

### Proposed Change

1. The audit subagent assembles the whole entry (findings, per-step timing table, beans) in a scratch file and inserts
   it into the audit log in one edit at the end.
2. If it cannot finish, it writes nothing; the coordinator re-runs or writes a supersede entry naming the entry it
   replaces.
3. A check in .agents/scripts rejects an audit-log entry that contains "not completed" without a "Superseded by" link.

### Expected Gain & Cost

- No partial baselines; cost is small (one check script plus a paragraph in the audit instructions).

## Acceptance Criteria

- [ ] .agents/self-improvement-audit.md states the write-once-last rule.
- [ ] The check fails on an entry with "not completed" and no supersede link, and passes on the current log after this
      audit's supersede entry.
- [ ] An invariant entry is added to .agents/invariants.yml.

## Resolution
