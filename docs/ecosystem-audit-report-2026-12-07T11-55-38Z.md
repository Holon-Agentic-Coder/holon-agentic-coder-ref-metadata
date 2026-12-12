# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T11-55-38Z)

**Trigger:** fifth-merge self-improvement audit (`8` merges since `2026-12-07T11:03:12Z`,
[ecosystem-audit-report-2026-12-07T10-54-44Z.md](ecosystem-audit-report-2026-12-07T10-54-44Z.md)): `HAC #655`
(`1e6aa04ba`, bean `0799`), `HAC #656` (`a38c8fa3f`, bean `0713` s5), `HAC #657` (`50b55496c`, bean `0713` s6),
`HAC #658` (`9d933e61d`, bean `0713` s7), `HAC #659` (`f830ab125`, bean `0771`), `HAC #660` (`e7fbb107d`, bean `0713`
s8), `HAC #661` (`791ef0185`, bean `0772`), and `COH #153` (`d64ba5740`, bean `0530`).\
**Method:** `ecosystem_audit.py --ref origin/main --out-dir todo --json --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T11-55-38Z.json`. Flow timing from the `8` merged PRs' `todo/flow-*.log` files
(`HAC #655`–`#661`, `COH #153`) plus `4` halted/re-cut/active flow logs in the window (`resolver-historical-plans`,
`resolver-hist-plans-v2`, `halted-pr-draft-on-hold`, `container-agent-stall-env`) and launch-stop logs (`s9`, `s10`,
`0801`–`0803`); commits, check-runs, and PR times from GitHub (`336` check runs across `21` CI heads); coordinator
failure ledger `CF-0001..CF-0150` (`151` rows). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches remain 100% GREEN (`HAC` `9d933e61d`, `COH` `d64ba5740`):** `HAC main` landed `7` PRs
  (`#655`–`#661`; `13/13` checks `success` on `9d933e61d`), and `COH main` landed `#153` (`6/6` workflows green).
- **Modularity, observability, and Stage 5 calibration speed moved forward:**
  - `HAC #656`, `#657`, `#658`, and `#660` (`0713` Slices 5–8) cut `shallow_wrappers` by **`20` (`242 -> 222`,
    `5.4% -> 5.0%`)**, raising HAC Modularity **`8.5 -> 8.6`** (now `-44` wrappers vs `266` baseline).
  - `HAC #655` (`0799`) wired per-turn stream-JSON tool-call and tool-failure tallying into `turn_telemetry.py` and
    `turns.py` (awaiting image rebuild + live flow calibrations to turn `tool_call_failure_rate` from `NOT_MEASURED` to
    live).
  - `HAC #659` (`0771`) fixed terminal Stage 4 consensus posting (`APPROVED`) to surface earlier-iteration finding
    history consistently; `HAC #661` (`0772`) deduplicated Stage 4 double-written reviewer/finding ledger rows;
    `COH #153` (`0530`) moved unused experimental modules cleanly into `holon_coherence/experimental/` (`84,217` tokens,
    `122s` Stage 5).
  - `5` new HAC calibration rows (`#656`, `#657`, `#659`, `#660`, `#661`) + `1` COH row (`#153`) all recorded `tokens`
    (`46/576` = `8.0%` HAC; `11/111` = `9.9%` COH), pulling HAC `ev_error_median` **`12.62 -> 12.43`**,
    `diff_lines_median` **`498.0 -> 492.0`**, `touch_set_recall` **`0.904 -> 0.905`**, and COH `tokens_median`
    **`88,117 -> 84,217`**.
  - Stage 5 `stage:calibrate` completed under `10m` (`122s–216s`, `3.3m` median) on `6/8` merged PRs via Stage 4 CI
    reuse, lifting HAC Loop Efficiency **`8.1 -> 8.2`** (HAC mean **`9.08 -> 9.10`**; COH mean **`9.25`**).
  - HAC held-out `pass@1` held at **`0.836735 (41/49)`**; COH held-out `pass@1` stays saturated at **`1.0 (35/35)`**
    (`0790`).
- **Four harness/Stage 5 gaps surfaced in this window (`2` new high beans `0804`–`0805` + `0739` / `0696` / `0791`):**
  1. **`main_ci_check.py` shared-`merged_at` tie-break hang (`0804`, new high):** `HAC #658` (`9d933e61d`, parent
     `791ef0185`, `committer.date=11:31:58Z`, `13/13` green) and `HAC #661` (`791ef0185`, parent `1e6aa04ba`,
     `committer.date=11:31:45Z`, **`0` check runs**) shared `merged_at: 2026-12-07T11:32:04Z` (`#656`/`#657` also shared
     `11:16:51Z`). Because `main_ci_check.py:merged_prs` sorts solely by `merged_at` (stable sort preserving CLI order),
     `--pr 658 --pr 661` put `#661` (`791ef0185`) last as `sweep[-1]` and hung polling `0` check runs instead of
     checking `main` HEAD `9d933e61d`.
  2. **`post_merge_prune.py` deletes unmerged `/calibrated` branches (`0805`, new high) + `#655`/`#658` `calib: []`
     mid-Stage 5 merges (`0739` extended):** `HAC #655` (`11:18:11Z`) and `HAC #658` (`11:32:04Z`) were both merged
     while Stage 5 was still polling `Merged-head CI` (`calib: []`, no `BATCH READY` row). `#655` failed Stage 5 at
     `11:26:03Z` (`563.0s`) in `calibrate_sync.py:62`
     (`CalibrationSyncError: could not fetch origin/.../_; its ref may be stale`) because GitHub deleted `origin/.../_`
     on merge while stale local `refs/remotes/origin/.../_` remained (`->` extend `0739`, recommend `high`). `#658`
     finished Stage 5 at `11:43:45Z` (`1314.3s`) onto `.../calibrated` and logged that a follow-up PR was needed, but
     `post_merge_prune.py` swept all `intent.prefix` branches and deleted `.../calibrated` (`cal_branch=NONE` on
     GitHub), destroying the stranded report (`->` **0805**, new high).
  3. **Recurring `base_ci_gate` `600s` pending aborts & stale-image crashes (`0803`, `0696`):** Active launches during
     the `11:16Z–11:18Z` merge wave repeated both pre-fix failures: `halted-pr-draft-on-hold` (`605.1s` Stage 3 abort +
     `31.6s -> 2.1s` stale-image crash + `491.2s` `preflight:base-ci`), `container-agent-stall-env` (`605.1s` + `2.6s`
     stale-image + `461.2s` `preflight:base-ci`), `resolver-hist-plans-v2` (`605.3s` + `62.5s -> 2.3s` stale-image), and
     `resolver-historical-plans` (`124.6s` `preflight:base-ci` + `2.2s` stale-image).
  4. **Uncertified merges & CI noise (`0791`, `0759`, `0801`):** `5/8` merged PRs (`#655`, `#658`, `#660`, `#661`,
     `COH #153`) merged without pre-merge `BATCH READY` rows (`#656/#657/#659` row at `11:19:30Z` landed `2.5m` after
     all three merged at `11:16:51Z–11:17:09Z`); `#656` (`Workspace survival Timing gate`) and `#658`
     (`unit macos-latest shard 2` cancel) each triggered `~20m` resolver + iteration-2 churn.

---

## 1. Metrics (current vs `2026-12-07T10-54-44Z`)

| Metric                               | `holon-agentic-coder@9d933e61d`                          | `holon-coherence@d64ba5740`                      |
| ------------------------------------ | -------------------------------------------------------- | ------------------------------------------------ |
| Non-test files / LOC                 | 491 / 71,880 (+1 / +517)                                 | 116 / 14,209 (+1 / +9)                           |
| Test files / LOC / tests             | 535 / 143,429 / 6,594 (+2 / +847 / +27)                  | 108 / 28,224 / 1,454 (= / +1 / =)                |
| Return-typed / typechecker           | 100.0% / mypy (4,460/4,460, +13)                         | 100.0% / mypy (847/847, =)                       |
| Files >200 / >350 / >400 / >900      | 115 / 17 / 15 / 0 (+2 / = / = / =)                       | 14 / 3 / 0 / 0 (=)                               |
| Max CC / max nesting / noqa          | 15 / 6 / 22 (=)                                          | 14 / 4 / 5 (=)                                   |
| Shallow wrappers                     | **222 (5.0%, -20 / -0.4pp via `#656`–`#658`, `#660`)**   | 49 (5.8%, =)                                     |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 10, =)                             | 0 / 0 / 5 (shrinkable 9, =)                      |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                          | 0 / 5 / 0 (=)                                    |
| Docstrings / `# why:` / other prose  | 9 / 964 / 3 (=)                                          | 0 / 40 / 0 (=)                                   |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                              | 11 / 5 (=)                                       |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                                | 0 / 0 (=)                                        |
| Import SCCs / top hub / unimported   | 1 / `flow` 162 / 0 (= / +2 / =)                          | 0 / `settings` 28 / 0 (=)                        |
| Unpinned Actions / Docker FROM       | 0 / 0                                                    | 0 / 0                                            |
| Pending fragments files/rows; chrono | 966 / 10,923 (+21f / +169r); 0                           | 264 / 2,527 (+3f / +17r); 16                     |
| Reverts / guardrail touches (w=50)   | 0 / 1 (=)                                                | 0 / 5 (6 -> 5)                                   |
| Touch-set precision / recall         | 0.945 / **0.905** (= / +0.001)                           | 0.990 / 0.992 (-0.002 / =)                       |
| EV error median / bug drag           | **12.43** / 23 (`12.62 -> 12.43`)                        | 0.56 / 0 (`0.555 -> 0.56`)                       |
| Held-out pass@1                      | **0.836735 (41/49)** (=)                                 | **1.0 (35/35)** (=; saturated -> **0790**)       |
| Duration median / tokens             | 957.5 s / **130,310.0 (`n=46/576` = `8.0%`, `5/5` new)** | **246.1 s / 84,217.0 (`n=11/111` = `9.9%`)**     |
| `main` CI                            | **green** (`13/13` checks on `9d933e61d`; `#658`)        | **green** (6/6 workflows on `d64ba5740`; `#153`) |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved (`shallow_wrappers` `266 -> 222`,
`touch_set_precision_mean` `0.935 -> 0.945`, `max_cc` `222 -> 15`, `return_typed_pct` `99.6% -> 100.0%`), 4 unchanged, 1
regressed (`pending_fragment_files` `423 -> 966`, waiting on `HOLON_LEDGER_BOT_TOKEN` -> `0636`), 1 `NOT_MEASURED`
(`pass_at_1` skipped in latch diff). Explicit `NOT_MEASURED` gaps across both targets: `tool_call_failure_rate` (`0799`
just merged in `#655`; awaiting image rebuild and live flow calibrations), `context_compaction_loss`,
`test_flakiness_rate` (`0759`), and `patch_to_verdict_latency_seconds` (`0759`).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`HAC` `9d933e61d`, `COH` `d64ba5740`); `shallow_wrappers` dropped
  `242 -> 222` across 4 slices (`#656`–`#658`, `#660`); `0799` (`#655`), `0771` (`#659`), `0772` (`#661`), and `0530`
  (`COH #153`) all shipped cleanly; `6/8` PRs completed Stage 5 in `122s–216s` (`0` Stage 5 overruns on `#656`, `#657`,
  `#659`, `#660`, `#661`, `COH #153`); `ev_error_median` dropped `12.62 -> 12.43`; `0` Stage 2 `90s` stall kills; `0`
  reverts.
- **Could be better:** `main_ci_check.py --pr 658 --pr 661` hung polling superseded `791ef0185` (`0` check runs) on a 1s
  `merged_at` tie (**0804**); `HAC #655` and `#658` merged mid-Stage 5 (`calib: []`), `#655` crashed in
  `calibrate_sync.py:62` (**0739**), and `post_merge_prune.py` deleted `#658`'s stranded `/calibrated` branch
  (**0805**); `5/8` PRs merged without pre-merge `BATCH READY` rows (**0791**); `#656` (`Timing gate`) and `#658`
  (`unit macos-latest shard 2` cancel) forced `~20m` churn each; pre-fix `600s` `base_ci_gate` aborts and stale-image
  crashes repeated on `halted-pr-draft-on-hold`, `container-agent-stall-env`, and `resolver-hist-plans-v2` (**0803**,
  **0696**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                                                    |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | --------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)  | —   | HAC: **0531** (last SCC, 15 modules). COH at bar (`COH #153` moved unused experimental modules into `experimental/`).       |
| 2   | Modularity & sizing           | **8.6** (+0.1)   | 0.9 | 9.3 (=)      | 0.2 | HAC: `#656`–`#658`/`#660` wrappers `242 -> 222` (`5.0%`); **0713** (`<3%`), **0746** (`17 >350L`), **0537**. COH: **0637**. |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: **0747** (4 scripts `nesting=5..6`, 22 `PLR` `noqa`). COH at bar (`max_cc=14`, `max_nesting=4`).                       |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)      | 0.1 | HAC: `100.0%` typed (`4,460`); **0533** remaining, **0223** (`61` `sys.exit`). COH: `11` `sys.exit`.                        |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar (`964` / `40` `# why:` in src).                                                                                 |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270**; COH: `COH #153` clean `experimental/` boundary.                                                              |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: `9d933e61d` `13/13` green, `+27` tests, **0759** (`flakiness`/`latency`; `#656` Timing gate flake). COH at bar.        |
| 8   | Resilience & failure modes    | **9.7** (=)      | —   | **9.5** (=)  | —   | Both at bar; polish in **0801**–**0803**, **0696**, **0739**, **0804**, **0805**.                                           |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (=)  | —   | Both at bar (`0` reverts, `0` unpinned Actions/Docker, `0.945`/`0.990` precision); **0800** (`skip_review_mentions`).       |
| 10  | Observability & knowledge     | 8.3 (=)          | 1.2 | 7.8 (=)      | 1.7 | HAC: `#655` (`0799`), `#661` (`0772` dedup), `tokens` `46/576`; **0636** (`966` pending), **0412**. COH: `264` pending.     |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.1 (=)      | 0.4 | HAC: `ev_err` `12.62 -> 12.43`, **0739**, **0804**, **0805**, **0791**, **0685**. COH: **0790** (`1.0` sat).                |
| 12  | Loop efficiency & economics   | **8.2** (+0.1)   | 1.3 | 8.7 (=)      | 0.8 | HAC: `6/8` S5 `122s–216s`, `diff_med` `498 -> 492`; **0801**–**0805**, **0383**, **0403**. COH: `tokens` `88.1k -> 84.2k`.  |
|     | **Mean (12 aspects)**         | **9.10** (+0.02) |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.                |

---

## 3. Per-step timing (`todo/flow-*.log`, `8` merged flows + `4` halted/re-cut window flows)

Format: `count / median / longest`. Merged flows: `0799`=`#655`, `0713s5`=`#656`, `0713s6`=`#657`, `0713s7`=`#658`,
`0771`=`#659`, `0713s8`=`#660`, `0772`=`#661`, `0530`=`COH #153`. Halted/re-cut/active logs in window:
`resolver-historical-plans`, `resolver-hist-plans-v2`, `halted-pr-draft-on-hold`, `container-agent-stall-env` (plus
`11:53Z` initial `intent-coverage` stops on `s9`, `s10`, `0801`–`0803`).

| Step                                                              | Window flows (`8` merged + `4` halted/re-cut logs)                                                                                 | Class                 |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | --------------------- |
| Pre-flight (initial launch)                                       | 16 / 13.2s / 8.3m (`min 3.6s`; `#661` `500.5s`, `resolver-historical-plans` `132.2s` before `2.2s` stale-image abort)              | working + churn       |
| Pre-flight (resume)                                               | 11 / 1.3s / 8.2m (`min 1.2s`; `halted-pr-draft-on-hold` `491.3s`, `container-agent-stall-env` `461.3s`, `hist-plans-v2` `62.5s`)   | working + churn       |
| Pre-flight (stopped: `base-ci` / `intent-coverage`)               | 6 / 8.4m / 10.4m (`#657` `621.8s`, `#656` `614.5s`+`215.8s`, `#659` `614.1s`+`399.3s`; plus `5` `0.0s–0.5s` `11:53Z` `intent-cov`) | churn (`0803`/`0775`) |
| Stage 1 intent (success)                                          | 13 / 19.5s / 43.9s (`min 15.6s`)                                                                                                   | working               |
| Stage 2 plan (success)                                            | 13 / 3.9m / 6.3m (`min 2.4m`; `0` `90s` stall kills)                                                                               | working               |
| Stage 2 plan (failed)                                             | 3 / 2.4m / 8.5m (`COH #153` `142.4s`; `resolver-historical-plans` `510.4s` + `14.7s` missing `## Touch Set`)                       | churn                 |
| Stage 3 execute (success)                                         | 9 / 20.4m / 26.0m (`COH #153` `4.4m`; HAC `15.6m–26.0m`)                                                                           | working               |
| Stage 3 execute (failed: `base_ci_gate` / `touch_set`)            | 9 / 10.1m / 14.8m (`#655`/`#656`/`#659`/`halted-pr-draft`/`stall-env`/`hist-plans-v2` `605s` `base_ci_gate`; `stall-env` `885s`)   | churn (`0803`)        |
| Stage 4 review (approved run)                                     | 8 / 13.5m / 38.6m (`min 9.5m`; `#655` `38.6m`, `#658` `33.9m`, `#656` `30.3m`)                                                     | working + CI          |
| Reviewer ensemble turn (Stage 4 inner)                            | 10 / 10.8m / 13.7m (`min 7.0m`; `#656`/`#658` iter 2 caused by CI flake/cancel)                                                    | working (+ churn)     |
| Resolver turn (Stage 4 inner)                                     | 1 / 15.8m / 15.8m (`#655` `949s` real findings; `#656` & `#658` CI-only resolver runs were `~6.4m` / `~8.0m` ledger-commit cycles) | working (+ churn)     |
| Stage 4 CI reg wait                                               | 2 / 1.0s / 1.0s (`#655` iter 2, `COH #153`)                                                                                        | waiting on CI         |
| Stage 4 CI settle wait                                            | 2 / 2.5m / 4.9m (`#655` `2.0s`, `COH #153` `294.0s`)                                                                               | waiting on CI         |
| Stage 5 merged-head CI wait (`#655`, `#658` only)                 | 2 / 15.1m / 21.1m (`#655` `544s` before merge-fetch fail; `#658` `1268s` after `1c2ad02c` sync merge)                              | waiting on CI         |
| Stage 5 final-head CI reg wait (`#656/#657/#659/#660/#661`/`COH`) | 5 / 18.0s / 18.0s (`min 17.0s`; `#657` skipped/fast)                                                                               | waiting on CI         |
| Stage 5 final-head CI settle wait                                 | 5 / 83.0s / 2.2m (`min 67.0s`; `#656` `83s`, `#659` `131s`, `#660` `131s`, `#661` `82s`, `COH #153` `67s`)                         | waiting on CI         |
| Stage 5 calibrate (total; incl. CI waits)                         | 7 ok / 3.3m / 21.9m (`6/8` `122s–216s`; `#658` `1314.3s`); 1 failed (`#655` `563.0s` `0739`)                                       | work + CI             |
| Wrapper `verify`                                                  | 7 / 3.8s / 4.9s (`min 0.7s`)                                                                                                       | working               |
| Idle gaps (halt/abort-to-resume)                                  | 15 / 83.0s / 33.5m (`min 15.0s`)                                                                                                   | idle                  |
| PR open -> maintainer merge (`8` merged PRs)                      | 8 / 31.5m / 55.4m (`min 12.7m` `#660` – `max 55.4m` `COH #153`)                                                                    | waiting on a human    |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn   | `NOT_MEASURED` (`#651` shipped per-reviewer timing on `98aa0409`, after `#656`–`#661` container images were built)                 | `NOT_MEASURED`        |

**Churn to reach both gates (`8` merged PRs: `HAC #655`–`#661`, `COH #153`):**

- `88` commits total, **`33` (`37.5%`, vs `37.6%`)** bookkeeping/sync commits across **`21`** CI heads and **`336`**
  check runs (`334` passed, **`1` failed**, **`1` cancelled**).
- Stage 4 review iterations: **`5/8` (`62.5%`)** approved in 1 pass (`#657`, `#659`, `#660`, `#661`, `COH #153`); `#655`
  fixed real reviewer findings in 1 resolver pass (`15.8m`); `#656` (`Workspace survival Timing gate` flake) and `#658`
  (`unit macos-latest shard 2` cancel) were both `3/3 APPROVED` in iter 1 and spent `~20m` each on CI-noise iter 2.

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0150`, 151 rows; repeat rate 92.7%)

- **New rows (`0`):** `CF-0001..CF-0150` unchanged since `10:54:44Z`.
- **Unrecorded repeat patterns observed in window:**
  - `stale-image` preflight aborts (`CF-0143` / `CF-0144` pattern) recurred on `resolver-historical-plans` (`124.6s`
    `base-ci` wait -> `2.2s` abort), `halted-pr-draft-on-hold` (`31.6s` -> `2.1s`), `container-agent-stall-env` (`1.3s`
    -> `2.6s`), `resolver-hist-plans-v2` (`62.5s` -> `2.3s`), and `COH #153` (`2.2s`) (`->` extended `0696`).
  - `5/8` PRs (`#655`, `#658`, `#660`, `#661`, `COH #153`) merged without pre-merge `READY` rows in
    `batch-readiness.jsonl`, and `#656/#657/#659` (`11:19:30Z`) was recorded `2.5m` post-merge (`->` extended `0791`);
    `#655` and `#658` merged with `calib: []` mid-Stage 5 (`->` extended `0739`, new `0805`).
  - `5` concurrent `11:53Z` launches (`s9`, `s10`, `0801`, `0802`, `0803`) hit `0.0s–0.5s` `intent-coverage` stops
    before retry (`->` extended `0775`).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                               |
| -------- | -------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **0804** | new      | 11, 12 / post-merge | Break shared `merged_at` ties in `main_ci_check.py` by commit topology (`#658`/`#661` both `11:32:04Z`; `791ef0185` 0 checks)   |
| **0805** | new      | 11, 12 / post-merge | Preserve unmerged `.../calibrated` branches in `post_merge_prune.py` when PR merges mid-Stage 5 (`#658` deleted `/calibrated`)  |
| **0739** | extended | 8, 11 / Stage 5     | Check PR `MERGED` state on `calibrate_sync.py:62` `HostRemoteError` before raising (`#655` failed `563s`, `calib: []`)          |
| **0696** | extended | 8, 12 / pre-flight  | Check `org.holon.source-commit` before `base-ci` wait & rebuild once (`5` stale-image aborts in window; rec `high`)             |
| **0791** | extended | 11, 12 / readiness  | `5/8` PRs merged without pre-merge `BATCH READY` rows; `#656/#657/#659` row landed `2.5m` post-merge                            |
| **0775** | extended | 12 / harness        | `5` `11:53Z` `intent-coverage` stops, `stall-env` Stage 3 `touch_set_violation`, `historical-plans` Stage 2 missing Touch Set   |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@d64ba5740` remains saturated at `pass_at_1 = 1.0 (35/35)` (recommend bump to `high`)                 |
| **0759** | extended | 7 / verification    | `336` check runs (`1` `#656` Timing gate flake, `1` `#658` cancel); `flakiness_rate` & `patch_to_verdict` remain `NOT_MEASURED` |
| **0383** | extended | 12 / Stage 5        | `6/8` Stage 5 `<= 3.6m` via Stage 4 CI reuse; `#658` `21.8m` (`21.1m` Merged-head CI wait); `#655` failed `9.4m` post-merge     |
| **0403** | extended | 12 / pipeline       | Bookkeeping/sync `33/88` (`37.5%`) across `21` CI heads & `336` check runs (`334` passed, `1` fail, `1` cancel)                 |

_(Active/in-flight beans `0713`, `0801`, `0802`, `0803`, `0392`, `0685`, `0747`, `0531`, `0412` observed read-only
without editing `.beans/*.md`. Completed in window: `0799`, `0771`, `0772`, `0530`, plus `0713` Slices 5–8.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@9d933e61d` (`13/13` checks on `9d933e61d`) and
  `holon-coherence@d64ba5740` (`6/6` workflows via `#153`).
- **`shallow_wrappers` dropped `242 -> 222` (`5.4% -> 5.0%`)** across 4 clean slices (`#656`, `#657`, `#658`, `#660`),
  bringing cumulative reduction since baseline (`266`) to **`-44` wrappers**.
- **`6/8` merged PRs** completed Stage 5 in **`122s–216s`** (`0` Stage 5 budget overruns on `#656`, `#657`, `#659`,
  `#660`, `#661`, `COH #153`), and all `6` calibrated PRs recorded `tokens` (`46/576` HAC, `11/111` COH), lowering HAC
  `ev_error_median` **`12.62 -> 12.43`**, `diff_lines_median` **`498.0 -> 492.0`**, and COH `tokens_median`
  **`88,117 -> 84,217`**.
- **`0` Stage 2 `90s` stall kills**, **`0` reverts** (`0/50`), **`0` `--skip-review`** in window, **`0` bare `except` or
  silent `pass`**, **`0` unpinned Actions / Docker `FROM`**, **`100.0%` return-typed** in both targets, **`0` test files
  `>900L`** in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T02:34:54Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327     | 40 / 49        |
| `2026-12-07T02:34:54Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T07:21:49Z` | `holon-agentic-coder` | `7984828a5` | **0.836735** | **41 / 49**    |
| `2026-12-07T07:21:49Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T10:54:44Z` | `holon-agentic-coder` | `76dcaa483` | **0.836735** | **41 / 49**    |
| `2026-12-07T10:54:44Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T11:55:38Z` | `holon-agentic-coder` | `9d933e61d` | **0.836735** | **41 / 49**    |
| `2026-12-07T11:55:38Z` | `holon-coherence`     | `d64ba5740` | 1.0          | 35 / 35        |
