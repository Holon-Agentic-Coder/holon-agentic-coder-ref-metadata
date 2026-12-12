---
# holon-agentic-coder-ref-metadata-0818
title:
  "Flow wrapper holds a host power assertion while a flow runs and logs wall-clock drift so host sleep cannot freeze
  flows"
status: completed
type: bug
priority: high
tags:
  - harness
  - flow
  - resilience
  - timing
created_at: 2026-12-08T10:12:38Z
updated_at: 2026-12-08T22:18:44Z
---

## Notes

Logged by the session-start self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md`). Target:
harness wrapper `.agents/skills/holon_flow/scripts/run_holon_flow.py` (directly editable harness file).

- **Evidence (host power log):** `pmset -g log` shows the host entered `Software Sleep` on battery at
  `2026-12-07T21:17:33Z` (`08:17:33 +1100`) and only woke on lid/HID activity at `22:10:41Z` (`09:10:41 +1100`), with
  five `DarkWake` blips of `2 s`-`45 s` in between: `53.1 min` asleep while `5` flows were in flight.
- **Evidence (flow logs):** `todo/flow-hac-ci-startup-failure-detect.log`, `flow-hac-pr-hold-clear-on-approved.log`,
  `flow-hac-s4-capacity-cancel-reruns.log` and `flow-hac-replan-scope-stale-error-v2.log` each show one silent gap of
  `3,377 s`-`3,915 s` across that window (executor or reviewer `agy` turn frozen). `flow-hac-s4-diffgate-reuse.log` lost
  its Stage 3 host push during a `DarkWake` at `21:25:26Z`-`21:25:29Z` (`ssh: Could not resolve hostname github.com`,
  `3` attempts in `3 s`), failed Stage 3 after `24.5 min` of finished executor work, sat idle `46.4 min` until a manual
  resume at `22:11:55Z`, and then ran into the Stage 3 touch-set re-plan and the Prettier TLS halt (`CF-0154`).
- **Evidence (timers):** the wrapper's `step end` durations come from a monotonic clock that does not advance during
  sleep, so they under-report wall time by about `3,056 s` each: `stage:execute` `1505.1 s` logged vs `4,561 s` wall
  (`0815`), `1566.3 s` vs `4,623 s` (`0814`), `2109.6 s` vs `5,166 s` (`0816`), `stage:review` `674.6 s` vs `3,731 s`
  (`0767` v2). No log line records that the host slept, so the audit had to read `pmset` to explain the gap.
- **Cost:** about `4.4` flow-hours of frozen wall time (`5` flows x `53 min`), one finished Stage 3 execution pushed
  late, and one manual resume.
- **Proposed change:** the wrapper starts `caffeinate -i -s -w <wrapper pid>` (macOS; no-op elsewhere) for the whole
  run, including waits for CI, so idle sleep cannot suspend role containers; at every `step end` it logs both the
  monotonic and the wall-clock duration and emits a `WARN: host suspended ~N s during <step>` line when they differ by
  more than `30 s`.
- **Expected gain:** removes the `53 min` freeze per flow whenever the lid is open on battery or mains; keeps per-step
  timing truthful for the audit. A closed lid on battery still sleeps the host (not preventable by `caffeinate`); the
  drift warning makes that visible.
- **Cost:** small wrapper change plus hermetic tests; no target-repository change.
- Related: `0412` (per-step timing), `0424`/`0480`/`0630` (network-outage recovery).

## Acceptance

- `run_holon_flow.py` holds a host power assertion (`caffeinate -i -s` bound to the wrapper pid) from launch or resume
  until the wrapper exits, on macOS only, and logs that it did so.
- Every `step end` line records the wall-clock duration next to the monotonic one, and a drift above `30 s` writes a
  `host suspended` warning naming the step and the lost seconds.
- Hermetic tests in `tests/` cover the assertion being started and released, the non-macOS no-op, and the drift warning;
  `uv run pytest` passes.

## Resolution

Delivered in the harness (commit `3544100`); all three acceptance items met.

- **Power assertion (item 1, met)**: new `.agents/skills/holon_flow/scripts/host_power.py` (`host_kept_awake`) starts
  `caffeinate -i -s -w <wrapper pid>` on macOS only; `run_holon_flow.py` `main()` holds it around the whole run (launch
  and resume, including CI, overlap and limit waits) and releases it on exit, logging both the hold and the release in
  the flow log. Other platforms start nothing; a missing or unstartable `caffeinate` warns and the run carries on. Dry
  runs hold nothing. Checked live on this host: `pmset -g assertions` listed the `caffeinate` assertions while held and
  the process was gone after release.
- **Drift (item 2, met)**: every `step end` line now reads `(<status>, <monotonic> s, wall <wall> s)`, the state file
  steps gain `wall_seconds`, and a wall-minus-monotonic drift above `30 s` writes
  `WARN: host suspended ~N s during <step>`.
- **Tests (item 3, met)**: `tests/test_flow_host_power.py` (hermetic, fake `caffeinate` and injected clocks) covers the
  assertion started and released (also on an exception and when `terminate` is ignored), the non-macOS no-op, the
  missing-binary warning, the hold around `main()` on launch and resume, and the drift warning with its threshold;
  `tests/test_flow_log_ownership.py` pins the new `step end` format. `uv run pytest`: 794 passed.
- **Limit**: a closed lid on battery still sleeps the host; the drift warning makes that visible.
