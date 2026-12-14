---
# holon-agentic-coder-ref-metadata-0844
title: "Flow wrapper probes the runner quota and honours an account-wide quota marker before Stage 1"
status: completed
type: task
priority: high
tags:
  - harness
  - flow
  - quotas
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-13T14:50:04Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`). A repeat: `readiness-check` is now `20` rows of the coordinator
failure ledger, `3` of them in this window (`CF-0164`, `CF-0165`, `CF-0166`), and two of the three are the same missing
quota check. Related: `0671` (probe before choosing a runner), `0793` (what a quota abort pushes), `0630`.

### Evidence

- `CF-0164`: flow `hac-testing-preexisting-mark` (bean `0819` slice 2) was launched on
  `antigravity-agent / gemini-4-neon` at `2026-12-08T12:48Z`. Stages 1 and 2 ran (`16.0 s`, `226.9 s`); Stage 3 parked
  `145.8 s` in with an account-wide quota error naming the reset `2026-12-13T10:28Z`. The run ended `exit 1` after
  `399.0 s`.
- `CF-0165`: flow `coh-heldout-open-task-floor` (bean `0831`, `COH #159`) was launched on the same runner at `12:45Z`.
  Stages 1-3 passed; all three Stage 4 reviewers failed with `RESOURCE_EXHAUSTED (code 429)` at `12:54:58Z` (`160.3 s`
  review iteration lost, a ledger commit pushed as a head). The wrapper then entered `limit-wait` and announced a resume
  at `21:31 AEDT` for a reset `117 h` away; the coordinator stopped it after `183 s`.
- `hac-devhost-prettier-pin` (bean `0832`) was launched on the same runner at `12:51Z`, six minutes after the first
  launch; nothing told it that the account was close to its limit.
- All three were resumed on `claude-agent / claude-fable-5-2` under the maintainer's runner switch and finished.

### Proposed change

In `.agents/skills/holon_flow/scripts/run_holon_flow.py` (pre-flight) and `.agents/scripts/launch_readiness.py`:

1. Add a `preflight:quota` step that runs a one-turn probe of the chosen runner and model (the engine's
   `run_preflight_probe`) and refuses the launch when the probe reports a quota error, printing the reset time.
2. When any flow parks on an account-wide quota error, the wrapper writes a marker (runner, model, reset time) under
   `~/.holon/`; `preflight:quota` reads it first and refuses without a probe until the reset has passed.
3. `limit-wait` does not wait when the named reset is further away than a set bound (for example `60 min`): it exits
   with a distinct code and a line that asks for the maintainer's runner decision.

### Expected gain and cost

- Gain: the two parked runs of this window (`399.0 s` and `698.0 s` of wrapper time, one failed review iteration, one
  ledger-only head) and the `3-4 min` each spent stopped before the hand resume; ends a rule (`CF-0164`, `CF-0165`) that
  depends on the coordinator remembering to probe.
- Cost: harness only; one probe turn (a few seconds) per launch, none while a marker is live.
- 2026-12-09T03:48:57Z: Audit 2026-12-09T03:41:32Z (docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md):
  claude-fable-5-2 hit its monthly spend limit at about 02:09Z ("You've hit your monthly spend limit", classified as
  quota with no reset time). All 8 HAC flows in review stepped down to claude-opus-5-5 by themselves, but each first
  lost one 14-16 min review iteration; launches and resumes still pass --model claude-fable-5-2. An account-wide marker
  should also cover a spend limit with no reset time, so new launches start on the next model of the ladder. In-flow
  stickiness is bean 0858; the fast fail is 0857.

## Acceptance

- [x] A launch on a runner whose probe reports a quota error is refused before any worktree is made, with the reset time
      in the message; a test covers it with a fake probe.
- [x] A quota park writes the marker; a second launch on that runner before the reset is refused without a probe; a
      launch after the reset probes again. Tests cover the three cases.
- [x] A `limit-wait` whose reset is beyond the bound exits with its own code and does not sleep; a test covers it.
- [x] `.agents/skills/holon_flow/SKILL.md` describes the step, and `uv run pytest` passes in the harness.

## Resolution

- Added `.agents/skills/holon_flow/scripts/flow_quota.py` and `flow_quota_parse.py` (`<= 350` lines each) for
  `preflight:quota`, active `~/.holon/quota-markers/` markers (account-wide runner markers and model-level spend-limit
  markers), `holon doctor --json` probing, non-quota exclusions (`pi-agent` with `HOLON_LOCAL_LLM`, `--dry-run`,
  `--from-stage calibrate`), and the 60-minute `limit-wait` bound (`LIMIT_WAIT_EXCEEDED_EXIT_CODE = 3`).
- Wired `quota_probe_refusal`, `record_quota_marker`, and `limit_wait_exceeded_message` into
  `.agents/skills/holon_flow/scripts/run_holon_flow.py`, added `quota_probe_refusal` to `.agents/scripts/make_brief.py`,
  documented the behaviour in `.agents/skills/holon_flow/SKILL.md`, and added unit tests in `tests/test_flow_quota.py`.
