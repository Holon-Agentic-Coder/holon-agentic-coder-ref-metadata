# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T10-54-44Z)

**Trigger:** fifth-merge self-improvement audit (`14` merges since `2026-12-07T07:29:11Z`,
[ecosystem-audit-report-2026-12-07T07-21-49Z.md](ecosystem-audit-report-2026-12-07T07-21-49Z.md)): `HAC #641`
(`85164a08`, bean `0629`), `HAC #642` (`de54ca82`, bean `0531`), `HAC #643` (`92c171aa`, bean `0721`), `HAC #644`
(`f680c46b`, bean `0386`), `HAC #645` (`c0099752`, bean `0703`), `HAC #646` (`d417af94`, bean `0420`), `HAC #647`
(`8d2247de`, bean `0397`), `HAC #648` (`78c513e2`, bean `0625`), `HAC #649` (`188bbebd`, bean `0384` s2), `HAC #650`
(`059a6a8e`, bean `0713` s3), `HAC #651` (`98aa0409`, bean `0412` v2), `HAC #652` (`cac3c059`, bean `0798`), `HAC #653`
(`fa2620e3`, bean `0713` s4), and `HAC #654` (`76dcaa48`, bean `0797`). (`holon-coherence` had `0` new merges, staying
at `#152` `20a311a7`; `COH #153` `0530` is open and calibrated at `47ed5f92`.)\
**Method:** `ecosystem_audit.py --ref origin/main --out-dir todo --json --baseline todo/ecosystem-baseline-hac.json` in
script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T10-54-44Z.json`. Flow timing from `16` completed/halted `todo/flow-*.log` files
(`HAC #641`–`#654`, halted `0412` v1, calibrated `COH #153`, plus active-flow `base-ci` / stale-image launch logs
`#655`–`#659`, `0772`, `0392`); commits, workflow runs, and PR times from GitHub (`400` runs across `#641`–`#654`);
coordinator failure ledger `CF-0001..CF-0150` (`151` rows). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches remain 100% GREEN (`HAC` `7/7`, `COH` `6/6`):** `HAC main` (`76dcaa48`) landed `14` PRs
  (`#641`–`#654`), and `COH main` (`20a311a7`) stayed `6/6` green.
- **Architecture, modularity, observability, resilience, and economics moved forward:**
  - `HAC #642` (`0531`) decomposed `ExecutionRun` from 5 stateful step mixins into explicit collaborator composition.
  - `HAC #650` (`0713` s3) & `HAC #653` (`0713` s4) cut `shallow_wrappers` **`254 -> 242` (`5.7% -> 5.4%`)**.
  - `HAC #641` (`0629`) wired `actual.tokens` & `actual.duration_seconds` into `CalibrationReport`, raising token
    coverage **`27/557 (4.8%) -> 41/571 (7.2%)`** (`14/14` = `100%` of new rows) and pulling `tokens_median`
    **`132,132 -> 121,822`**, `ev_error_median` **`12.825 -> 12.62`**, and `diff_lines_median` **`522.5 -> 498.0`**.
  - `HAC #651` (`0412` v2) shipped per-reviewer timing logs and serialized `ReviewerResult` timing entries.
  - `HAC #649` (`0384` s2) removed `config_env.DEFAULTS` seeding `HOLON_TURN_STALL_SECONDS='90'`, dropping Stage 2 `90s`
    stall kills to **`0`** across all post-`#649` flows (after pre-`#649` `#643`/`#647`/`#648` were hit).
  - `HAC #652` (`0798`) fixed `redaction.py` Docker `-v` mount path masking; `HAC #643` (`0721`), `#644` (`0386`),
    `#645` (`0703`), `#646` (`0420`), `#647` (`0397`), `#648` (`0625`), and `#654` (`0797`) landed clean hardening
    fixes; HAC held-out `pass@1` held at **`0.836735 (41/49)`**.
- **CI cancellation / Stage 5 / `base_ci_gate` churn drove `6/14` Stage 5 budget overruns and 3 new high beans (`0801`,
  `0802`, `0803`):**
  1. **Stage 4 cancelled-CI rerun race & capacity-cancel misrouting (`0801`, new high):** On `PR #652` (`09:43:52Z`),
     Stage 4 triggered `rerun_failed_jobs` on cancelled `run 47789880794` (`unit (macos-latest, shard 2 of 2)`), read
     stale `all_passed=True` `3s` later (`09:43:55Z`), approved Stage 4, and pushed `26219bfe` (`09:44:46Z`), cancelling
     attempt 2 and forcing `ci_bookkeeping_gate.py` to run full `18.5m` `Test - Unit` in Stage 5 (`1192.8s`). On
     `PR #653` (`09:44:00Z`), pre-step hosted runner capacity cancellations (`47790054030`, `47790054084`, `steps=[]`)
     while 1 check was pending bypassed `CI noise` routing, sending `FIND-CI-001` to the resolver (`7.2m`) and a full
     iteration-2 review (`9.2m` + `4.1m` CI wait = `~20.5m` churn on a `3/3 APPROVED` zero-defect PR).
  2. **Stage 5 `Merged-head CI` polls full `1800s` budget before re-triggering cancelled runs (`0802`, new high):** On
     `PR #644` (`dbacb00b`, `1447s` wait) and `PR #647` (`c6ac9974`, `1982s` wait), Stage 5 waited `24–33m` before
     re-triggering cancelled `build (macos-latest)` (`47788481610`, `47784968368`), then aborted `1–27s` later
     (`failed_closed` / `pending`), wasting `24.4m` and `33.3m` plus manual resumes.
  3. **Stage 3 `base_ci_gate` `600s` pending timeout aborts running flows mid-flight during `main` merge waves (`0803`,
     new high):** During the `09:46Z–10:19Z` merge burst (`98aa0409`), `Test - Unit (macos-latest)` queued past `600s`,
     aborting `#655` (`605.9s`), `#656` (`605.5s` + `614.5s` + `215.8s`), and `#659` (`605.4s` + `614.1s` + `399.3s`)
     mid-flight (`~24–25m` lost) and timing out `#657` `preflight:base-ci` (`615.5s`).
  4. **Existing priorities extended (`0685`, `0696`, `0791`, `0383`, `0403`, `0790`, `0775`, `0759`):** `0412` v1 burned
     `73.4m` (`CF-0150`) on `test_review_ensemble.py` (`854/900L` -> extend `0685`); `0772`/`0392` waited `493.8s`/
     `124.6s` in `preflight:base-ci` on `#654` merge before crashing in `2.2s` on stale `holon/agent-antigravity` image
     (-> `0696`, recommend bump to `high`); `batch-readiness.jsonl` row 23 failed `git fetch` on merged `#645` ref and
     `#641`/`#642`/`#645`/`#646`/`#648` merged without pre-merge `READY` rows (-> `0791`); Coherence `pass@1` remains
     saturated at `1.0 (35/35)` (-> `0790`, recommend bump to `high`).

---

## 1. Metrics (current vs `2026-12-07T07-21-49Z`)

| Metric                               | `holon-agentic-coder@76dcaa483`                            | `holon-coherence@20a311a78` (=)                 |
| ------------------------------------ | ---------------------------------------------------------- | ----------------------------------------------- |
| Non-test files / LOC                 | 490 / 71,363 (= / +366)                                    | 115 / 14,200                                    |
| Test files / LOC / tests             | 533 / 142,582 / 6,567 (+4 / +1,538 / +64)                  | 108 / 28,223 / 1,454                            |
| Return-typed / typechecker           | 100.0% / mypy (4,447/4,447, +11)                           | 100.0% / mypy (847/847)                         |
| Files >200 / >350 / >400 / >900      | 113 / 17 / 15 / 0 (+1 / = / = / =)                         | 14 / 3 / 0 / 0                                  |
| Max CC / max nesting / noqa          | 15 / 6 / 22 (=)                                            | 14 / 4 / 5                                      |
| Shallow wrappers                     | **242 (5.4%, -12 / -0.3pp via `#650`, `#653`)**            | 49 (5.8%)                                       |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 10, =)                               | 0 / 0 / 5 (shrinkable 9)                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                            | 0 / 5 / 0                                       |
| Docstrings / `# why:` / other prose  | 9 / **964 (+4)** / 3                                       | 0 / 40 / 0                                      |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                | 11 / 5                                          |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                                  | 0 / 0                                           |
| Import SCCs / top hub / unimported   | 1 / `flow` 160 / 0 (=)                                     | 0 / `settings` 28 / 0                           |
| Unpinned Actions / Docker FROM       | 0 / 0                                                      | 0 / 0                                           |
| Pending fragments files/rows; chrono | 945 / 10,754 (+42f / +318r); 0                             | 261 / 2,510; 16                                 |
| Reverts / guardrail touches (w=50)   | 0 / **1 (`2 -> 1`)**                                       | 0 / 6                                           |
| Touch-set precision / recall         | **0.945** / **0.904** (+0.001 / +0.002)                    | 0.992 / 0.992                                   |
| EV error median / bug drag           | **12.62** / 23 (`12.825 -> 12.62`)                         | 0.555 / 0                                       |
| Held-out pass@1                      | **0.836735 (41/49)** (=)                                   | **1.0 (35/35)** (=; saturated -> **0790**)      |
| Duration median / tokens             | 948.4 s / **121,822.0 (`n=41/571` = `7.2%`, `14/14` new)** | 250.3 s / 88,117.0 (`n=10/110` = `9.1%`)        |
| `main` CI                            | **green** (7/7 workflows on `76dcaa48`; `#654`)            | **green** (6/6 workflows on `20a311a7`; `#152`) |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved (`shallow_wrappers` `266 -> 242`,
`touch_set_precision_mean` `0.935 -> 0.945`), 4 unchanged, 1 regressed (`pending_fragment_files` `423 -> 945`, waiting
on `HOLON_LEDGER_BOT_TOKEN` -> `0636`), 1 `NOT_MEASURED` (`pass_at_1` skipped in latch diff). Explicit `NOT_MEASURED`
gaps across both targets: `tool_call_failure_rate` (`0799` in progress at `PR #655`), `context_compaction_loss`,
`test_flakiness_rate` (`0759`), and `patch_to_verdict_latency_seconds` (`0759`).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`7/7` HAC, `6/6` COH); `14/14` new calibrations recorded `tokens`
  (`41/571`, `tokens_median` `132,132 -> 121,822`) with `ev_error_median` dropping `12.825 -> 12.62`; `#642` decomposed
  `ExecutionRun` mixins; `#650`/`#653` cut `shallow_wrappers` `254 -> 242`; `#649` eliminated `90s` Stage 2 stall kills
  (`0` post-`#649`); `#651` added per-reviewer timing logs; `#652` closed `redaction.py` Docker `-v` flake (`0798`);
  `#648` caught `311 > 310` shallow-wrapper ratchet after Stage 5 `main` sync and resolved cleanly.
- **Could be better:** `6/14` PRs overran Stage 5 `10m` budget (`#642`, `#643`, `#644`, `#647`, `#652`, `#653`); `#652`
  hit a Stage 4 cancel-rerun race forcing `18.5m` Stage 5 `Test - Unit` (**0801**); `#653` wasted `~20.5m` on a hosted
  runner-capacity cancel (**0801**); `#644` & `#647` waited `24–33m` before Stage 5 re-triggered cancelled
  `build (macos-latest)` and immediately aborted (**0802**); `#655`/`#656`/`#659` aborted Stage 3 on `600s`
  `base_ci_gate` pending timeout (**0803**); `0772`/`0392` waited `493.8s`/`124.6s` in `preflight:base-ci` before
  crashing in `2.2s` on stale Docker image (**0696**); `0412` v1 burned `73.4m` (`CF-0150`, **0685**); `5` PRs merged
  outside pre-merge `batch-readiness.jsonl` certification (**0791**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                                                   |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | -------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (+0.1)       | 0.5 | **9.6** (=)  | —   | HAC: `#642` `ExecutionRun` mixin -> collaborator composition; **0531** (last SCC, 15 modules). COH at bar (`0` SCC).       |
| 2   | Modularity & sizing           | 8.5 (+0.1)       | 1.0 | 9.3 (=)      | 0.2 | HAC: `#650`/`#653` wrappers `254 -> 242`; **0746** (17 >350; `turns.py` `891L`), **0713**, **0537**. COH: **0637**.        |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: **0747** (4 scripts `nesting=5..6`, 22 `PLR` `noqa` + gate). COH at bar (`max_cc=14`, `max_nesting=4`).               |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)      | 0.1 | HAC: `100.0%` typed (`4,447`); **0533** remaining, **0223** (`61` `sys.exit`). COH: `11` `sys.exit`.                       |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar (`964` / `40` `# why:` in src).                                                                                |
| 6   | Extensibility & seams         | 9.0 (+0.1)       | 0.5 | 9.4 (=)      | 0.1 | HAC: `#642` composition, `#643` dynamic Prettier, `#648` quota step-down, `#649` config stall, `#654` overlap; **0270**.   |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: `7/7` green, `+64` tests, `#644` timeout/non-TTY, `#652` redaction flake; **0759** (`flakiness`/`latency`).           |
| 8   | Resilience & failure modes    | **9.7** (=)      | —   | **9.5** (=)  | —   | Both at bar (`#646`, `#647`, `#648`, `#649` `0` stalls); Stage 4/5/3 polish in **0801**, **0802**, **0803**, **0696**.     |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (=)  | —   | Both at bar (`#652` redaction, precision `0.945` / `0.992`, guardrail `2 -> 1`); **0800** (`skip_review_mentions` bug).    |
| 10  | Observability & knowledge     | 8.3 (+0.2)       | 1.2 | 7.8 (=)      | 1.7 | HAC: `#641` tokens (`41/571`), `#651` per-reviewer timing, `#647` logs; **0636** (945 pending), **0799**, **0412**.        |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.1 (=)      | 0.4 | HAC: `pass@1` `41/49`, `ev_err` `12.825 -> 12.62`, `CF-0150` **0685**, **0791**. COH: **0790** (`1.0` sat).                |
| 12  | Loop efficiency & economics   | 8.1 (=)          | 1.4 | 8.7 (=)      | 0.8 | HAC: `tokens_med` `132k -> 122k`, `0` stalls post-`#649`, offset by `6/14` S5 overruns; **0801–0803**, **0383**, **0403**. |
|     | **Mean (12 aspects)**         | **9.08** (+0.04) |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.               |

---

## 3. Per-step timing (`todo/flow-*.log`, `16` window logs: `HAC #641`–`#654`, `0412` v1 halt, `COH #153`)

Format: `count / median / longest`. (`0629`=`#641`, `0531`=`#642`, `0721`=`#643`, `0386`=`#644`, `0703`=`#645`,
`0420`=`#646`, `0397`=`#647`, `0625`=`#648`, `0384s2`=`#649`, `0713s3`=`#650`, `0412v1`+`v2`=`#651`, `0798`=`#652`,
`0713s4`=`#653`, `0797`=`#654`, `0530`=`COH #153`. Active logs `#655`–`#659`, `0772`, `0392` observed separately for
`base_ci_gate` and stale-image launch timing.)

| Step                                                            | Window flows (`16` completed/halted flows)                                                                                       | Class              |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| Pre-flight (initial launch)                                     | 18 / 7.1s / 23.1s (`min 3.6s`; active `0772` waited `493.8s` + `0392` `124.6s` on `base-ci` then `2.2s` stale-image abort)       | working + churn    |
| Pre-flight (resume)                                             | 6 / 1.4s / 2.6s (plus `1` `1.1s` stopped on `#644`; active `#656`/`#659` hit `614s`/`399s`/`216s` `base-ci` waits)               | working + churn    |
| Stage 1 intent (success)                                        | 17 / 17.7s / 94.4s (`min 15.8s`; `#654` `94.4s` incl. container removal wait)                                                    | working            |
| Stage 2 plan (success)                                          | 18 / 4.1m / 5.8m (`245.8s` med / `346.6s` max; `1` single `90s` stall-salvage on `#647`)                                         | working            |
| Stage 2 plan (failed)                                           | 3 / 5.3m / 9.4m (`#643` `318.1s` & `#648` `564.5s` on pre-`#649` `90s` stall x2; `COH #153` `142.4s`)                            | churn (`0384` s2)  |
| Stage 3 execute (success)                                       | 15 / 17.2m / 31.2m (`COH #153` `4.4m`; HAC `13.5m–31.2m`; active `#655`/`#656`/`#659` aborted at `605s` on `base_ci_gate`)       | working            |
| Stage 3 execute (failed on `touch_set_violation`)               | 3 / 22.7m / 22.8m (`0412` v1 `CF-0150`: `1366.4s + 1003.2s + 1363.9s` + 3 plans = `4403.9s` / `73.4m` total)                     | churn (`0685`)     |
| Stage 4 review (approved run)                                   | 16 / 15.1m / 50.4m (`#644` `50.4m`, `#648` `40.0m`, `#653` `38.3m`, `#649` `35.4m`, `#654` `35.0m`, `COH #153` `12.0m`)          | working + CI       |
| Stage 4 review (failed run)                                     | 1 / 20.0m / 20.0m (`#650` halted on pre-`#652` `redaction.py` `Workspace survival` flake)                                        | churn (`0798`)     |
| Reviewer ensemble turn (Stage 4 inner)                          | 20 / 10.7m / 14.7m (`min 323.0s` / `5.4m`; `#653` iter 2 `9.2m` triggered by runner cancel)                                      | working (+ churn)  |
| Resolver turn (Stage 4 inner)                                   | 5 / 7.6m / 13.8m (`#644` `13.1m`, `#648` `13.8m`, `#650` `7.6m`, `#653` `7.2m` zero-diff cancel, `#654` `6.5m`)                  | working (+ churn)  |
| Stage 4 CI reg wait                                             | 7 / 1.0s / 2.0s                                                                                                                  | waiting on CI      |
| Stage 4 CI settle wait (incl. `PENDING_CI` / cancel reruns)     | 11 / 6.3m / 12.8m (`#649` `768.1s` + `494.0s` on macOS cancel; `#644` `686.0s`; `#654` `668.6s`; `#652` `246.2s`)                | waiting on CI      |
| Stage 5 merged-head CI wait (`sync` after Stage 4)              | 8 / 8.9m / 33.0m (`#647` `1982s` pend + `118s`; `#644` `1447s` fail + `527s`; `#653` `972s`; `#642` `545s`; `#643` `495s`)       | waiting on CI      |
| Stage 5 final-head CI reg wait                                  | 14 / 18.0s / 18.0s (`min 17.0s`)                                                                                                 | waiting on CI      |
| Stage 5 final-head CI settle wait                               | 15 / 98.3s / 1112.5s (`COH #153` `65.7s`; HAC non-cancel `82.1s–131.9s`; `#652` `1112.5s` / `18.5m` via cancel-rerun race)       | waiting on CI      |
| Stage 5 calibrate (total; incl. CI waits)                       | 15 / 3.4m / 19.9m (`6/14` HAC PRs > `10m`; plus `1` skipped `148.9s` on `#648` and `2` failed `1463.9s` `#644` / `1997s` `#647`) | work + CI          |
| Wrapper `verify`                                                | 15 / 3.9s / 5.3s                                                                                                                 | working            |
| Idle gaps (halt/abort-to-resume)                                | 9 / 1.7m / 37.9m (`#644` `37.9m` + `59s`; `#650` `8.8m`; `#648` `66s` + `151s`; `#643` `100s`; `#647` `34s`; `COH` `54s`+`77s`)  | idle               |
| PR open -> maintainer merge (`14` merged PRs)                   | 14 / 53.4m / 130.8m (`min 14.1m` `#641` – `max 130.8m` `#644`)                                                                   | waiting on a human |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn | `NOT_MEASURED` in `#641`–`#654` logs (`#651` `0412` v2 shipped per-reviewer timing for post-rebuild flows)                       | `NOT_MEASURED`     |

**Churn to reach both gates (`14` merged PRs: `HAC #641`–`#654`):**

- `165` commits total, **`62` (`37.6%`, vs `34.8%`)** bookkeeping/sync commits across **`46`** CI heads and **`400`**
  workflow runs (`390` passed, **`6` failed**, **`4` cancelled**).
- Stage 4 review iterations: **`9/14` (`64.3%`)** approved in 1 pass (`#641`, `#642`, `#643`, `#645`, `#646`, `#647`,
  `#649`, `#651`, `#652`); `#644` and `#654` fixed real reviewer findings in 1 resolver pass; `#648` caught a real
  `311 > 310` shallow-wrapper ratchet failure in Stage 5 `main` sync and fixed it cleanly (`d4e4129a`); `#650` halted
  once on pre-`#652` `redaction.py` `Workspace survival` flake; `#653` was pure churn (`~20.5m` resolver + iter 2 on a
  pre-step macOS runner capacity cancel).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0150`, 151 rows; repeat rate 92.7%)

- **New rows (`1`):** `CF-0150` (`intent-scope`, `2026-12-07T08:39:48Z`, Bean `0412` v1):
  `tests/test_review_ensemble.py` was `854/900L` (`46L` headroom), forcing the executor to split
  `test_review_ensemble_serialization.py` outside intent scope and burning `73.4m` across 3 Stage 2+3 loops before
  halting (`->` extended `0685` with `tests/` `900L` headroom check). `intent-scope` remains the top repeating category
  (`54/151` rows).
- **Unrecorded repeat patterns observed in window:** `0772` & `0392` hit stale `holon/agent-antigravity` image preflight
  aborts right after `#654` merged (repeating `CF-0143` / `CF-0144` after `493.8s` / `124.6s` `preflight:base-ci` waits
  `->` extended `0696`); `5/14` merged PRs (`#641`, `#642`, `#645`, `#646`, `#648`) merged without pre-merge `READY`
  rows in `batch-readiness.jsonl` and row 26 (`10:41:28Z`) landed `2.4m` after `#654` merged (`->` extended `0791`).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area        | Change / Evidence                                                                                                                      |
| -------- | -------- | -------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **0801** | new      | 8, 12 / Stage 4 CI   | Fix Stage 4 cancelled-CI rerun stale-state approval (`#652` `18.5m` S5) and route pre-step runner cancels as CI noise (`#653` `20.5m`) |
| **0802** | new      | 8, 12 / Stage 5 CI   | Re-trigger cancelled runs immediately in Stage 5 `Merged-head CI` instead of waiting `1447–1982s` then aborting (`#644`, `#647`)       |
| **0803** | new      | 8, 12 / base CI gate | Prevent Stage 3 `base_ci_gate` `600s` pending timeout from aborting running flows mid-flight during `main` bursts (`#655/#656/#659`)   |
| **0685** | extended | 11, 12 / pre-flight  | Add `tests/` `900L` headroom (`<120L`) check to pre-flight after `CF-0150` (`0412` v1 burned `73.4m` on `854/900L`)                    |
| **0696** | extended | 8, 12 / pre-flight   | Check `org.holon.source-commit` before `preflight:base-ci` waits (`0772` `493.8s` + `0392` `124.6s` then `2.2s` crash; rec `high`)     |
| **0383** | extended | 12 / Stage 5         | `6/14` PRs overran `10m` Stage 5 (`#642`, `#643`, `#644`, `#647`, `#652`, `#653`); `8` Merged-head CI waits (`495–1982s`)              |
| **0403** | extended | 12 / pipeline        | Bookkeeping/sync `62/165` (`37.6%`) across `46` heads & `400` runs (`6` fail, `4` cancel); `#648` `311>310` ratchet catch & timing     |
| **0790** | extended | 11 / coherence eval  | Confirmed `holon-coherence@20a311a78` still saturated at `pass_at_1 = 1.0 (35/35)` (recommend bump to `high`)                          |
| **0791** | extended | 11, 12 / readiness   | `batch-readiness.jsonl` row 23 failed `git fetch` on merged `#645` ref; `#641/#642/#645/#646/#648` merged outside pre-merge rows       |
| **0775** | extended | 12 / harness         | `15/16` initial launches passed `intent-coverage` (`1` stop on `0392`); `CF-0150` (`0685`) & stale-image `base-ci` waste (`0696`)      |
| **0759** | extended | 7 / verification     | `400` CI runs (`6` fail, `4` cancel) + `#648` timing-gate flake; `flakiness_rate` & `patch_to_verdict` remain `NOT_MEASURED`           |

_(Active/in-flight beans `0799`, `0713`, `0771`, `0772`, `0392`, `0530`, `0531`, `0747`, `0412` observed read-only
without editing `.beans/*.md`. Completed in window: `0721`, `0703`, `0397`, `0625`, `0798`, `0797`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@76dcaa48` (`7/7` workflows via `#654`) and
  `holon-coherence@20a311a7` (`6/6` workflows via `#152`).
- **`14/14` merged PRs** recorded tokens (`41/571`, `100%` recent coverage), lowering `tokens_median`
  `132,132 -> 121,822` and `ev_error_median` `12.825 -> 12.62`.
- **`0` Stage 2 `90s` stall kills** occurred across any flow launched after `#649` (`0384` s2) landed.
- **`0` reverts** (`0/50`), **`0` `--skip-review`** in window, **`0` bare `except` or silent `pass`**, **`0` unpinned
  Actions / Docker `FROM`**, **`100.0%` return-typed** in both targets, **`0` test files `>900L`** in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef28e3400` | 0.816327     | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | 1.0          | 35 / 35        |
| `2026-12-07T01:48:29Z` | `holon-agentic-coder` | `83ccf7d58` | 0.816327     | 40 / 49        |
| `2026-12-07T01:48:29Z` | `holon-coherence`     | `97201a6ed` | 1.0          | 35 / 35        |
| `2026-12-07T02:34:54Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327     | 40 / 49        |
| `2026-12-07T02:34:54Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T03:02:05Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327     | 40 / 49        |
| `2026-12-07T03:02:05Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T07:21:49Z` | `holon-agentic-coder` | `7984828a5` | **0.836735** | **41 / 49**    |
| `2026-12-07T07:21:49Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T10:54:44Z` | `holon-agentic-coder` | `76dcaa483` | **0.836735** | **41 / 49**    |
| `2026-12-07T10:54:44Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
