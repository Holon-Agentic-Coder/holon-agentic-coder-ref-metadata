---
# holon-agentic-coder-ref-metadata-0641
title: "Audit log entry is written once, last, with its timing table or an explicit supersede marker"
status: completed
type: task
priority: normal
created_at: 2026-11-30T23:14:42Z
updated_at: 2026-12-13T14:34:32Z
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

- [x] .agents/self-improvement-audit.md states the write-once-last rule.
- [x] The check fails on an entry with "not completed" and no supersede link, and passes on the current log after this
      audit's supersede entry.
- [ ] An invariant entry is added to .agents/invariants.yml.

## Resolution

- Updated `.agents/self-improvement-audit.md` under `## What it produces` with the **Write once, last (bean 0641)**
  rule: assemble the complete audit entry in a git-ignored scratch file (`todo/`) first and insert it into
  `.beans/self-improvement-audits.md` in one edit at the end; write nothing on incomplete abort, or add a supersede
  entry/marker.
- Added `.agents/scripts/check_audit_log.py` (78 lines) rejecting any `### <UTC>` audit-log entry containing
  `not completed` without an inline `Superseded by <ref>` marker or a strictly newer entry explicitly superseding that
  entry's timestamp.
- Wired `check_audit_log.py` into `.agents/scripts/staged_validation.py` (pre-commit / `harness_commit.py`) and
  `.github/workflows/test-hygiene.yml` (CI hygiene).
- Added `tests/test_check_audit_log.py` verifying incomplete-entry failure, inline `Superseded by` pass, newer-entry
  supersede pass, older-entry non-supersede failure, real `.beans/self-improvement-audits.md` pass, and staged
  validation refusal.
- Note: `.agents/invariants.yml` was left untouched per the brief's explicit file restriction (invariant
  `self-improvement-audit` is already registered there for coordinator follow-up to attach `check_audit_log.py`).
