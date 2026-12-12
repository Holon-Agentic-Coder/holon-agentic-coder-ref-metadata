---
# holon-agentic-coder-ref-metadata-0640
title: "Quota-exhausted runner gates flow launches and parks flows with a resume time"
status: completed
type: task
priority: normal
created_at: 2026-11-30T23:14:42Z
updated_at: 2026-12-05T10:06:01Z
---

## Notes

Evidence: CF-0083 and the 2026-11-30T23:13Z `holon doctor` show antigravity-agent QUOTA_EXHAUSTED (resets in 59h39m,
about 2026-12-03T10:53Z). All 7 in-flight flows (0535, 0619, 0608 x2, 0588, 0632, 0519) stopped with state
`status: failed`, `next_action: diagnose the flow failure`, `pr_number: null` and no reset time, so nothing resumes them
and each needs a manual diagnosis. The only guard is a prose rule in the coordinator ledger, which is not an automatic
check.

### Proposed Change

1. `holon flow` and the slot keeper run the doctor quota probe before a launch and refuse to start when the runner is
   QUOTA_EXHAUSTED with a reset beyond a threshold, reporting the reset time.
2. A flow stopped by a quota error records `status: parked_quota` and `resume_after` (the reset time plus one minute) in
   its state file, not `failed`; the slot keeper resumes it from its checkpoint at that time.
3. A parked_quota flow does not hold a slot and is not counted as a failure in readiness checks.

### Expected Gain & Cost

- Removes the manual diagnose step for 7 flows per quota event and the wasted launches behind CF-0083.
- Cost: small, in the wrapper state writer and the slot keeper.

### Harness Slice (2026-12-04)

Delivered ahead of the engine change (HAC PR #583, open): `run_holon_flow.py` reads the checkpoint's top-level
`status: parked_quota`, `resume_after`, `reset_at` and `stage` and writes state `status: parked_quota` with
`next_action` "resume at <resume_after>: ... holon flow <intent> --checkpoint <path>"; `slot_keeper.py` holds a
quota-parked resume entry (`parked_quota:until:<time>`, no slot) until `resume_after`, then launches it from its
checkpoint. Both tolerate checkpoints without the fields. Invariant `quota-stopped-flows-park-with-resume-time` is in
`.agents/invariants.yml` as partial until #583 merges. Close this bean only after #583 merges.

## Acceptance Criteria

- [ ] A launch against a QUOTA_EXHAUSTED runner exits non-zero before Stage 1 and prints the reset time.
- [ ] A quota-stopped flow writes parked_quota with resume_after; a test covers the state and the slot-keeper resume.
- [ ] An invariant entry with its automatic check is added to .agents/invariants.yml.

## Resolution

Delivered via [HAC PR #583](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/583) (`7d0991cca9`), merged
2026-12-05: pre-flight prints the exhausted runner and its reset time on a fresh probe, and the checkpoint writer lifts
the latest unresolved `quota_park` into top-level `status: parked_quota`, `resume_after`, `reset_at`, `stage` (tests
`apps/sandbox-executor/tests/test_quota_gating.py`). Harness side (run_holon_flow.py, slot_keeper.py) was already in
place; invariant `quota-stopped-flows-park-with-resume-time` set to `enforced`. all 5 stages completed,
`pr_readiness.py --record` = `READY` (consensus, calibration and CI gates ok).
