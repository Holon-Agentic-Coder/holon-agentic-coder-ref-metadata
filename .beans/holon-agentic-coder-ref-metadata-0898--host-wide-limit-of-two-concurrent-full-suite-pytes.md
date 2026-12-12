---
# holon-agentic-coder-ref-metadata-0898
title: "Host-wide limit of two concurrent full-suite pytest runs across drafters and flow Stage 3 (CF-0185)"
status: in-progress
type: task
priority: high
tags:
  - flow
  - performance
created_at: 2026-12-10T02:26:32Z
updated_at: 2026-12-10T13:16:30Z
---

## Notes

- Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md), evidence:
  - CF-0185: bean 0713 wave 1 ran ten slice prototypes, each a full HAC suite (`pytest -n auto`) at once; host load
    25-90, suites 70+ min, four of the first five reported 6-11 stage-budget/subprocess timeouts that pass alone. Cost
    about 4 wasted 70-min suites plus a serial re-verification per slice.
  - The same load reaches the flows: at 02:24Z (load averages 47.85 / 63.45 / 57.52) three live flows
    (`hac-s4-ci-line-at-verdict`, `hac-s5-ci-queue-not-budget`, `hac-unchanged-diff-recheck`) sat on
    `git status --porcelain` after Stage 3 agent turns of 98, 101 and 58 min. The two flows that completed Stage 3 in
    the window took 1,145 s and 1,549 s. CF-0184 (bean 0897) is the same load ending Stage 3 on a 60 s git timeout.
- The CF-0185 rule ("at most two full-suite runs at once") is a coordinator-only rule with no check, so it depends on
  every drafter brief.
- Proposed change: one host-wide counting lock (for example a `flock` on two slot files under the common git dir) taken
  by every full-suite run: drafter prototypes through a harness wrapper, and the flow's Stage 3 / Stage 5 local test
  runs in the engine. A run that cannot take a slot waits and logs the wait as its own timed step.
- Expected gain: Stage 3 back to its 1,150-1,550 s range under 8 flows; no timeout-only full-suite failures; CF-0184
  halts made rare. Cost: queueing time on full-suite runs, logged and visible.
- HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/` local test runner (the engine takes the slot for Stage 3
  and Stage 5); the harness wrapper for drafter prototypes is temporary until drafting moves into HAC (bean 0887).
- 2026-12-10T04:12:25Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): the median of
  completed Stage 3 runs rose from 1,347 s to 1,899 s (n=13; longest regular run 2,650 s for flow-core, plus 6,839 s for
  0829 including its killed run) with 8-9 live flows on load 18-31. The #746 iteration-1 resolver pass took 1,618 s
  (container 1,607 s), and its macOS unit shard queued 749 s. tests:slot-wait is still NOT_MEASURED.
- 2026-12-10T05:04:45Z: Engine slice drafted: todo/intent-0898-hac-full-suite-test-slots.json (slug
  hac-full-suite-test-slots). New entrypoint/test_slots.py: full_suite_slot takes one of HOLON_TEST_SLOTS (default 2)
  mkdir lease slots under <git common dir>/holon-test-slots/ (shared by host and role containers, same mount path),
  reclaims stale leases, waits up to HOLON_TEST_SLOT_WAIT_SECONDS (3600) then runs without a slot, fails open, logs step
  start/end: tests:slot-wait; run_test_task wraps its run call. 5 files incl. env registry + docs rows. Prototype on HAC
  main 90fa62112: task lint green; full uv run task test 14911 passed, 10 skipped, 0 failed; patch
  todo/prototype-hac-full-suite-test-slots.patch. launch_readiness --bean 0898 exit 0 no overlap; ledger/flow scopes and
  open PRs checked by hand; intent-check Missing none. Harness drafter wrapper and invariants entry remain. Not
  launched.
- 2026-12-10T07:38:45Z: PR #764 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/764), head
  92d73ac12e1845a22c088c689181089d2461aa4d, approved (3/3 reviewers), calibrated
  (plans/I-1796879456-hac-full-suite-test-slots/P-1796879983-CLA-CO5.5_calibration.md, execution head 4edc1d6b52d7),
  model claude-opus-5-5 via claude-agent; CI green, MERGEABLE/CLEAN, not draft
- 2026-12-10T07:59:59Z: #764 merged (hac-full-suite-test-slots); bean stays open until its remaining acceptance items
  land.
- 2026-12-10T12:12:27Z: Audit 2026-12-10T12:06:21Z (docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md): recurred with
  8 flows live: coh-no-reexport-facades Stage 3 executor ended 'Plan execution failed with exit code -9' at 12:08:19Z
  after 12.5 min (first attempt, Pipeline halted in execute). The only non-scope halt of the window.
- 2026-12-10T13:16:30Z: 2026-12-10: Coherence 0922 first run: the executor full suite was SIGKILLed (exit 137) twice at
  about 11% and Stage 3 exited -9 after 13 min (3584 MB container, 4 xdist workers, 8 flows on the host); resume passed.
  Third -9/137 today (0919 v1, 0922).

## Acceptance

- [ ] Every full-suite run on the host (drafter prototype wrapper and the engine's Stage 3/Stage 5 local test runs)
      takes one of two host-wide slots before starting and releases it in `finally`.
- [ ] A run that waits for a slot logs `step start/end: tests:slot-wait` with its duration, so the audit reads it.
- [ ] Tests cover a third concurrent run waiting, release after a crash, and the wait being logged.
- [ ] The CF-0185 rule names this check in `.agents/invariants.yml`.

## Acceptance (slice: engine full-suite slots, hac-full-suite-test-slots)

- Every engine full-suite run takes one of two host-wide slots under the git common dir before starting and releases it
  in finally; the drafter wrapper and the invariants entry follow in the harness once this merges.
- A run that waits logs step start/end: tests:slot-wait with its duration; past the wait deadline it runs without a
  slot.
- Tests cover a third run waiting, release after a crash or exception, and the wait being logged. Code is
  self-explaining: no docstrings and no comments except `# why:`.

## Resolution
