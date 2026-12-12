# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T15-57-19Z)

**Trigger:** fifth-merge self-improvement audit (`5` merges since `2026-12-07T12:35:48Z`,
[ecosystem-audit-report-2026-12-07T11-55-38Z.md](ecosystem-audit-report-2026-12-07T11-55-38Z.md)): `HAC #662`
(`792a40866`, bean `0795`), `HAC #663` (`93fa10654`, bean `0713` s9), `HAC #665` (`a3b02765c`, bean `0803`), `HAC #666`
(`2d2573192`, bean `0801`), and `HAC #667` (`e5ee26ef5`, bean `0713` s10); `holon-coherence` had `0` new merges
(`d64ba5740`).\
**Method:** `ecosystem_audit.py --ref origin/main --out-dir todo --json --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T15-57-19Z.json`. Flow timing from the `5` merged PRs' `todo/flow-*.log` files
(`HAC #662`, `#663`, `#665`, `#666`, `#667`) plus `9` halted/re-cut/active flow logs in the window (`0802/#664`,
`0384v1`, `0384v2/#668`, `0392v2/#669`, `0392v3`, `0747s5/#672`, `0713s11/#673`, `0713s12/#670`, `0713s13/#671`);
commits, check-runs, workflow runs, and PR times from GitHub (`234` check runs across `13` CI heads on `#662`–`#667`
plus `e5ee26ef` main checks); coordinator failure ledger `CF-0001..CF-0152` (`153` rows). Target `9.5+ / 10` per aspect
(advisory).

---

## 0. Headline

- **Both `main` branches are 100% GREEN (`HAC` `e5ee26ef5`, `COH` `d64ba5740`):** `HAC main` landed `5` resilience,
  CI-noise, and modularity PRs (`#662`, `#663`, `#665`, `#666`, `#667`); `COH main` held steady at `d64ba5740`.
- **Stage 5 calibration, EV accuracy, and diff compactness improved again:**
  - `5/5` merged PRs (`#662`, `#663`, `#665`, `#666`, `#667`) completed Stage 5 in `149.9s–197.7s` (`2.8m` median) via
    Stage 4 CI reuse and recorded `tokens` (`51/581` = `8.8%` HAC; `11/111` = `9.9%` COH).
  - HAC `ev_error_median` dropped **`12.43 -> 12.37`**, `diff_lines_median` **`492.0 -> 488.5`**,
    `touch_set_precision_mean` **`0.945 -> 0.946`**, `touch_set_recall_mean` **`0.905 -> 0.906`**, and `hot_files`
    dropped **`4 -> 2`**.
  - `#662` (`0795`) shipped automatic `gh pr ready --undo` + on-hold comment lifecycle (`flow/github/pr_halt.py`);
    `#665` (`0803`) separated `pending` from `red` in HAC `base_ci_gate.py` (`1200 s` pending budget + starting-base
    grace); `#666` (`0801`) fixed Stage 4 cancelled-CI rerun registration wait and partial-pending `cancelled` routing.
  - HAC held-out `pass@1` held at **`0.836735 (41/49)`**; COH held-out `pass@1` stays saturated at **`1.0 (35/35)`**
    (`0790`).
- **Six actionable gaps surfaced in this window (`0807`–`0812`):**
  1. **False-positive `0806` `main-red` trigger & `91m` `preflight:base-ci` block (`0807`, new high):** Delayed
     `schedule` `Test - Unit` (`47835136401`, `cron: "23 3 * * *"`, created `13:51:25Z`) ran on `e5ee26ef` alongside
     passing `push` `Test - Unit` (`47830993575`, passed attempt 2 at `15:00:38Z`), hitting `macos-latest` pre-step
     cancellations (`runner_name=""`, `steps: []`) across `3` attempts before passing at `15:48:04Z`. Because
     `.agents/scripts/main_ci_check.py` queries `/commits/{sha}/check-runs?per_page=100` without ignoring `schedule`
     runs and classifies `"cancelled"` unconditionally in `FAIL_CONCLUSIONS`, it opened false-positive critical bean
     `0806` (`14:17:53Z`, `~93 min` launch freeze) and kept `flow_base_ci.py` `preflight:base-ci` `PENDING` until
     `15:48Z` (`43.2 min` of wasted resume waits across `#673`, `#671`, `#664`, `#668`, `#672`). Companion HAC
     `ci_head_checks.py` (`probe_head_checks`) has the same `schedule`-suite blind spot (`0809`, new high).
  2. **`0803` closed without its harness `flow_base_ci.py` half (`0808`, new high):**
     `.agents/skills/holon_flow/scripts/flow_base_ci.py:20` still hardcodes `DEFAULT_TIMEOUT_SECONDS = 600` (and lacks
     starting-base grace). After `PR #665` merged (`13:28:11Z`) and `0803` was marked `completed`, `flow_base_ci.py`
     still aborted `0713s11` (`615.1s`, `617.6s`) and `0802` (`616.3s`) at `600 s` on `pending` `e5ee26ef`.
  3. **Stage 4 re-runs full 3-reviewer ensembles after `3/3 APPROVED` on `PENDING_CI` resume (`0810`, new high):**
     `loop_iteration.py` (`_sync_and_review_iteration`) never checks `diff_gate_holds(context, repo_dir, head)` before
     dispatching all 3 reviewers. During `macos-latest` runner backlog (`13:30Z–15:30Z`), **4 flows** (`#664`, `#671`,
     `#672`, `#673`) hit the `1800 s` Stage 4 CI wait budget after `3/3 APPROVED` and re-ran full 3-reviewer passes on
     `15:56Z` resume (`full (no reviewable change)`), while `#670` and `#664` repeated full 3-reviewer passes on
     pre-`#666` / retry-capped `macos-latest` cancels (`~72 min` wasted reviewer passes across the 5 flows).
  4. **Post-`#655` (`0799`) `tool_call_count` still `null` on live `antigravity-agent` `1.5.25` turns (`0811`, new
     normal):** All `5/5` new merged executions (`#662`–`#667`) plus `PR #670` (running `9d933e61d`, post-`#655`)
     recorded `tokens` yet emitted `tool_call_count: None`, leaving `tool_call_failure_rate: NOT_MEASURED`.
  5. **Shallow wrappers regressed `222 -> 224` (`0812`, new normal):** While `#663` and `#667` (`0713` s9–s10) inlined
     wrappers, `#662` added 3 wrappers in `flow/github/adapter.py`, `#665` added 3 in `base_ci_gate.py`, and
     `flow/pipeline.py` added `_run_child_pipeline` because `scripts/check_shallow_wrappers.py` still permits `310`
     (`0.0765`).
  6. **Repeat `intent-scope` failures (`CF-0151`, `CF-0152`) & omitted batch row (`#667`):** `CF-0151` (`0384` v1
     `forwarded_env()` vs `test_container_launch_characterisation.py`, extended `0794`) and `CF-0152` (`0392` v2
     `PR #669` `flow -> entrypoint` import-cycle ratchet `15->16`, extended `0685`) pushed `intent-scope` to `56/153`
     (`92.8%` repeat rate); `PR #667` merged outside `batch-readiness.jsonl` row 30 (`0791`).

---

## 1. Metrics (current vs `2026-12-07T11-55-38Z`)

| Metric                               | `holon-agentic-coder@e5ee26ef5`                           | `holon-coherence@d64ba5740`                |
| ------------------------------------ | --------------------------------------------------------- | ------------------------------------------ |
| Non-test files / LOC                 | 492 / 72,251 (+1 / +371)                                  | 116 / 14,209 (=)                           |
| Test files / LOC / tests             | 537 / 144,344 / 6,624 (+2 / +915 / +30)                   | 108 / 28,224 / 1,454 (=)                   |
| Return-typed / typechecker           | 100.0% / mypy (4,471/4,471, +11)                          | 100.0% / mypy (847/847, =)                 |
| Files >200 / >350 / >400 / >900      | 116 / 17 / 15 / 0 (+1 / = / = / =)                        | 14 / 3 / 0 / 0 (=)                         |
| Max CC / max nesting / noqa          | 15 / 6 / 22 (=)                                           | 14 / 4 / 5 (=)                             |
| Shallow wrappers                     | 224 (5.0%, +2 / =pp; `#662/#665` added 6 vs `#663/#667`)  | 49 (5.8%, =)                               |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 10, =)                              | 0 / 0 / 5 (shrinkable 9, =)                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                           | 0 / 5 / 0 (=)                              |
| Docstrings / `# why:` / other prose  | 9 / 965 / 3 (= / +1 / =)                                  | 0 / 40 / 0 (=)                             |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                               | 11 / 5 (=)                                 |
| `unittest` imports / tests >900L     | 0 / 0 (`test_agent_runner.py` 900L, `test_flow_e2e` 899L) | 0 / 0 (=)                                  |
| Import SCCs / top hub / unimported   | 1 / `flow` 163 / 0 (= / +1 / =)                           | 0 / `settings` 28 / 0 (=)                  |
| Unpinned Actions / Docker FROM       | 0 / 0                                                     | 0 / 0                                      |
| Pending fragments files/rows; chrono | 981 / 11,020 (+15f / +97r); 0                             | 264 / 2,527 (=); 16                        |
| Reverts / guardrail touches (w=50)   | 0 / 1 (=)                                                 | 0 / 5 (=)                                  |
| Touch-set precision / recall         | **0.946** / **0.906** (+0.001 / +0.001)                   | 0.990 / 0.992 (=)                          |
| EV error median / bug drag           | **12.37** / 23 (`12.43 -> 12.37`)                         | 0.56 / 0 (=)                               |
| Held-out pass@1                      | **0.836735 (41/49)** (=)                                  | **1.0 (35/35)** (=; saturated -> **0790**) |
| Duration median / tokens             | 959.5 s / 132,132.0 (`n=51/581` = `8.8%`, `5/5` new)      | 246.1 s / 84,217.0 (`n=11/111` = `9.9%`)   |
| `main` CI                            | **green** (`e5ee26ef5` after reruns; `0806` scrapped)     | **green** (`d64ba5740`; 0 new merges)      |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved (`shallow_wrappers` `266 -> 224`,
`touch_set_precision_mean` `0.935 -> 0.946`, `max_cc` `222 -> 15`, `return_typed_pct` `99.6% -> 100.0%`), 4 unchanged, 1
regressed (`pending_fragment_files` `423 -> 981`, waiting on `HOLON_LEDGER_BOT_TOKEN` -> `0636`), 1 `NOT_MEASURED`
(`pass_at_1` skipped in latch diff). Explicit `NOT_MEASURED` gaps across both targets: `tool_call_failure_rate` (`0/5`
new post-`#655` runs recorded `tool_call_count` -> **0811**), `context_compaction_loss`, `test_flakiness_rate` (`0759`),
and `patch_to_verdict_latency_seconds` (`0759`).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`HAC` `e5ee26ef5`, `COH` `d64ba5740`); `5/5` merged PRs (`#662`, `#663`,
  `#665`, `#666`, `#667`) completed Stage 5 in `149.9s–197.7s` (`2.8m` median) and all `5` recorded `tokens` (`51/581`),
  pulling `ev_error_median` `12.43 -> 12.37` and `diff_lines_median` `492.0 -> 488.5`; `#662` (`0795`), `#665` (`0803`
  HAC), `#666` (`0801`), `#663`/`#667` (`0713` s9–s10) all delivered key resilience/modularity fixes; `0` Stage 2 `90s`
  stall kills; `0` reverts; `0` `--skip-review`.
- **Could be better:** Delayed `schedule` `47835136401` + `macos-latest` pre-step cancels triggered false-positive
  `0806` `main-red` (`~93m` freeze) and `43.2m` of `preflight:base-ci` resume blocks (**0807**, **0809**); `0803` closed
  without updating harness `flow_base_ci.py` `600 s` timeout (**0808**); `4` active flows hit Stage 4 `1800 s`
  `PENDING_CI` after `3/3 APPROVED` and re-ran full 3-reviewer ensembles on resume (**0810**); `0/5` post-`#655` runs
  recorded `tool_call_count` (**0811**); `shallow_wrappers` ticked up `222 -> 224` (**0812**); `CF-0151`/`CF-0152`
  repeated `intent-scope` omissions (`0794`/`0685`); `#667` merged outside `batch-readiness.jsonl` row 30 (`0791`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)  | gap | COH (delta)  | gap | Bean that closes the gap                                                                                               |
| --- | ----------------------------- | ------------ | --- | ------------ | --- | ---------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)      | 0.5 | **9.6** (=)  | —   | HAC: **0531** (last SCC, `flow` hub `163`); **0685** (`CF-0152` `flow -> entrypoint` ratchet). COH at bar.             |
| 2   | Modularity & sizing           | 8.6 (=)      | 0.9 | 9.3 (=)      | 0.2 | HAC: **0713** (`<3%`), **0812** (tighten `310` ratchet after `222->224`), **0746**, **0537**. COH: **0637**.           |
| 3   | Complexity & control flow     | 9.4 (=)      | 0.1 | **9.5** (=)  | —   | HAC: **0747** (4 scripts `nesting=5..6`, 22 `PLR` `noqa`; PR `#672` active). COH at bar.                               |
| 4   | Clean code & idiomatic Python | 8.9 (=)      | 0.6 | 9.4 (=)      | 0.1 | HAC: `100.0%` typed (`4,471`); **0533**, **0223** (`61` `sys.exit`). COH: `11` `sys.exit`.                             |
| 5   | Self-documenting code         | **9.8** (=)  | —   | **9.6** (=)  | —   | Both at bar (`965` / `40` `# why:` in src).                                                                            |
| 6   | Extensibility & seams         | 9.0 (=)      | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270** (`#662` `pr_halt` / `#665` `HeadChecksAdapter` Protocols clean); COH: `experimental/` clean.             |
| 7   | Verification & determinism    | 9.4 (=)      | 0.1 | **9.5** (=)  | —   | HAC: `+30` tests (`6,624`), `test_agent_runner.py` `900L` (`0L` headroom -> **0685**), **0759**, **0807**. COH at bar. |
| 8   | Resilience & failure modes    | **9.7** (=)  | —   | **9.5** (=)  | —   | Both at bar; polish in **0807**, **0808**, **0809**, **0802**, **0696**, **0739**.                                     |
| 9   | Security & guardrails         | **9.5** (=)  | —   | **9.6** (=)  | —   | Both at bar (`0` reverts, `0` unpinned Actions/Docker, `0.946`/`0.990` precision); **0800**.                           |
| 10  | Observability & knowledge     | 8.3 (=)      | 1.2 | 7.8 (=)      | 1.7 | HAC: **0811** (`tool_call_count` null post-`#655`), **0636** (`981` pending), **0412**. COH: `264` pending.            |
| 11  | Self-improvement efficacy     | 9.4 (=)      | 0.1 | 9.1 (=)      | 0.4 | HAC: `ev_err` `12.43 -> 12.37`, **0807**, **0808**, **0791**, **0794**, **0685**. COH: **0790** (`1.0` sat).           |
| 12  | Loop efficiency & economics   | 8.2 (=)      | 1.3 | 8.7 (=)      | 0.8 | HAC: `5/5` S5 `<=3.3m`, `diff_med` `488.5`; **0810** (`~72m` S4 re-reviews), **0807**, **0808**, **0383**, **0403**.   |
|     | **Mean (12 aspects)**         | **9.10** (=) |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.           |

---

## 3. Per-step timing (`todo/flow-*.log`, `5` merged flows + `9` halted/re-cut/active window flows)

Format: `count / median / longest`. Merged flows: `0795`=`#662`, `0713s9`=`#663`, `0803`=`#665`, `0801`=`#666`,
`0713s10`=`#667`. Halted/re-cut/active flows in window: `0802`=`#664`, `0384v1` (halted), `0384v2`=`#668`,
`0392v2`=`#669` (draft/halted), `0392v3`, `0747s5`=`#672`, `0713s11`=`#673`, `0713s12`=`#670`, `0713s13`=`#671`.

| Step                                                             | Window flows (`5` merged + `9` halted/re-cut/active logs)                                                                                                           | Class                        |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| Pre-flight (initial launch)                                      | 14 / 13.2s / 43.6s (`min 3.6s`; `0392v3` `43.6s` incl. `32.1s` `base-ci`)                                                                                           | working                      |
| Pre-flight (resume)                                              | 14 / 62.6s / 8.2m (`min 1.2s`; `0795` `491.3s`, `0384v1` `461.3s`, `0384v2`/`0713s11`/`0713s13` `93.6s–93.9s`)                                                      | working + churn              |
| Pre-flight (stopped: `base-ci` / `intent-coverage`)              | 12 / 31.6s / 10.3m (`6` `base-ci` stops `62.8s–617.6s` on `e5ee26ef` `schedule` + `600s`; `6` `0.0s–0.5s` `intent-cov` stops)                                       | churn (`0807`/`0808`/`0775`) |
| Stage 1 intent (success)                                         | 14 / 19.1s / 37.6s (`min 16.3s`)                                                                                                                                    | working                      |
| Stage 2 plan (success)                                           | 16 / 4.1m / 6.1m (`min 210.4s`; `0` `90s` stall kills)                                                                                                              | working                      |
| Stage 3 execute (success)                                        | 12 / 17.1m / 29.2m (`min 871.8s` `0384v2`; max `1751.1s` `0392v2`)                                                                                                  | working                      |
| Stage 3 execute (failed: `base_ci_gate` / `touch_set` / `quota`) | 9 / 10.1m / 20.2m (`0795`/`0384v1`/`0392v2` `605s` `base_ci_gate`; `0803`/`0713s10` `70s` `11:59Z` quota; `0384v1` `885s`/`855.5s`/`1212s` `CF-0151`)               | churn (`0803`/quota/`0794`)  |
| Stage 4 review (approved run)                                    | 8 / 34.7m / 95.2m (`#663` `692.4s`, `#667` `877.9s`, `#662` `2350.9s`, `#665` `2435.3s`, `#666` `2672.7s`, `#668` `1812.4s`, `#672` `273.3s` res, `#670` `5710.6s`) | working + CI + churn         |
| Stage 4 review (failed/halted run)                               | 5 / 42.8m / 143.9m (`#669` `2115.3s` `CF-0152`; `#671` `2531.5s`, `#673` `2565.9s`, `#672` `4077.1s`, `#664` `8635.2s` on `1800 s` `PENDING_CI`)                    | churn (`0810`/`0685`)        |
| Reviewer ensemble turn (Stage 4 inner)                           | 23 / 11.0m / 14.8m (`min 247.0s` `#672` res; max `890.0s` `#669`; includes re-run passes on `#670` x2, `#664` x2+, `#671`, `#672`, `#673`)                          | working (+ churn `0810`)     |
| Resolver turn (Stage 4 inner)                                    | 7 / 13.1m / 15.9m (`#662` `935s`, `#665` `802s`, `#666` `787s`, `#664` `703s`, `#668` `496s`, `#669` `952s`, `#672` `638s`)                                         | working                      |
| Stage 4 CI reg wait (clean 3/3 approval -> `Tracking`)           | 11 / 2.0s / 3.0s (`min 1.0s`)                                                                                                                                       | waiting on CI                |
| Stage 4 CI settle wait                                           | 13 / 11.5m / 30.0m (`4` `1800s` timeouts on `#664`/`#671`/`#672`/`#673`; `2` pre-`#666` cancel stops `#670` `1604.5s`/`692.9s`; `7` settled `195.6s–1207.4s`)       | waiting on CI + churn        |
| Stage 5 merged-head CI wait (`0384v2/#668` only)                 | 2 / 16.5m / 33.0m (`1982.0s` `pending` fail + `1.0s` on resume)                                                                                                     | waiting on CI                |
| Stage 5 final-head push/promote + CI reg (`Calibrated -> Track`) | 8 / 33.0s / 35.0s (`min 30.0s`)                                                                                                                                     | working + waiting on CI      |
| Stage 5 final-head CI settle wait                                | 7 / 97.8s / 2.2m (`min 81.6s`; max `130.7s` `#667`)                                                                                                                 | waiting on CI                |
| Stage 5 calibrate (total; incl. CI waits)                        | 7 ok / 2.8m / 3.3m (`148.4s–197.7s`); 1 failed (`#668` `1998.5s` `33.3m`)                                                                                           | work + CI                    |
| Wrapper `verify`                                                 | 7 / 4.0s / 4.4s (`min 3.8s`)                                                                                                                                        | working                      |
| Idle gaps (halt/abort-to-resume)                                 | 26 / 2.2m / 69.9m (`min 15.0s`; `0747s5` `4196s`, `0384v2` `4188s`, `0713s13` `3981s` during `0806` + `schedule` freeze)                                            | idle                         |
| PR open -> maintainer merge (`5` merged PRs)                     | 5 / 68.6m / 87.7m (`min 32.9m` `#667` – `max 87.7m` `#662`)                                                                                                         | waiting on a human           |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn  | `NOT_MEASURED` (image built at `9d933e61d` had `#651` yet wrapper timing table only captures total `ens_turn`; `S1`/`S3` splits not split)                          | `NOT_MEASURED`               |

**Churn to reach both gates (`5` merged PRs: `HAC #662`, `#663`, `#665`, `#666`, `#667`):**

- `57` commits total, **`37` (`64.9%`, vs `37.5%`)** bookkeeping/sync commits across **`13`** CI heads and **`234`**
  check runs (`229` passed, **`4`** failed on iter 1, **`1`** cancelled on `#665` iter 1).
- Stage 4 review iterations: **`2/5` (`40.0%`)** approved in 1 pass (`#663`, `#667`); `#662`, `#665`, `#666` each
  resolved real iter-1 findings/tests in `1` resolver pass (`13.1m–15.6m`) and approved cleanly on iter 2.

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0152`, 153 rows; repeat rate 92.8%)

- **New rows (`2`):**
  - `CF-0151` (`intent-scope`, `0384` v1 `hac-container-agent-stall-env`): `launcher/container_env.py:forwarded_env()`
    edited `HOLON_AGENT` without grepping `tests/test_container_launch_characterisation.py` (`env_file_lines`
    snapshots), wasting 3 Stage 3 failures (`885s`, `855.5s`, `1212s`, `~49.2m` executor time) before v2 (`PR #668`) ->
    extended **`0794`**.
  - `CF-0152` (`intent-scope`, `0392` v2 `PR #669`): `entrypoint/review_markdown_gate.py` + `flow/review/resolver.py`
    (`349/350L`) omitted acyclic shared leaf `sandbox_executor/plan_paths.py`, tripping `flow -> entrypoint`
    import-cycle ratchet (`15->16`) in Stage 4 iter 1 (`~35.3m` Stage 4 + `~64.6m` flow run) -> extended **`0685`**.
- **Unrecorded repeat patterns observed in window:**
  - `stale-image` preflight aborts (`CF-0143` / `CF-0144` pattern) recurred on `0795/#662` (`31.6s -> 2.1s`), `0384v1`
    (`1.3s -> 2.6s`), and `0392v2/#669` (`62.5s -> 2.3s`) right after `11:32Z` merges prior to rebuild -> extended
    **`0696`**.
  - `HAC #667` merged at `13:28:47Z` without being included in `batch-readiness.jsonl` row 30 (`13:14:13Z`, which
    certified `#662 #663 #665 #666`) -> extended **`0791`**.
  - `6/14` initial launches (`s9`, `0803`, `0801`, `s10`, `0802`, `0747s5`) hit `0.0s–0.5s` `intent-coverage` stops
    before retry -> extended **`0775`**.

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                              |
| -------- | -------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **0807** | new      | 7, 8, 11, 12 / CI   | Ignore `schedule` runs + pre-step `steps: []` capacity cancels in `main_ci_check.py` / `flow_base_ci.py` (`0806` root cause)   |
| **0808** | new      | 8, 11, 12 / harness | Complete `0803` harness half: `flow_base_ci.py` `600 s -> 1200 s` (`HOLON_BASE_CI_PENDING_SECONDS`) + resume base grace        |
| **0809** | new      | 8, 12 / HAC CI      | Exclude `schedule` workflow suites from `ci_head_checks.probe_head_checks` / `base_ci_gate.py` on `origin/main`                |
| **0810** | new      | 12 / Stage 4        | Skip re-running 3-reviewer ensemble in `loop_iteration.py` when `diff_gate_holds` (`~72m` churn) + configurable CI wait budget |
| **0811** | new      | 10, 12 / telemetry  | Capture real `agy 1.5.25` stream-JSON lines so `tool_call_count` / `tool_call_failure_rate` go live post-`#655` (`0799`)       |
| **0812** | new      | 2 / modularity      | Tighten `scripts/check_shallow_wrappers.py` `310` ceiling after `#662/#665` regressed `222 -> 224`                             |
| **0794** | extended | 11 / launch guard   | Add `CF-0151` (`forwarded_env()` -> `test_*characterisation*.py` `env_file_lines` caller scan)                                 |
| **0685** | extended | 1, 7, 11 / launch   | Add `CF-0152` (`flow -> entrypoint` import-cycle ratchet check) + `test_agent_runner.py` `900/900L` (`0L` headroom)            |
| **0791** | extended | 11, 12 / readiness  | `HAC #667` merged outside `batch-readiness.jsonl` row 30; `3` leftover worktrees in `apps/holon-agentic-coder`                 |
| **0775** | extended | 12 / harness        | `6/14` initial `intent-coverage` `0.0s–0.5s` stops; `intent-scope` CF rows `54 -> 56` (`92.8%`)                                |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@d64ba5740` stays saturated at `pass_at_1 = 1.0 (35/35)` (recommend bump to `high`)                  |
| **0759** | extended | 7 / verification    | `234` check runs (`#662–#667`), `4` `1800s` S4 backlog timeouts, `0806` `schedule` cancels; `flakiness` still `NOT_MEASURED`   |
| **0383** | extended | 12 / Stage 5        | `5/5` merged Stage 5 `149.9s–197.7s` (`2.8m` med); `0384v2/#668` hit `1998.5s` (`33.3m`) S5 fail before `148.4s` pass          |
| **0403** | extended | 12 / pipeline       | Bookkeeping/sync `37/57` (`64.9%`) across `13` CI heads & `234` check runs (`229` passed, `4` failed, `1` cancelled)           |
| **0696** | extended | 8, 12 / pre-flight  | `3` pre-rebuild stale-image aborts (`#662`, `0384v1`, `#669`) after `11:32Z` merges (recommend bump to `high`)                 |
| **0739** | extended | 8, 11 / Stage 5     | `5/5` merged PRs finished Stage 5 prior to merge; recommend bump to `high` for remaining AC1/AC3 slice                         |

_(Active/in-flight beans `0384`, `0392`, `0802`, `0747`, `0713` observed read-only without editing `.beans/*.md`.
Completed in window: `0795`, `0801`, `0803` [HAC half], plus `0713` Slices 9–10; `0804`, `0805` in harness; `0806`
scrapped.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@e5ee26ef5` (`13/13` push checks + `4/4` rerun
  unit checks on `e5ee26ef`) and `holon-coherence@d64ba5740` (`6/6` workflows).
- **`5/5` merged PRs** (`#662`, `#663`, `#665`, `#666`, `#667`) completed Stage 5 in **`149.9s–197.7s`** (`2.8m` median)
  and recorded `tokens` (`51/581`), lowering HAC `ev_error_median` **`12.43 -> 12.37`**, `diff_lines_median`
  **`492.0 -> 488.5`**, `touch_set_precision_mean` **`0.945 -> 0.946`**, and `hot_files` **`4 -> 2`**.
- **`0` Stage 2 `90s` stall kills**, **`0` reverts** (`0/50`), **`0` `--skip-review`** in window, **`0` bare `except` or
  silent `pass`**, **`0` unpinned Actions / Docker `FROM`**, **`100.0%` return-typed** in both targets, **`0` test files
  `>900L`** in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T07:21:49Z` | `holon-agentic-coder` | `7984828a5` | **0.836735** | **41 / 49**    |
| `2026-12-07T07:21:49Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T10:54:44Z` | `holon-agentic-coder` | `76dcaa483` | **0.836735** | **41 / 49**    |
| `2026-12-07T10:54:44Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T11:55:38Z` | `holon-agentic-coder` | `9d933e61d` | **0.836735** | **41 / 49**    |
| `2026-12-07T11:55:38Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
| `2026-12-07T15:57:19Z` | `holon-agentic-coder` | `e5ee26ef5` | **0.836735** | **41 / 49**    |
| `2026-12-07T15:57:19Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
