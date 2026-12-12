# Holon Ecosystem Architecture & Source-Code Audit (2026-12-08T10-08-58Z)

**Trigger:** session-start self-improvement audit. `4` merges since the `2026-12-07T20:58:40Z` entry
([ecosystem-audit-report-2026-12-07T20-51-56Z.md](ecosystem-audit-report-2026-12-07T20-51-56Z.md)): `HAC #664`
(`c7206a516`, bean `0802`), `HAC #672` (`0d6918251`, bean `0747` s5), `HAC #679` (`5898bbabc`, bean `0767` v2) and
`HAC #680` (`f238db021`, bean `0815`), all merged `2026-12-08T02:24:09Z-02:25:03Z`; `holon-coherence` had `0` new merges
(`d64ba5740`).\
**Method:** `ecosystem_audit.py --out-dir docs --history-dir docs --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees at `origin/main` (never `apps/*/main`; no `uv --project` against a `main`
worktree, `CF-0153`), JSON snapshot at `todo/ecosystem-audit-report-2026-12-08T10-08-58Z.json`, diffed against
`todo/ecosystem-audit-report-2026-12-07T20-51-56Z.json`. Flow timing from the `5` window logs
(`todo/flow-hac-replan-scope-stale-error-v2.log`, `flow-hac-s4-capacity-cancel-reruns.log`,
`flow-hac-ci-startup-failure-detect.log`, `flow-hac-pr-hold-clear-on-approved.log`, `flow-hac-s4-diffgate-reuse.log`);
GitHub workflow runs since `20:58Z` (`94` runs: `93` success, `1` failure, `0` `startup_failure`); the host power log
(`pmset -g log`); ledger rows read from `origin/main` with `git show`; `.agents/ledger/batch-readiness.jsonl` (`37`
rows) and `coordinator-failures.jsonl` (`156` rows, `CF-0153`..`CF-0155` new). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are green:** `HAC main@f238db021` `7/7` workflows (all four batch-merge commits `c7206a516`,
  `0d6918251`, `5898bbabc`, `f238db021` `7/7`, `0` macOS cancels on `main`); `COH main@d64ba5740` unchanged.
- **The two flows that finished did so without churn:** `#679` and `#680` each reached `3/3 APPROVED` in `1` review
  iteration with `1` pipeline run, `0` reruns, `0` target merges and `0` CI-noise events, and calibrated in `171.5 s`
  and `190.2 s`.
- **`3` of `5` window flows parked, none on a defect in its own change:**
  1. **Host slept for `53.1 min` with `5` flows in flight (`0818`, new, high).** `pmset` records `Software Sleep` on
     battery at `21:17:33Z` and a lid wake at `22:10:41Z`. Four logs show one silent gap of `3,377 s`-`3,915 s`; `0810`
     lost its Stage 3 push to DNS at `21:25:26Z` (`3` attempts in `3 s`) and idled `46.4 min`. The wrapper's monotonic
     step timers hid it: `stage:execute` `1505.1 s` logged vs `4,561 s` wall.
  2. **A test the engine classifies `pre-existing` still halts Stage 4 (`0819`, new, high).** On `#681` the resolver
     pre-push run failed only `test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier` (npm
     `UNABLE_TO_VERIFY_LEAF_SIGNATURE`), was classified `pre-existing`, and halted the loop after `30.7 min` at
     `2/3 APPROVED`; `#680` carried the same failure and was approved `3/3`.
  3. **Unpinned `prettier@latest` behind TLS inspection (`0817`, extended).** It failed `2` Stage 2 re-plans (`0810`,
     `0816`), the `#681` pre-push run and the host combined check; `test_formatting.py:452` has no TLS marker, so the
     test fails where it would skip on `ENOTFOUND`.
- **Tool-call telemetry is live but invisible to both readers:** the `#679` and `#680` execution summary rows record
  `tool_call_count` `69` and `38`, `tool_call_failure_count` `0` (hand count `0 / 107`, `n = 2`). The calibration reads
  the wrong key (`0820`, new) and the audit script drops summary rows (`0821`, new), so both still say null /
  `NOT_MEASURED`.
- **Also reinforced:** `shallow_wrappers` `215 -> 217` under the `310` ceiling (`0812`); four PRs merged after a
  `not-ready` batch row with no later `ready` row (`0791`); `intent-scope` failures `56 -> 58` of `156` (`0794`).

---

## 1. Metrics (current vs `2026-12-07T20-51-56Z`)

| Metric                               | `holon-agentic-coder@f238db021`                                | `holon-coherence@d64ba5740`              |
| ------------------------------------ | -------------------------------------------------------------- | ---------------------------------------- |
| Non-test files / LOC                 | 492 / 72,767 (= / +190)                                        | 116 / 14,209 (=)                         |
| Test files / LOC / tests             | 541 / 146,352 / 6,706 (= / +547 / +24)                         | 108 / 28,224 / 1,454 (=)                 |
| Return-typed / typechecker           | 100.0% / mypy (4,489/4,489, +14)                               | 100.0% / mypy (847/847, =)               |
| Files >200 / >350 / >400 / >900      | 118 / 17 / 15 / 0 (+1 / = / = / =)                             | 14 / 3 / 0 / 0 (=)                       |
| Max CC / max nesting / noqa          | 15 / **5 (-1)** / 22                                           | 14 / 4 / 5 (=)                           |
| Shallow wrappers (audit)             | **217 (4.8%, +2)**                                             | 49 (5.8%, =)                             |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 10, =)                                   | 0 / 0 / 5 (=)                            |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                | 0 / 5 / 0 (=)                            |
| Docstrings / `# why:` / other prose  | 9 / 969 / 3 (= / +2 / =)                                       | 0 / 40 / 0 (=)                           |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                    | 11 / 5 (=)                               |
| Import SCCs / unimported             | 1 / 0 (=)                                                      | 0 / 0 (=)                                |
| Unpinned Actions / Docker FROM       | 0 / 0                                                          | 0 / 0                                    |
| Pending fragments files/rows; chrono | 1,020 / 11,382 (+12f / +118r); 0                               | 264 / 2,527 (=); 16                      |
| Reverts / guardrail touches (w=50)   | 0 / 0 (=)                                                      | 0 / 5 (=)                                |
| Touch-set precision / recall         | **0.947 / 0.909** (+0.001 / +0.001)                            | 0.990 / 0.992 (=)                        |
| EV error median / bug drag           | **12.20** / 23 (`12.23 -> 12.20`)                              | 0.56 / 0 (=)                             |
| Diff lines median                    | **481.0** (`483.0 -> 481.0`)                                   | 346.0 (=)                                |
| Held-out pass@1                      | 0.836735 (41/49) (=)                                           | 1.0 (35/35) (=; saturated -> **0790**)   |
| Duration median / tokens             | 961.9 s / 140,229.0 (`n=64/594` = `10.8%`, `4/4` new)          | 246.1 s / 84,217.0 (`n=11/111` = `9.9%`) |
| Tool calls / failures (hand count)   | 107 / 0 (`n=2` executions; script: `NOT_MEASURED` -> **0821**) | `NOT_MEASURED`                           |
| Coordinator failures / repeat rate   | 156 / 92.9% (`intent-scope` 58, `verification` 7)              | (shared harness ledger)                  |
| `main` CI                            | **green** (`f238db021` 7/7)                                    | **green** (`d64ba5740`; 0 new merges)    |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 1,020`, waiting on `HOLON_LEDGER_BOT_TOKEN` -> `0636`), 1 skipped. Explicit `NOT_MEASURED`:
`context_compaction_loss`, `test_flakiness_rate` (`0759`), `patch_to_verdict_latency_seconds` (`0759`), and
`tool_call_failure_rate` as reported by the script (measured by hand above; `0821`).

**Done well vs could be better:**

- **Done well:** both `main` branches green; `max_nesting` `6 -> 5` (`#672`); `#679`/`#680` approved in `1` iteration
  with `0` churn and `100%` token recording (`64/594`); first live `tool_call_count` rows; `0` reverts, `0` guardrail
  touches, `0` `--skip-review`, `0` `startup_failure` runs, `100.0%` return-typed, `0` test files over 900 lines.
- **Could be better:** host sleep froze every flow for `53 min` (`0818`); a `pre-existing` test failure halts Stage 4
  (`0819`); runtime `prettier@latest` fetch parks flows (`0817`); tool telemetry is written but not read (`0820`,
  `0821`); two new shallow wrappers slipped under the `310` ceiling (`0812`); merges after a `not-ready` row (`0791`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)    | gap | COH (delta)  | gap | Bean that closes the gap                                                                                     |
| --- | ----------------------------- | -------------- | --- | ------------ | --- | ------------------------------------------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 9.0 (=)        | 0.5 | **9.6** (=)  | —   | HAC: **0531** (1 SCC), **0685**. COH at bar.                                                                 |
| 2   | Modularity & sizing           | 8.7 (=)        | 0.8 | 9.3 (=)      | 0.2 | HAC: **0713**, **0812** (`215 -> 217`, `310` ceiling), **0746**, **0537**. COH: **0637**.                    |
| 3   | Complexity & control flow     | 9.4 (=)        | 0.1 | **9.5** (=)  | —   | HAC: **0747** (`nesting 6 -> 5` via `#672`; `noqa=22`, nesting `5` remain). COH at bar.                      |
| 4   | Clean code & idiomatic Python | 8.9 (=)        | 0.6 | 9.4 (=)      | 0.1 | HAC: **0533**, **0223** (`61` `sys.exit`, `75` env reads). COH: `11` `sys.exit`.                             |
| 5   | Self-documenting code         | **9.8** (=)    | —   | **9.6** (=)  | —   | Both at bar (`969` / `40` `# why:`).                                                                         |
| 6   | Extensibility & seams         | 9.0 (=)        | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270**; `CF-0155` shows the `GitForge` protocol trio is an undeclared seam (**0794**).                |
| 7   | Verification & determinism    | 9.4 (=)        | 0.1 | **9.5** (=)  | —   | HAC: **0759**, **0817** (network-dependent `test_formatting` test), **0819**.                                |
| 8   | Resilience & failure modes    | **9.6** (-0.1) | —   | **9.5** (=)  | —   | At bar; `3/5` flows parked on environment: **0817**, **0819**, **0818**, **0424**.                           |
| 9   | Security & guardrails         | **9.5** (=)    | —   | **9.6** (=)  | —   | Both at bar (`0` reverts, `guardrail=0`, `skip_review=0`, `0` unpinned).                                     |
| 10  | Observability & knowledge     | **8.4** (+0.1) | 1.1 | 7.8 (=)      | 1.7 | HAC: tool telemetry live (`107 / 0`); **0820**, **0821**, **0636** (`1,020` pending), **0412**.              |
| 11  | Self-improvement efficacy     | 9.4 (=)        | 0.1 | 9.1 (=)      | 0.4 | HAC: `ev_err` `12.20`; **0791** (merge after `not-ready`). COH: **0790** (`1.0` saturated).                  |
| 12  | Loop efficiency & economics   | 8.1 (=)        | 1.4 | 8.7 (=)      | 0.8 | HAC: **0818** (`53 min` freeze x 5), **0810**, **0819**, **0403** (`3/6` heads bookkeeping), **0383**.       |
|     | **Mean (12 aspects)**         | **9.10** (=)   |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security. |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals; the script
emits signals only.

---

## 3. Per-step timing (`5` window flow logs)

Format: `count / median / longest`. Flows: `0767v2` = `#679` (merged), `0815` = `#680` (merged), `0814` = `#681` (halted
Stage 4, draft), `0816` (halted Stage 2 re-plan, no PR), `0810` (halted Stage 2 re-plan after one resume, no PR). `#664`
and `#672` finished before the window and only merged in it. Durations are the wrapper's monotonic `step end` values;
where the host slept, the wall time is given as well.

| Step                                   | Window flows                                                                                                    | Class                     |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------- |
| Pre-flight (ok; 5 launches + 1 resume) | 6 / 12.3 s / 13.1 s (resume `4.7 s`; `overlap` 3.7-4.4 s, `base-ci` 4.5-4.9 s, `worktree` 3.0-3.8 s)            | working                   |
| Pre-flight (stopped)                   | 0                                                                                                               | —                         |
| Stage 1 intent                         | 5 / 21.8 s / 28.2 s (min `16.4 s`)                                                                              | working                   |
| Stage 2 plan (success)                 | 5 / 246.3 s (4.1 m) / 293.3 s (4.9 m) (min `193.0 s`; `0` stall kills)                                          | working                   |
| Stage 2 re-plan (failed, Prettier TLS) | 2 / 341.6 s / 370.0 s (`0816` `313.1 s`, `0810` `370.0 s`; planner turn finished, format step failed)           | churn (`0817`)            |
| Stage 3 execute (success)              | 3 / 1505.1 s (25.1 m) / 1566.3 s (26.1 m); wall `1,315 s`, `4,561 s`, `4,623 s`                                 | working + host sleep      |
| Stage 3 execute (failed)               | 3 / 1472.2 s / 2109.6 s (`0816` touch set `35.2 m`; `0810` DNS push `24.5 m`; `0810` resume touch set `58.8 s`) | churn (`0794`, `0424`)    |
| Stage 3 admission / overlap wait       | 5 / 0 s (no overlap; `--no-wait-on-overlap`)                                                                    | —                         |
| Stage 4 review (approved)              | 2 / 805.2 s (13.4 m) / 935.8 s (15.6 m); `1` iteration each; `0767v2` wall `3,731 s`                            | working + CI + host sleep |
| Stage 4 review (failed)                | 1 / 1840.6 s (30.7 m) (`0814`: resolver pre-push halt on `pre-existing` test)                                   | churn (`0819`)            |
| Reviewer ensemble turn                 | 3 / 14.7 m / 15.1 m (min `10.7 m`)                                                                              | working                   |
| Resolver turn                          | 1 / 15.3 m (incl. `291.7 s` test run; halted)                                                                   | churn (`0819`)            |
| Stage 4 CI wait                        | inside the ensemble turn on both approved flows (`18/18` at verdict on `#679`; `2` pending on `#680`)           | waiting on CI             |
| Stage 5 final-head CI settle           | 2 / 107.0 s / 115.0 s (`99.1 s`, `115.0 s`; `18` passed, `0` other)                                             | waiting on CI             |
| Stage 5 calibrate (total)              | 2 / 180.9 s (3.0 m) / 190.2 s (3.2 m)                                                                           | working + CI              |
| Wrapper `verify`                       | 2 / 4.4 s / 5.0 s                                                                                               | working                   |
| `holon-run` total (success)            | 2 / 2694.4 s (44.9 m) / 2957.6 s (49.3 m); wall `91.5 m` and `100.2 m`                                          | working + host sleep      |
| Host suspended (all flows)             | 5 flows x `53.1 m` (`21:17:33Z-22:10:41Z`); not logged by the wrapper                                           | idle (`0818`)             |
| Idle between stop and resume           | 1 / 46.4 m (`0810`: `21:25:30Z -> 22:11:55Z`)                                                                   | idle (`0818`, `0630`)     |
| Approval -> merge                      | 2 / 228.7 m / 243.4 m (`#680` `214.0 m`, `#679` `243.4 m`)                                                      | waiting on a human        |
| PR open -> merge                       | 3 / 308.3 m / 769.0 m (`#680` `232.6 m`, `#679` `308.3 m`, `#672` `769.0 m`)                                    | mixed                     |

**Not measured in these logs (`0412`):** individual reviewer turn wall times, Stage 3 LLM vs pytest split, individual
push durations, Stage 1 pre-dispatch, Stage 4 CI registration and settle waits when they fall inside the review
container, and the conflict check/merge steps (none ran).

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow            | Pipeline heads (code / bookkeeping) | Pipeline reruns | Review iterations | Made necessary by churn                                                      |
| --------------- | ----------------------------------- | --------------- | ----------------- | ---------------------------------------------------------------------------- |
| `0767v2` `#679` | 2 (1 / 1)                           | 0               | 1                 | 1 bookkeeping head (calibration push)                                        |
| `0815` `#680`   | 2 (1 / 1)                           | 0               | 1                 | 1 bookkeeping head                                                           |
| `0814` `#681`   | 2 (1 / 1)                           | 0               | 1 (halted)        | whole Stage 4 (`30.7 m`): halt on a `pre-existing` test; 1 ledger-only head  |
| `0816`          | 0                                   | —               | 0                 | Stage 3 (`35.2 m`) discarded on touch set; re-plan failed on Prettier TLS    |
| `0810`          | 0                                   | —               | 0                 | push lost to DNS during host sleep; touch-set re-plan failed on Prettier TLS |

`60` pull-request workflow runs across `6` heads: `59` success, `1` failure (`Test - Unit` on `#681` `62eca357`:
`unit (macos-latest, shard 2 of 2)` cancelled after `15.0 m`); `3/6` heads (`50%`) were bookkeeping-only (`0403`).

---

## 5. Remediation matrix

| Bean     | Status   | Aspect / area        | Evidence in this window                                                                                      |
| -------- | -------- | -------------------- | ------------------------------------------------------------------------------------------------------------ |
| **0818** | new      | 12, 10 / harness     | Host asleep `53.1 m` with `5` flows in flight; step timers under-report by `~3,056 s`; no log line           |
| **0819** | new      | 8, 7 / Stage 4       | `#681` halted `30.7 m` on a test classified `pre-existing`; `#680` approved with the same failure            |
| **0820** | new      | 10 / calibration     | `actual_evidence.py:92-93` reads `tool_call_failures`; rows write `tool_call_failure_count` -> ACT-CAL null  |
| **0821** | new      | 10 / audit script    | `measure_agent_loop.py:93-98` drops `entry_type: summary` rows; `107 / 0` tool calls reported `NOT_MEASURED` |
| **0817** | extended | 8, 7 / Prettier      | `2` re-plans + `1` pre-push + host combined check failed on `UNABLE_TO_VERIFY_LEAF_SIGNATURE`; no TLS marker |
| **0812** | extended | 2 / modularity       | `215 -> 217`: `awaiting_rerun_start` (`#664`), `_normalised_scope_paths` (`#679`); ceiling still `310`       |
| **0791** | extended | 11 / readiness       | `#664 #672 #679 #680` merged `02:24Z` after row 37 `not-ready` (`23:51:41Z`); no `ready` row                 |
| **0794** | extended | 6, 12 / intent scope | `CF-0154`, `CF-0155`: `intent-scope` `58/156`; `24.5 m` + `35.2 m` of execute before refusal                 |
| **0412** | extended | 10, 12 / timing      | Monotonic timers exclude sleep; per-reviewer, push and Stage 3 split still not logged                        |
| **0403** | extended | 12 / pipeline        | `3/6` PR heads (`30/60` runs) bookkeeping-only                                                               |
| **0424** | extended | 8 / network          | Stage 3 push: `3` attempts in `3 s` on DNS loss, then stage failed                                           |

_(In flight or parked and observed read-only: `0810`, `0813`, `0814` (`#681`), `0816`, `0747`. Completed in window:
`0802` via `#664`, `0767` via `#679`, `0815` via `#680`; `0747` slice 5 via `#672`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches green at every batch-merge commit; `0` macOS capacity cancels on `main` and `0`
  `startup_failure` runs in the window (`94` runs).
- `#679` and `#680`: `1` review iteration, `0` reruns, `0` non-defect churn, Stage 5 `171.5 s` and `190.2 s`, tokens and
  tool-call counts recorded.
- Pre-flight `12.0 s`-`13.1 s` on every launch with `0` `base-ci` or `intent-coverage` stops (the `0807`/`0808`/`0809`
  fixes hold); `0` Stage 2 stall kills.
- No leftover flow containers (`docker ps -a --filter label=holon.flow.run` empty) despite four
  `Out-of-band removal failed ... reaper sweep` log lines: the reaper cleared them.
- `0` reverts, `0` guardrail touches, `0` `--skip-review` mentions, `0` bare `except`, `0` unpinned Actions or Docker
  `FROM`, `100.0%` return-typed, `0` test files over 900 lines, `0` docstring growth.
- `holon/agent-antigravity` image label matches `origin/main@f238db021` (built `02:37:22Z`).

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T15:57:19Z` | `holon-agentic-coder` | `e5ee26ef5` | 0.836735     | 41 / 49        |
| `2026-12-07T15:57:19Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
| `2026-12-07T20:51:56Z` | `holon-agentic-coder` | `38b54c436` | 0.836735     | 41 / 49        |
| `2026-12-07T20:51:56Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
| `2026-12-08T10:08:58Z` | `holon-agentic-coder` | `f238db021` | **0.836735** | **41 / 49**    |
| `2026-12-08T10:08:58Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
