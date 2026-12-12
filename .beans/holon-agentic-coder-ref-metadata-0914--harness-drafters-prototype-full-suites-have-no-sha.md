---
# holon-agentic-coder-ref-metadata-0914
title: "Harness drafters' prototype full suites have no shared host-wide lock"
status: completed
type: task
priority: normal
created_at: 2026-12-10T07:53:59Z
updated_at: 2026-12-10T11:29:00Z
---

## Notes

- Drafters run `uv run task test` in prototype worktrees. The only lock is an ad-hoc `mkdir` lock in one session
  scratchpad (`/private/tmp/claude-501/s/413793563134/scratchpad/suite.lock`) that other agents skip.
- On 2026-12-10 two prototype suites ran concurrently without it, alongside 8 flows, overloading the host.
- A 10-minute shell kill once left the lock held.
- HAC PR #764 adds `HOLON_TEST_SLOTS` host-wide lease slots for engine full-suite runs.

## Acceptance

- [x] A harness script (e.g. `.agents/scripts/suite_lock.py run -- <cmd>`) takes the same host-wide lease as
      `HOLON_TEST_SLOTS` (shared slot count, stale-lease recovery by pid liveness).
- [x] Drafter and prototype instructions in `.agents/coordination.md` and the `holon_flow` skill require it.
- [x] A test covers acquire, release and stale recovery.
- [x] HAC home: the engine's test-slot lease (port with the harness).

## Resolution

`.agents/scripts/suite_lock.py run [--workspace DIR] [--timeout S] -- <cmd>` ports the HAC `HOLON_TEST_SLOTS` lease (PR
#764, `entrypoint/test_slots.py`) to the harness with the same on-disk protocol: `slot-<i>` directories taken by atomic
mkdir under `<git common dir>/holon-test-slots/`, an `owner.json` with pid, hostname, token, acquired_at and expires_at
(run timeout + 60 s grace), the same slot count (`HOLON_TEST_SLOTS`, default 2) and wait deadline
(`HOLON_TEST_SLOT_WAIT_SECONDS`, default 3600, then it runs without a slot as the engine does). A prototype worktree
resolves the target's common dir, so prototype suites and engine suites share one count per repository. Stale leases
(dead pid on this host, expired lease, ownerless slot past the grace) are reclaimed by rename-then-check; release is
token-checked, so a lease it does not own is never removed. After spawning, the lease names the suite's own pid (its own
session), so a SIGKILLed lock holder keeps the slot held while the suite still runs; a timeout or SIGTERM/SIGHUP/SIGINT
stops the whole suite process group and releases the slot. `.agents/coordination.md` (drafter rules) and the
`holon_flow` skill now require it for every prototype full suite and retire the scratchpad `suite.lock`.
`tests/test_suite_lock.py` (13 tests) covers acquire, release, never releasing a foreign lease, stale recovery by pid
liveness and expiry, waiting, the handover to the suite pid, the timeout stop and the disabled and unresolvable cases.
HAC home: the engine's test-slot lease; the drafter prototype step moves onto it when drafting is ported (0887).
