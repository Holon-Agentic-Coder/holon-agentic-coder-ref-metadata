---
# holon-agentic-coder-ref-metadata-0480
title: "A network outage at pre-flight ends the flow wrapper and the flow idles until someone relaunches it"
status: completed
type: bug
priority: high
tags:
  - flow
  - harness
  - preflight
  - resilience
  - holon-agentic-coder
created_at: 2026-11-26T05:25:00Z
updated_at: 2026-12-13T16:26:36Z
---

## Problem

The wrapper (`.agents/skills/holon_flow/scripts/run_holon_flow.py`) runs the engine pre-flight probe before every
relaunch, including every relaunch of the Stage 3 overlap poll. The probe retries a transient UNKNOWN only
`DEFAULT_MAX_ATTEMPTS = 3` times with a 2 s pause (`sandbox_executor/preflight.py:26-30,417-435`), so a network outage
of more than about three minutes ends the wrapper with exit 1. Nothing relaunches it: the flow sits idle until a person
or a later session notices.

## Evidence

Evidence: flow time audit of 2026-11-26 (git-ignored `todo/flow-time-audit-2026-11-26.md`, scripts and data in
`todo/flow-time-audit-2026-11-26/`), sample PRs #296 to #316 of holon-agentic-coder.

- 2026-11-25 about 06:24Z (DNS outage): `ledger-fragments-and-promotion` (Bean 0371) was polling a Stage 3 overlap; the
  relaunch printed "Pre-flight probe ... returned transient UNKNOWN on attempt 1/3 ... 2/3 ... UNKNOWN; The probe did
  not finish within 60s" and exited. Next relaunch: 22:52:42Z, **16.5 h** later.
- The same outage failed the `workspace-survival-job-parallel` resolver at 06:29:51Z ("API Error: Can't reach the API
  server ... ENOTFOUND", Bean 0424's class); its resume came at 23:11:31Z (**16.7 h**). The
  `calibration-merge-adapted-file` resync at 07:01:44Z then hit "Docker daemon is not running" (Bean 0466's class) and
  idled to 22:47:59Z.
- Idle after failures with no auto-resume is 2178 of 3260 measured flow-minutes in the sample (67 %): the time between a
  failure and a manual relaunch (this outage, plus 3 h on PR #308 after a `gh pr diff` HTTP 406 discovery failure, Bean
  0433).

## Proposed change

1. The wrapper classifies a pre-flight UNKNOWN whose cause is connectivity (DNS failure, connection refused or reset,
   probe timeout with no reply) as transient and waits with backoff (for example 30 s doubling to 5 min, up to 60 min),
   re-probing, before it gives up. The overlap poll does not re-run the model probe at all when the previous launch
   passed it less than an hour ago.
2. When it does give up, the wrapper exits with a distinct code that the flow supervisor (Bean 0396) treats as "relaunch
   from checkpoint later", not as a terminal failure, and the log says so with a timestamp.
3. Same policy for the engine's role-container failures (Bean 0424) and the Docker probe (Bean 0466), so one outage
   window is handled identically at every point of the flow.

## Expected gain

Turns a multi-hour idle after any outage into the outage's own length plus one backoff step. In this sample: about 16 h
on each of three flows.

## Cost

Small in the wrapper and `preflight.py` (classification and backoff loop); the supervisor hook depends on Bean 0396.

## Notes

- Not a duplicate of Bean 0393 (completed: 3 quick retries and the slow-exit OK case) or Bean 0466 (Docker probe only).
- One-off trigger (the outage), structural cost (no wait-and-resume).

## Progress

- 2026-11-26: in-progress. Flow `flow-preflight-outage-wait-resume` (intent
  `todo/intent-0480-preflight-outage-wait-resume.json`, slug `preflight-outage-wait-resume`), pre-flight scope only
  (wait and resume in `sandbox_executor/cli/preflight.py` via a new `preflight_outage.py`). Wrapper-side and stage-level
  parts are not in this flow.
- 2026-11-26 07:10Z: flow `flow-preflight-outage-wait-resume` (intent slug `preflight-outage-wait-resume`) completed
  Stages 1 to 5 with exit 0. PR #320, head 2ea483bb, consensus APPROVED 3/3 at review iteration 2 (iteration 1
  CHANGES_REQUESTED, fixed by the resolver), calibration report in the PR diff (EV 65.24), MERGEABLE/CLEAN. Human merge
  pending. Scope: `cli/preflight.py`, new `preflight_outage.py`, new test file. The resolver also added a public
  `is_model_error` to `sandbox_executor/preflight.py` (+4 lines, 548 to 552), outside the intent scope; it will trip the
  frozen override once the module-budget PR lands, so rebase or adjust before merging that one. Still open after this
  PR: the wrapper side (distinct exit code for a relaunch-later outcome, skipping the model probe in the overlap poll)
  and stage-level outages (Bean 0424 territory).
- 2026-11-26 08:49Z: PR #320 merged into `main` (`0cd63e0`, 08:46:12Z). `install-holon` rebuilt the images and
  reinstalled `holon` and `holon-coherence`. Flow worktree, its branches and `origin` branches removed.

## Resolution

Delivered across `holon-agentic-coder` and the harness:

- **Pre-flight outage wait (`holon-agentic-coder`, PR #320, `0cd63e0`)**: `sandbox_executor/cli/preflight.py` and
  `preflight_outage.py` retry connectivity UNKNOWN probes with backoff (`30 s` to `300 s`, `3600 s` ceiling) while never
  waiting on auth, quota, model, or runner errors (`test_preflight_outage.py`).
- **Stage-level outages (`holon-agentic-coder`, Bean `0424`, completed)**: transient infra classifier, posting retry (PR
  #700), role exit-125 retry + engine wait (PRs #709, #719), and Stage 5 push retries (PRs #686, #731, #732) are merged
  on `main`.
- **Harness wrapper pre-flight retry, distinct exit code, and overlap probe skip**:
  - `.agents/skills/holon_flow/scripts/flow_outage.py` + `run_holon_flow.py` retry transient connectivity failures in
    `preflight:overlap` and `preflight:base-ci` with backoff (`30 s`, `60 s`, `120 s`), exit with distinct code
    `OUTAGE_RETRY_EXIT_CODE = 4` and a UTC-timestamped relaunch-later log line when either harness pre-flight or engine
    `preflight_outage.py` gives up, and record `status: "parked_outage"` in `.subagent/flow_<slug>_state.json`.
  - Stage 3 overlap-wait relaunches pass `--skip-preflight` to the child `holon flow` call when the previous launch
    passed pre-flight under `3600 s` ago.
  - `.agents/scripts/slot_keeper_wake.py` auto-resumes `parked_outage` flows from `--checkpoint` after cooldown.
  - Note: Docker daemon probe wait in `run_prerequisites_check` (`Bean 0466`) and external session-independent
    daemonisation (`Bean 0396`) remain tracked under their dedicated beans.
- **Verification**: `uv run pytest tests/test_flow_overlap_and_outage.py tests/test_slot_keeper.py`.

## Acceptance

- [x] A pre-flight UNKNOWN caused by connectivity (DNS failure, connection refused or reset, network unreachable, Docker
      daemon or probe timeout) is re-probed with backoff (30 s doubling to 300 s, up to 3600 s cumulative) before giving
      up (delivered by PR #320).
- [x] Auth, quota, expired-key, not-logged-in, model-name, missing-CLI and unsupported-runner results never wait
      (delivered by PR #320).
- [x] Hermetic tests cover the outage wait (delivered by PR #320, `test_preflight_outage.py`).
- [x] When the wait gives up, `run_holon_flow.py` exits with a distinct code meaning relaunch from checkpoint later, not
      terminal failure, and the log says so with a timestamp.
- [x] The Stage 3 overlap poll does not re-run the model probe when the previous launch passed it less than an hour ago.
- [x] The flow supervisor (`slot_keeper_wake.py`; full external daemon in Bean `0396`) treats the distinct exit code as
      relaunch later.
- [x] Engine role-container failures (delivered by Bean `0424`) follow the wait policy; the Docker probe wait in
      `run_prerequisites_check` is tracked separately in Bean `0466`.

## Assumptions

- The supervisor hook depends on Bean 0396 being available. Validated by checking that bean's status when the wrapper
  slice is scoped.
- The stage-level items (Bean 0424 territory) may be delivered by that bean instead. Validated by checking 0424 before
  launching.
