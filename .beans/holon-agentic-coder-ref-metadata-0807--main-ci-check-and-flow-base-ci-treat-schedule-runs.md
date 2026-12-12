---
# holon-agentic-coder-ref-metadata-0807
title: "main_ci_check and flow_base_ci treat schedule runs and capacity cancels as main-red or pending"
status: completed
type: bug
priority: high
tags:
  - harness
  - ci
  - post-merge
  - preflight
created_at: 2026-12-07T16:04:32Z
updated_at: 2026-12-07T16:25:38Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`).

### Evidence

- **False-positive `main-red` trigger (`0806`, scrapped):**
  - On `Holon-Agentic-Coder/holon-agentic-coder` `e5ee26ef51f1109b1a988f7da4bf92defdb7ca87` (`PR #667` merge commit,
    `13:28:48Z`), the `push` `Test - Unit` workflow (`run 47830993575`, attempt 2) passed at `15:00:38Z` (after attempt
    1 had `unit (macos-latest, shard 1 of 2)` cancelled pre-step with `runner_name=""`, `steps: []`).
  - Meanwhile, a delayed `schedule` `Test - Unit` workflow (`run 47835136401`, `cron: "23 3 * * *"`, created `13:51:25Z`
    on `e5ee26ef`) hit `unit (macos-latest, shard 2 of 2)` pre-step runner-capacity cancellations (`runner_name=""`,
    `steps: []`) across **3 attempts** before passing on attempt 4 at `15:48:04Z`.
  - `.agents/scripts/main_ci_check.py:120-133` queries `repos/{repo}/commits/{sha}/check-runs?per_page=100` without
    filtering out `schedule` workflow runs (or resolving `push` runs via `actions/runs?head_sha=<sha>&event=push`) and
    includes `"cancelled"` unconditionally in `FAIL_CONCLUSIONS` (`main_ci_check.py:23`). At `14:17:53Z` this triggered
    false-positive critical bean `0806`, holding launches/resumes for `~93 min` until `15:50Z`.
- **`preflight:base-ci` blocked by `schedule` run for 91 minutes:**
  - `.agents/skills/holon_flow/scripts/flow_base_ci.py:63` calls `main_ci_check.settled_ci()`, so `schedule` run
    `47835136401` kept `e5ee26ef` `PENDING` in `preflight:base-ci` even after `push` `47830993575` passed at
    `15:00:38Z`, stalling `5` active flow resumes (`0713s11` `615.1s + 617.6s`, `0713s13` `555.1s`, `0802` `616.3s`,
    `0384v2` `124.4s`, `0747s5` `62.8s` = `43.2 min` wasted `preflight:base-ci` waits).

### Proposed Change

1. In `.agents/scripts/main_ci_check.py`, paginate `commits/{sha}/check-runs` and resolve the commit's `push` workflow
   runs (`repos/{repo}/actions/runs?head_sha={sha}&event=push`) or filter out `schedule` workflow runs so delayed
   `schedule` runs cannot mask `push` status or hold `preflight:base-ci` `PENDING`.
2. Distinguish real code failures from pre-step GitHub runner-capacity cancellations (`conclusion == "cancelled"` with
   `runner_name == ""` and `steps == []` or superseded by a newer passing attempt/run): treat pure capacity cancels as
   `PENDING` (or re-triggerable noise), never as a `MAIN RED` critical code-regression bean.
3. Add hermetic unit tests in `tests/test_main_ci_check.py` and `tests/test_flow_base_ci.py` replaying `e5ee26ef`
   (`47830993575` `push` + `47835136401` `schedule` + `steps: []` cancel).

### Expected Gain & Cost

- Eliminates false-positive `main-red` launch freezes (`~93 min` on `0806`) and `43.2 min` of `preflight:base-ci`
  `schedule` blocks.
- Cost: small bounded update to `.agents/scripts/main_ci_check.py` + unit tests.

## Acceptance

- `main_ci_check.py` ignores `schedule` workflow check runs when verifying `push`-triggered `main` CI (and paginates
  `check-runs` when `>100` runs exist on a commit).
- `main_ci_check.py` does not classify a pre-step runner-capacity cancellation (`conclusion == "cancelled"`,
  `runner_name == ""`, `steps == []`) as `MAIN RED` / critical `main-red` bean.
- `uv run pytest tests/test_main_ci_check.py tests/test_flow_base_ci.py` passes with hermetic regression coverage for
  the `0806` (`e5ee26ef`) scenario.

## Resolution

- Updated [.agents/scripts/main_ci_check.py](.agents/scripts/main_ci_check.py) to paginate
  `commits/{sha}/check-runs?per_page=100`, deduplicate latest attempts by suite/run + job name, exclude `schedule`
  workflow runs (`actions/runs/{run_id}`) whenever non-schedule runs exist on the SHA (failing closed on API errors),
  and classify pre-step GitHub runner-capacity cancellations (`conclusion == "cancelled"`, empty `runner_name` and empty
  `steps` from `actions/jobs/{job_id}`) as `PENDING` instead of `RED`.
- Added hermetic regression tests in [tests/test_main_ci_check.py](tests/test_main_ci_check.py) replaying the `e5ee26ef`
  (`47830993575` push + `47835136401` schedule + `steps: []` capacity cancel) scenario, pre-step vs post-step
  cancellations, API fail-closed fallback, and `>100` check-run pagination.
- Verified with `uv run pytest -q tests/test_main_ci_check.py tests/test_flow_base_ci.py` and `uvx ruff check`.
