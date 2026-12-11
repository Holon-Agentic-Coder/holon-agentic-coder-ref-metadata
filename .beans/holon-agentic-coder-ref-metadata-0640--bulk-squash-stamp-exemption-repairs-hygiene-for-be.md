---
# holon-agentic-coder-ref-metadata-0640
title: "Bulk-squash stamp exemption repairs hygiene for beans 0552-0623"
status: in-progress
type: task
priority: normal
created_at: 2026-12-11T13:11:33Z
updated_at: 2026-12-11T13:11:39Z
---

## Notes

Incident: harness commit 0507140 (2026-11-28T10:03:32Z, PR #63) batched beans 0552-0623 whose true write-time stamps
(2026-11-26/27) landed more than 24h before their introducing commit. `check_beans.py` rejects stamps further than 24h
before the commit that wrote them, so every PR opened since inherited 115 failures, and main's own hygiene run has been
red since 2026-11-28. The stamps are honest; the batching broke the proximity rule and it cannot be repaired
retroactively without falsifying history.

Fix: `BULK_SQUASH_EXEMPT = frozenset(range(552, 624))` in `check_beans.py` (mirroring the existing `KNOWN_GAPS`
precedent) plus a `late_write_exempt` parameter on `timestamps.stamp_problems` that suppresses only the 24h-distance
rule; future-stamp, skew, format and ordering checks still apply. Covered by four new tests in
`tests/test_check_beans.py`. Secondary observation: `required_status_checks.contexts` on main is empty, so hygiene never
blocks merges — recommend the maintainer consider making it required once this lands.

## Resolution
