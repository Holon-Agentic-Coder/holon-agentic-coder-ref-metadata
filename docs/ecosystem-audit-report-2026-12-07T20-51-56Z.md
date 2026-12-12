# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T20-51-56Z)

**Trigger:** fifth-merge self-improvement audit (`9` merges since `2026-12-07T16:06:19Z`,
[ecosystem-audit-report-2026-12-07T15-57-19Z.md](ecosystem-audit-report-2026-12-07T15-57-19Z.md)): `HAC #668`
(`d2b5d9f9a`, bean `0384` s1c v2), `HAC #670` (`75341dffe`, bean `0713` s12), `HAC #671` (`76aac2eec`, bean `0713` s13),
`HAC #673` (`b0ece79ae`, bean `0713` s11), `HAC #674` (`e327d1b10`, bean `0392` v3), `HAC #675` (`52af21e45`, bean
`0739`), `HAC #676` (`6af8259bb`, bean `0809`), `HAC #677` (`1aec9bb35`, bean `0811`), and `HAC #678` (`38b54c436`, bean
`0420`); `holon-coherence` had `0` new merges (`d64ba5740`).\
**Method:** `ecosystem_audit.py --ref origin/main --out-dir docs --json --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees (never `apps/*/main`), with matching JSON snapshot saved at
`todo/ecosystem-audit-report-2026-12-07T20-51-56Z.json` and `scripts/check_shallow_wrappers.py` compared on detached
`e5ee26ef5` vs `38b54c436` worktrees. Flow timing from the `9` merged PRs' `todo/flow-*.log` files (`HAC #668`, `#670`,
`#671`, `#673`, `#674`, `#675`, `#676`, `#677`, `#678`) plus `5` open/superseded/active window flow logs (`0802/#664`,
`0747s5/#672`, `0392v2/#669`, `0810`, `0767v2`); commits, check-runs, workflow runs, and PR times from GitHub (`795`
check runs across `143` unique PR heads on `#668`–`#678`, `#664`, `#672`, plus `100` recent Actions runs including `11`
`startup_failure` runs on `#677`/`#678`); `.agents/ledger/batch-readiness.jsonl` (`36` rows) and
`coordinator-failures.jsonl` (`CF-0001..CF-0152`, `153` rows). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are 100% GREEN (`HAC` `38b54c436`, `COH` `d64ba5740`):** `HAC main` landed `9` modularity,
  resilience, CI-hygiene, and telemetry PRs (`#668`, `#670`, `#671`, `#673`, `#674`, `#675`, `#676`, `#677`, `#678`) and
  passed all `7/7` workflows at `38b54c436` (intermediate batch-merge commits `d2b5d9f9a` and `76aac2eec` hit pre-step
  `macos-latest` cancellations on `Test - Unit`); `COH main` held steady at `d64ba5740`.
- **Modularity, EV accuracy, diff compactness, and guardrails improved again:**
  - `ecosystem_audit.py` `shallow_wrappers` fell **`224 -> 215` (`5.0% -> 4.8%`, `-9`)**, and HAC's own
    `scripts/check_shallow_wrappers.py` dropped **`266 -> 247` (`5.88% -> 5.45%`, `-19`)** across `497` files (`4,529`
    functions): `0713` Slices 11–13 (`#670`, `#671`, `#673`) plus `#678` (`flow/github/adapter.py:pr_view_number`)
    removed `21` wrappers, while `#674` added `2` (`plan_paths.py:_is_safe_intent_path`, `_is_under_plans`).
  - `9/9` merged PRs completed Stage 5 in `148.4s–239.5s` (`3.0m` median across `11` window Stage 5 runs) and recorded
    `tokens` (`60/590` = `10.2%` HAC; `11/111` = `9.9%` COH), driving HAC `ev_error_median` **`12.37 -> 12.23`**,
    `diff_lines_median` **`488.5 -> 483.0`**, `touch_set_recall_mean` **`0.906 -> 0.908`**, `hot_files` **`2 -> 0`**,
    `guardrail_touch_count` **`1 -> 0`**, and `skip_review_commit_mentions` **`7 -> 0`**.
  - `#668` (`0384` s1c v2), `#674` (`0392` v3), `#675` (`0739`), `#676` (`0809`), `#677` (`0811`), and `#678` (`0420`)
    shipped container stall env forwarding, shared acyclic `plan_paths.py`, Stage 5 merged-PR guard, `schedule` suite
    exclusion, `agy 1.5.25` `step_type` tool-call parsing, and Stage 4 merged-PR exit detection.
  - `holon/agent-antigravity` rebuilt at `20:33:40Z` from `38b54c436` (carrying `#677`/`0811`), and `0810` + `0767v2`
    launched at `20:49:44Z` and are currently in Stage 3; because no post-`#677` execution has completed Stage 3/5 yet,
    live `tool_call_failure_rate` on `origin/main` remains `NOT_MEASURED` awaiting the first post-`#677` merge.
  - HAC held-out `pass@1` held at **`0.836735 (41/49)`**; COH held-out `pass@1` stays saturated at **`1.0 (35/35)`**
    (`0790`).
- **Actionable gaps surfaced or reinforced in this window (`0814` new; `0813`, `0812`, `0791`, `0790` extended):**
  1. **Zero-check-run `startup_failure` blindness (`0814`, new high):** At `19:12:50Z–19:22:17Z`, **`11` GitHub Actions
     workflow runs** across `#677` (`ac548f90`, `5` runs) and `#678` (`5dabcda5`, `6` runs) failed immediately with
     `conclusion: startup_failure` and `0` jobs (`0` entries on `/commits/{sha}/check-runs`). Because
     `ci_final_head.py:_commit_probe` only queries `/commits/{sha}/check-runs` and `ci_head_checks.py:probe_head_checks`
     skips `/actions/runs?head_sha={sha}` when `checks` is empty, Stage 5 polled the full `180 s` (`181.0 s` each) and
     emitted `final head CI: unknown (no checks registered for the pushed head)` (`Not merge-ready`) instead of
     detecting `startup_failure` and retrying/failing cleanly.
  2. **Stage 4 CI noise 1-rerun cap routes `macos-latest` capacity cancels to the resolver (`0813`, extended):** Across
     the `9` merged PRs, **`21/579` (`3.6%`)** check runs were `cancelled` (`0` real failures), almost all pre-step
     `unit (macos-latest)` runner-acquisition cancels (`runner_name=""`, `steps: []`). Because
     `ci_noise_rerun.py:rerun_noise_once` caps reruns at 1 per commit SHA, repeated macOS capacity cancels on `#675`
     (`17:29Z`), `#676` (`17:32Z`, `18:12Z`), `#677` (`17:15Z`, `18:06Z`, `18:43Z`), and `#678` (`18:18Z`, `18:57Z`)
     triggered `CI noise on <sha> still red after its rerun: sent to the resolver`, driving `7` wasted resolver turns
     - full re-reviews and inflating Stage 4 to **`70.7m` (`#675`), `97.9m` (`#676`), `126.0m` (`#678`), `140.7m`
       (`#677`)** and `open->merge` to **`213.8m–244.3m`**.
  3. **`check_shallow_wrappers.py` `247` vs `310` slack & `247` vs `215` AST divergence (`0812`, extended):**
     `check_shallow_wrappers.py` still pins `DEFAULT_MAX_WRAPPER_COUNT = 310` (`63` above `247`), `#674` added `2` new
     wrappers in `plan_paths.py`, and `check_shallow_wrappers.py` (`247`) diverges from `ecosystem_audit.py` (`215`) on
     `47` vs `15` functions (`ast.BoolOp`/`ast.Attribute`/`ast.Subscript` predicates like
     `is_matching_execution_record`, `is_delivered_record`, `_is_ledger_path`).
  4. **Unverified merges (`#677`, `#678`) & leftover worktree (`0791`, extended):** `#677` (`1aec9bb35`) and `#678`
     (`38b54c436`) merged at `20:29Z` with `0` rows in `.agents/ledger/batch-readiness.jsonl` (row 35 at `18:40:29Z`
     covered `#664..#676`; row 36 at `20:48:55Z` covered `#664 #672`); `hac-measure-s2` (`aac09d5f9`) detached worktree
     remains.
  5. **Coherence `pass@1` `1.0` saturation (`0790`, extended)** and **uninstrumented Stage 4 per-reviewer logs / Stage 3
     splits (`0412`, extended):** `holon-coherence@d64ba5740` remains at `1.0 (35/35)`; `#674`–`#678` wrapper logs still
     omit per-reviewer turn timings.

---

## 1. Metrics (current vs `2026-12-07T15-57-19Z`)

| Metric                               | `holon-agentic-coder@38b54c436`                              | `holon-coherence@d64ba5740`                |
| ------------------------------------ | ------------------------------------------------------------ | ------------------------------------------ |
| Non-test files / LOC                 | 492 / 72,577 (= / +326)                                      | 116 / 14,209 (=)                           |
| Test files / LOC / tests             | 541 / 145,805 / 6,682 (+4 / +1,461 / +58)                    | 108 / 28,224 / 1,454 (=)                   |
| Return-typed / typechecker           | 100.0% / mypy (4,475/4,475, +4)                              | 100.0% / mypy (847/847, =)                 |
| Files >200 / >350 / >400 / >900      | 117 / 17 / 15 / 0 (+1 / = / = / =)                           | 14 / 3 / 0 / 0 (=)                         |
| Max CC / max nesting / noqa          | 15 / 6 / 22 (=)                                              | 14 / 4 / 5 (=)                             |
| Shallow wrappers (audit / ratchet)   | **215 (4.8%, -9 / -0.2pp)**; ratchet **247 (5.45%, -19)**    | 49 (5.8%, =)                               |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 10, =)                                 | 0 / 0 / 5 (shrinkable 9, =)                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                              | 0 / 5 / 0 (=)                              |
| Docstrings / `# why:` / other prose  | 9 / 967 / 3 (= / +2 / =)                                     | 0 / 40 / 0 (=)                             |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                  | 11 / 5 (=)                                 |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                                    | 0 / 0 (=)                                  |
| Import SCCs / top hub / unimported   | 1 / `flow` 164 / 0 (= / +1 / =)                              | 0 / `settings` 28 / 0 (=)                  |
| Unpinned Actions / Docker FROM       | 0 / 0                                                        | 0 / 0                                      |
| Pending fragments files/rows; chrono | 1,008 / 11,264 (+27f / +244r); 0                             | 264 / 2,527 (=); 16                        |
| Reverts / guardrail touches (w=50)   | 0 / **0 (-1)**                                               | 0 / 5 (=)                                  |
| Touch-set precision / recall         | 0.946 / **0.908 (+0.002)**                                   | 0.990 / 0.992 (=)                          |
| EV error median / bug drag           | **12.23** / 23 (`12.37 -> 12.23`)                            | 0.56 / 0 (=)                               |
| Held-out pass@1                      | **0.836735 (41/49)** (=)                                     | **1.0 (35/35)** (=; saturated -> **0790**) |
| Duration median / tokens             | 961.9 s / 141,246.5 (`n=60/590` = `10.2%`, `9/9` new)        | 246.1 s / 84,217.0 (`n=11/111` = `9.9%`)   |
| `main` CI                            | **green** (`38b54c436` 7/7; `d2b5d9f9`/`76aac2ee` macOS cxl) | **green** (`d64ba5740`; 0 new merges)      |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved (`shallow_wrappers` `266 -> 215`,
`touch_set_precision_mean` `0.935 -> 0.946`, `max_cc` `222 -> 15`, `return_typed_pct` `99.6% -> 100.0%`), 4 unchanged, 1
regressed (`pending_fragment_files` `423 -> 1,008`, waiting on `HOLON_LEDGER_BOT_TOKEN` -> `0636`), 1 `NOT_MEASURED`
(`pass_at_1` skipped in latch diff). Explicit `NOT_MEASURED` gaps across both targets: `tool_call_failure_rate` (`#677`
merged at `20:29:06Z` and rebuilt into `holon/agent-antigravity` at `20:33:40Z`; no post-`#677` execution has finished
Stage 3/5 yet), `context_compaction_loss`, `test_flakiness_rate` (`0759`), and `patch_to_verdict_latency_seconds`
(`0759`).

**Done well vs could be better:**

- **Done well:** Both `main` branches are green (`HAC` `38b54c436` 7/7, `COH` `d64ba5740` 6/6); `shallow_wrappers`
  dropped **`224 -> 215`** (`266 -> 247` in `check_shallow_wrappers.py`); `9/9` merged PRs completed Stage 5 in
  `148.4s–239.5s` and recorded tokens (`60/590`), cutting `ev_error_median` `12.37 -> 12.23`, `diff_lines_median`
  `488.5 -> 483.0`, `hot_files` `2 -> 0`, `guardrail_touch_count` `1 -> 0`, and `skip_review_commit_mentions` `7 -> 0`;
  `0` Stage 2 `90s` stall kills; `0` reverts; `0` `--skip-review`; `#664` and `#672` unblocked and cleared holds.
- **Could be better:** `11` GitHub Actions `startup_failure` runs (`0` check-runs) on `#677` and `#678` caused `181.0 s`
  blind Stage 5 timeouts and `final head CI: unknown` (**0814**); `rerun_noise_once`'s 1-rerun cap pushed repeated
  `macos-latest` capacity cancels (`21/579` PR checks) to the resolver on `#675`–`#678`, inflating Stage 4 to
  `70.7m–140.7m` (**0813**); `check_shallow_wrappers.py` retains `310` ceiling (`63` slack) and `47`-function predicate
  drift vs `ecosystem_audit.py` (**0812**); `#677`/`#678` merged without `batch-readiness.jsonl` rows (**0791**); COH
  `pass@1` stays `1.0 (35/35)` (**0790**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)    | gap | COH (delta)  | gap | Bean that closes the gap                                                                                              |
| --- | ----------------------------- | -------------- | --- | ------------ | --- | --------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)        | 0.5 | **9.6** (=)  | —   | HAC: **0531** (1 SCC, `flow` hub `164`; `#674` acyclic `plan_paths.py` clean), **0685**. COH at bar.                  |
| 2   | Modularity & sizing           | **8.7** (+0.1) | 0.8 | 9.3 (=)      | 0.2 | HAC: **0713** (`224->215` `4.8%` / ratchet `266->247`), **0812** (`310` ceiling), **0746**, **0537**. COH: **0637**.  |
| 3   | Complexity & control flow     | 9.4 (=)        | 0.1 | **9.5** (=)  | —   | HAC: **0747** (4 scripts `nesting=5..6`, `noqa=22`; `#672` READY). COH at bar.                                        |
| 4   | Clean code & idiomatic Python | 8.9 (=)        | 0.6 | 9.4 (=)      | 0.1 | HAC: `100.0%` typed (`4,475`); **0533**, **0223** (`61` `sys.exit`). COH: `11` `sys.exit`.                            |
| 5   | Self-documenting code         | **9.8** (=)    | —   | **9.6** (=)  | —   | Both at bar (`967` / `40` `# why:` in src).                                                                           |
| 6   | Extensibility & seams         | 9.0 (=)        | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270** (`#674` `plan_paths`, `#676` `ci_head_checks` clean); COH at `9.4`.                                     |
| 7   | Verification & determinism    | 9.4 (=)        | 0.1 | **9.5** (=)  | —   | HAC: `+58` tests (`6,682`), `0` fails in `795` PR runs; **0759**, **0813** (`30` cancels), **0814** (`startup_fail`). |
| 8   | Resilience & failure modes    | **9.7** (=)    | —   | **9.5** (=)  | —   | Both at bar; polish in **0814** (`startup_failure`), **0813**, **0802**, **0696**.                                    |
| 9   | Security & guardrails         | **9.5** (=)    | —   | **9.6** (=)  | —   | Both at bar (`0` reverts, `guardrail=0`, `skip_review=0`, recall `0.908`, `0` unpinned).                              |
| 10  | Observability & knowledge     | 8.3 (=)        | 1.2 | 7.8 (=)      | 1.7 | HAC: `#677` rebuilt `20:33Z` awaiting 1st merge (`tool_fail` `NOT_MEASURED`), **0636** (`1,008` pend), **0412**.      |
| 11  | Self-improvement efficacy     | 9.4 (=)        | 0.1 | 9.1 (=)      | 0.4 | HAC: `ev_err` `12.37 -> 12.23`, `hot_files` `0`, **0791** (`#677`/`#678` uncertified). COH: **0790** (`1.0` sat).     |
| 12  | Loop efficiency & economics   | **8.1** (-0.1) | 1.4 | 8.7 (=)      | 0.8 | HAC: `diff_med` `483.0`; **0810** + **0813** (`70.7m–140.7m` S4), **0814** (`181s` S5), **0383**, **0403**.           |
|     | **Mean (12 aspects)**         | **9.10** (=)   |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.          |

---

## 3. Per-step timing (`todo/flow-*.log`, `9` merged flows + `5` open/superseded/active window flows)

Format: `count / median / longest`. Merged flows: `0384v2`=`#668`, `0713s12`=`#670`, `0713s13`=`#671`, `0713s11`=`#673`,
`0392v3`=`#674`, `0739`=`#675`, `0809`=`#676`, `0811`=`#677`, `0420`=`#678`. Open/superseded/active window flows:
`0802`=`#664` (READY), `0747s5`=`#672` (READY), `0392v2`=`#669` (closed superseded), `0810` (`s4-diffgate-reuse`,
active), `0767v2` (`replan-scope-stale-error-v2`, active).

| Step                                                            | Window flows (`9` merged + `5` open/superseded/active logs)                                                                                                | Class                           |
| --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Pre-flight (initial launch)                                     | `11` (`12.8s`–`43.6s`, included in wrapper `preflight` series below; `0392v3` `43.6s` incl. `32.1s` `base-ci`)                                             | working                         |
| Pre-flight (all ok: init + resume)                              | 22 / 15.0s / 93.9s (`min 1.3s`; `93.6s–93.9s` on `#668`/`#671`/`#673` `e5ee26ef` `schedule` recovery; `12.0s–12.2s` on `0810`/`0767v2`)                    | working + churn                 |
| Pre-flight (stopped: `base-ci` / `intent-coverage`)             | 10 / 93.6s / 10.3m (`6` `base-ci` `62.8s–617.6s` on `#668`/`#671`/`#673`/`#664`/`#672`; `4` `0.0s` `intent-cov` stops `#675`/`#677`/`#664`/`#672`)         | churn (`0807`/`0808`/`0775`)    |
| Stage 1 intent (success)                                        | 14 / 18.3s / 20.1s (`min 16.3s`)                                                                                                                           | working                         |
| Stage 2 plan (success)                                          | 15 / 242.8s (4.0m) / 336.6s (5.6m) (`min 166.9s` `#676`; `0` `90s` stall kills)                                                                            | working                         |
| Stage 3 execute (success)                                       | 12 / 1191.3s (19.9m) / 1751.1s (29.2m) (`min 871.8s` `#668`)                                                                                               | working                         |
| Stage 3 execute (failed: `base_ci_gate` / `replan`)             | 3 / 605.3s (10.1m) / 1466.6s (24.4m) (`#669` `605.3s` `base_ci_gate` + `335.2s` `11:59Z` quota; `#678` `1466.6s` Stage 3 -> Stage 2 re-plan)               | churn / replan                  |
| Stage 4 review (approved run)                                   | 11 / 2631.3s (43.9m) / 8442.2s (140.7m) (`min 273.3s` `#672` res; `#674` `28.7m`, `#675` `70.7m`, `#676` `97.9m`, `#678` `126.0m`, `#677` `140.7m`)        | working + CI + churn            |
| Stage 4 review (failed/halted pre-resume)                       | 5 / 2565.9s (42.8m) / 8635.2s (143.9m) (`#671` `42.2m`, `#673` `42.8m`, `#672` `68.0m`, `#664` `143.9m` on `1800s` `PENDING_CI`; `#669` `35.3m` `CF-0152`) | churn (`0810`/`0685`)           |
| Reviewer ensemble turn (Stage 4 inner, excl. CI wait)           | 49 / 597.0s (10.0m) / 911.0s (15.2m) (`min 177.0s` `#674` / `243.0s`; `14` extra full re-reviews across `#670`/`#671`/`#673`/`#675`–`#678`)                | working (+ churn `0810`/`0813`) |
| Resolver turn (Stage 4 inner)                                   | `9`+ turns across `#668`, `#678`, `#664`, `#672`, `#669`, `#675`–`#677` (`11.6m–12.4m` measured on `#664`; `7` triggered by `CI noise` rerun-once cap)     | working + churn (`0813`)        |
| Stage 4 CI reg wait                                             | 13 / 1.0s / 2.0s                                                                                                                                           | waiting on CI                   |
| Stage 4 CI settle wait                                          | 19 / 576.0s (9.6m) / 1207.4s (20.1m) (`min 16.8s` `#674`; `14` settled with `1–2` macOS capacity cancels on `#674`–`#678`, `#664`)                         | waiting on CI + churn           |
| Stage 5 merged-head CI wait (`0384v2/#668` only)                | 1 / 1996.0s (33.3m) (`#668` `de5b26d8` pending fail before `148.4s` resume)                                                                                | waiting on CI                   |
| Stage 5 final-head reg wait (`Calibrated -> Track`)             | 8 / 18.0s / 181.0s (`6` clean `17.0s–18.0s`; `2` `181.0s` registration timeouts on `#677` & `#678` `startup_failure`)                                      | waiting on CI (+ `0814`)        |
| Stage 5 final-head CI settle wait                               | 9 / 98.5s / 131.7s (`min 82.9s` `#668`, gated by `Analyze (python)`)                                                                                       | waiting on CI                   |
| Stage 5 calibrate (total; incl. CI waits)                       | 11 ok / 182.2s (3.0m) / 239.5s (4.0m) (`#677` `233.2s`, `#678` `239.5s` on `startup_failure`); 1 failed (`#668` `1998.5s` `33.3m`)                         | work + CI                       |
| Wrapper `verify`                                                | 11 / 4.0s / 4.4s (`min 3.5s`)                                                                                                                              | working                         |
| Idle gaps (halt/abort-to-resume)                                | 18 / 1337.0s (22.3m) / 4196.0s (69.9m) (`min 15.0s`; `15s–43s` on `intent-cov`, `22m–70m` on `0806` + `schedule` freezes)                                  | idle                            |
| PR open -> maintainer merge (`9` merged PRs)                    | 9 / 244.3m (4.1h) / 445.4m (7.4h) (`min 203.1m` `#678` – `max 445.4m` `#668`)                                                                              | waiting on human + S4 churn     |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn | `NOT_MEASURED` (wrapper logs for `#674`–`#678` still omit per-reviewer turn durations; S1/S3 splits and push timings unlogged -> **0412**)                 | `NOT_MEASURED`                  |

**Churn to reach both gates (`9` merged PRs: `HAC #668`, `#670`, `#671`, `#673`, `#674`, `#675`, `#676`, `#677`,
`#678`):**

- `113` commits total, **`77` (`68.1%`, vs `64.9%`)** bookkeeping/sync commits across **`579`** check runs on the `9`
  merged PRs (`558` passed, **`0`** failed, **`21`** (`3.6%`) `macos-latest` pre-step `cancelled`; `795` total check
  runs incl. `#664` + `#672` with `30` cancelled) plus **`11`** GitHub Actions `startup_failure` runs (`0` check-runs)
  on `#677`/`#678` calibration heads.
- Stage 4 review iterations: **`1/9` (`#674`)** cleared without extra full re-reviews (`#668` had 1 real scoped fix;
  `#678` had 1 real scoped fix + 2 CI-noise full re-reviews), while **`14` extra full 3-reviewer ensemble passes**
  occurred across `#670` (+2), `#671` (+1), `#673` (+1), `#675` (+2), `#676` (+2), `#677` (+3), `#678` (+2) due to
  `0810` (`PENDING_CI` resume without `diff_gate_holds`) and `0813` (`rerun_noise_once` routing repeated macOS cancels
  to the resolver).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0152`, 153 rows; repeat rate 92.8%)

- **New rows (`0`):** `coordinator-failures.jsonl` stayed at `153` rows (`CF-0152` latest).
- **Unrecorded repeat pattern observed in window:**
  - `PR #677` (`1aec9bb35`) and `PR #678` (`38b54c436`) merged at `20:29Z` without pre-merge rows in
    `.agents/ledger/batch-readiness.jsonl` (`0791`).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                                         |
| -------- | -------- | ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **0814** | new      | 7, 8, 12 / CI       | Detect GitHub Actions `startup_failure` (`0` check-runs) in `ci_final_head.py` & `ci_head_checks.py` (`11` runs on `#677`/`#678`)         |
| **0813** | extended | 7, 8, 12 / Stage 4  | `21/579` PR checks `cancelled` (`0` fails); `rerun_noise_once` 1-rerun cap sent `#675–#678` macOS cancels to resolver (`70.7m–140.7m` S4) |
| **0812** | extended | 2 / modularity      | `check_shallow_wrappers.py` `266 -> 247` (`310` ceiling = `63` slack) vs audit `224 -> 215`; `#674` added `2` in `plan_paths.py`          |
| **0791** | extended | 11, 12 / readiness  | `PR #677` and `PR #678` merged at `20:29Z` without `batch-readiness.jsonl` rows; `hac-measure-s2` worktree remains                        |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@d64ba5740` stays saturated at `pass_at_1 = 1.0 (35/35)` (8th audit; recommend `high`)                          |
| **0759** | extended | 7 / verification    | `795` check runs (`30` cancels, `0` fails) + `11` `startup_failure`; `flakiness` & `patch_to_verdict` remain `NOT_MEASURED`               |
| **0383** | extended | 12 / Stage 5        | `11/11` Stage 5 runs `148.4s–239.5s` (`3.0m` med); `9` settled `82.9s–131.7s` (`Analyze (python)`), `#677/#678` `181.0s` reg wait         |
| **0403** | extended | 12 / pipeline       | Bookkeeping/sync `77/113` (`68.1%`) across `579` check runs (`558` pass, `21` cancel, `0` fail) + `11` `startup_failure`                  |
| **0412** | extended | 10, 12 / timing     | `14/14` window logs retained UTC logs; `#674–#678` logs still omit per-reviewer turn wall times and S1/S3 splits                          |

_(Completed in window: `0392` via `#674`, `0739` via `#675`, `0809` via `#676`, `0811` via `#677`, `0420` via `#678`,
`0807`, `0808`; `0384` Slice 1c v2 via `#668` leaving Slice 2 open; `0713` Slices 11–13 via `#670`/`#671`/`#673`. Active
flows observed read-only: `#664` [`0802`], `#672` [`0747`], `0810`, `0767` v2.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@38b54c436` (`7/7` workflows `success`) and
  `holon-coherence@d64ba5740` (`6/6` workflows `success`).
- **`shallow_wrappers`** dropped in both measurements (`224 -> 215`, `4.8%` in `ecosystem_audit.py`; `266 -> 247`,
  `5.45%` in `check_shallow_wrappers.py`).
- **`9/9` merged PRs** recorded `tokens` (`60/590`), cutting HAC `ev_error_median` **`12.37 -> 12.23`**,
  `diff_lines_median` **`488.5 -> 483.0`**, `hot_files` **`2 -> 0`**, `guardrail_touch_count` **`1 -> 0`**, and
  `skip_review_commit_mentions` **`7 -> 0`**.
- **`0` Stage 2 `90s` stall kills**, **`0` reverts** (`0/50`), **`0` failed CI checks** across `795` PR check-runs,
  **`0` bare `except` or silent `pass`**, **`0` unpinned Actions / Docker `FROM`**, **`100.0%` return-typed** in both
  targets, **`0` test files `>900L`** in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T10:54:44Z` | `holon-agentic-coder` | `76dcaa483` | **0.836735** | **41 / 49**    |
| `2026-12-07T10:54:44Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T11:55:38Z` | `holon-agentic-coder` | `9d933e61d` | **0.836735** | **41 / 49**    |
| `2026-12-07T11:55:38Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
| `2026-12-07T15:57:19Z` | `holon-agentic-coder` | `e5ee26ef5` | **0.836735** | **41 / 49**    |
| `2026-12-07T15:57:19Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
| `2026-12-07T20:51:56Z` | `holon-agentic-coder` | `38b54c436` | **0.836735** | **41 / 49**    |
| `2026-12-07T20:51:56Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
