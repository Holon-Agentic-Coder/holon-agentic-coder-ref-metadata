# Holon Ecosystem Architecture & Source-Code Audit (2026-12-06T21-38-10Z)

**Trigger:** fifth-merge self-improvement audit; 5 PRs merged since
[ecosystem-audit-report-2026-12-06T21-09-56Z.md](ecosystem-audit-report-2026-12-06T21-09-56Z.md): COH `#140`
(`630ab413`, bean `0608`), COH `#141` (`4ebb4eff`, bean `0776` v2), COH `#142` (`12617509`, bean `0719`), HAC `#615`
(`3ce07ecf`, bean `0747` s2), and HAC `#609` (`82456afc`, bean `0739`).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-06T21-38-10Z.json`. Flow timing from all `11` `todo/flow-<slug>.log` files active
or completed since `2026-12-06T21:19:52Z`; commits, workflow runs, and PR times from GitHub; coordinator failure ledger
rows `CF-0001..CF-0145` (`146` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`holon-coherence` `main` went RED at `12617509` (`#141` + `#142` batch collision):** `COH #141` (`4ebb4eff`, `0776`
  v2) added `tests/test_shallow_wrapper_ratchet.py` with path-keyed `SHALLOW_WRAPPER_ALLOWANCE` naming
  `scripts.ci_timing_gate:{TimingRecord.to_json,count_new_tests,notice,rolling_median}`, while `COH #142` (`12617509`,
  `0719`) split `scripts/ci_timing_gate.py` into `scripts/ci_timing_record.py` and `scripts/ci_timing_verdict.py`. Both
  passed PR CI independently and merged at `2026-12-06T21:22:40Z` **without** a recorded `pr_readiness.py` batch check
  (`.agents/ledger/batch-readiness.jsonl` has no rows since `2026-12-05T14:16:34Z`), breaking `Test - Unit` (`2 failed`
  on `test_shallow_wrapper_ratchet.py`), halting Bean `0762` in Stage 2 re-plan (`21:24:41Z`), halting `COH #143`
  (`0743` s2) in Stage 4 iter 1 after 3/3 `APPROVED` (`21:31:07Z`), and requiring emergency repair `COH #144` (`0783`,
  completed in `11.3m`, now awaiting merge). Logged **0786** (high) for `0725` Options 1/3 and extended **0775**.
- **HAC `main` is GREEN (`82456afc`, 7/7 workflows green) & Complexity improves `9.3 -> 9.4`:** `HAC #615` (`0747` s2)
  lowered `max_cc` from `19` to **`18`** by decomposing all 19 CC `16–18` / nesting `5–6` functions in
  `sandbox_executor`, while `HAC #609` (`0739`) landed `holon calibrate-follow-up` inside the 350L budget.
- **Coherence Modularity jumps `9.0 -> 9.3` (+0.3) and Self-doc `9.5 -> 9.6` (+0.1):** `COH #142` (`0719`) split
  `scripts/ci_timing_gate.py` (`486L -> 343L`, `files_over_400` `1 -> 0`, `files_over_350` `4 -> 3`); `COH #141` (`0776`
  v2) cut `shallow_wrappers` `60 -> 49` (`6.9% -> 5.8%`); `COH #140` (`0608` b1) restored `# why:` comments across 8
  test modules; and `COH` populated `tokens_median` (`107,878.0`) for the first time (`n=3/102`, reinforcing **0782**).
- **Two new HAC engine defects exposed in live logs:**
  1. **0784 (high):** `review_report_dispositions.py:164` clips `evidence` to `_MAX_REASON_CHARS = 500` before
     `out_of_touch_set_evidence.named_paths()` runs, truncating `tests/test_shallow_wrapper_ratchet.py` into
     `tests/test_shallo` on `COH #143` (`todo/flow-coh-start-exit-boundary.log:209,223`).
  2. **0785 (high):** Stage 2 (`flow/stages/plan.py` `check_touch_set()` + `planner_helpers.py:191`) accepted a
     stall-salvaged plan missing `## Touch Set` (`touch_set: null`) on `0779`, declared Stage 2 `success`, and waited
     for Stage 3 admission to refuse `27.3s` later (~`13m` lost across resume `base-ci` wait + re-plan).
- **Recurring pre-flight & Stage 5 churn:** `5/5` launches at `21:14:47Z–21:14:53Z` failed `0.0s` `intent-coverage`
  preflight (`0775`), while `HAC #615` (`10.88m`) and `HAC #609` (`11.05m`, `88.8m` Stage 4 + `17` cancelled CI runs)
  both overran the `10m` Stage 5 budget on `7.43m`/`8.52m` merged-head CI waits (`0383`).

---

## 1. Metrics (current vs `2026-12-06T21-09-56Z`)

| Metric                               | `holon-agentic-coder@82456afc6`                    | `holon-coherence@12617509b`                            |
| ------------------------------------ | -------------------------------------------------- | ------------------------------------------------------ |
| Non-test files / LOC                 | 488 / 69,545 (+3 / +760)                           | 116 / 14,255 (+2 / +11)                                |
| Test files / LOC / tests             | 525 / 137,438 / 6,354 (+3 / +1,090 / +42)          | 106 / 27,813 / 1,436 (+1 / +419 / +12)                 |
| Return-typed / typechecker           | 100.0% / mypy (4,323/4,323)                        | 100.0% / mypy (850/850)                                |
| Files >200 / >350 / >400 / >900      | 107 / 17 / 15 / 0 (>200 +2)                        | 14 / **3** / **0** / 0 (>350 4->3, >400 1->0; #142)    |
| Max CC / max nesting / noqa          | **18** / 6 / 24 (`max_cc` 19->18; #615)            | 14 / 4 / 5 (=)                                         |
| Shallow wrappers                     | 254 (5.9%, was 6.0%)                               | **49** (5.8%, was 60 / 6.9%; #141)                     |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 11)                          | 0 / 0 / 5 (shrinkable 8 -> 9)                          |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                                    | 0 / 5 / 0 (=)                                          |
| Docstrings / `# why:` / other prose  | 9 / 957 / 3 (why +4)                               | 0 / 39 / 0 (why +1 in src; #140 restored 8 test files) |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                        | 13 / 5 (=)                                             |
| `unittest` imports / tests >900L     | 0 / 2 (`test_agent_runner` 926L, `redaction` 911L) | 0 / 0 (=)                                              |
| Import SCCs / top hub / unimported   | 1 / `flow` 158 / 0                                 | 0 / `settings` 28 / 0                                  |
| Unpinned Actions / Docker FROM       | 0 / 0                                              | 0 / 0                                                  |
| Pending fragments files/rows; chrono | 831 / 9,892 (+6f / +89r); 0                        | 240 / 2,346 (+9f / +83r); 16                           |
| Reverts / guardrail touches (w=50)   | 0 / 5                                              | 0 / 7                                                  |
| Touch-set precision / recall         | 0.941 / 0.896 (=)                                  | 0.991 / 0.991 (recall 0.990 -> 0.991)                  |
| EV error median / bug drag           | 13.415 / 23 (was 13.325)                           | 0.59 / 0 (=)                                           |
| Held-out pass@1                      | 0.816327 (40/49) (=)                               | 0.857143 (30/35) (=)                                   |
| Duration median / tokens             | 917.2 s / 84,755.0 (`n=3/533` = `0.56%`; 0782)     | 260.5 s / 107,878.0 (`n=3/102` = `2.94%`; 0782)        |
| `main` CI                            | **green** (7/7 workflows on `82456afc`)            | **RED** (`Test - Unit` 2 failed on `12617509`; `0783`) |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
423 -> 831, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and `tokens_per_verified_merge` (still sparse `< 5` rows: `n=3/533` HAC and
`n=3/102` COH; **0782**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                                |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ----------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar.                                                                       |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (+0.3)       | 0.2 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537**. COH: `#142` (`0719`) & `#141` (`0776` v2) landed; **0786**. |
| 3   | Complexity & control flow     | 9.4 (+0.1)       | 0.1 | **9.5** (=)      | —   | HAC: **0747** (`#615` merged, `max_cc` `19 -> 18`; scripts CC `16-18` remain). COH at bar.                              |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 9.2 (=)          | 0.3 | HAC: **0223**, **0534**, **0533**. COH: **0743** (`#143` approved, halted on red `main`).                               |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (+0.1)   | —   | Both at bar (`#140` `0608` restored `# why:` in 8 test modules; `957` / `39` in src).                                   |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.2 (=)          | 0.3 | HAC: **0533** / **0223**, **0270** (`#609` used CLI auto-discovery). COH: **0743**.                                     |
| 7   | Verification & determinism    | 9.3 (=)          | 0.2 | 8.9 (-0.5)       | 0.6 | HAC: **0780** (`files_over_900` = 2), **0759**. COH: **0783** (`#144` repairs red `main`), **0786**, **0759**.          |
| 8   | Resilience & failure modes    | 9.3 (=)          | 0.2 | **9.5** (=)      | —   | HAC: **0779**, **0781**, **0784** (500c clip), **0785** (null touch_set), **0625** (`#609` shipped follow-up). COH ok.  |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.5** (=)      | —   | Both at bar (`0762` fixing wire-log redaction gaps).                                                                    |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (+0.1)       | 1.7 | HAC: **0636** (831 pending), **0782**, **0412**. COH: **0620** (240 pending, 16 chrono), **0782** (`n=3/102`).          |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.0 (-0.1)       | 0.5 | HAC: **0714** merged. COH: **0762**, **0763**, **0786** (`#141+#142` broke `main`).                                     |
| 12  | Loop efficiency & economics   | 7.1 (=)          | 2.4 | 8.6 (=)          | 0.9 | HAC: **0779**, **0443**, **0383**, **0403**, **0775**. COH: **0770**, **0497**, **0409**, **0775**, **0781**.           |
|     | **Mean (12 aspects)**         | **8.87** (+0.01) |     | **9.13** (-0.01) |     | At or above 9.5: HAC Self-doc, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.                  |

---

## 3. Per-step timing (`todo/flow-*.log`, `11` flows active/completed since `2026-12-06T21:19:52Z`)

Tracked `5` merged PRs (`COH #140–#142`, `HAC #615, #609`) and `6` other flows (`COH-0762`, `COH #143`, `COH #144`,
`HAC-0779`, `HAC-0754s2`, `HAC-0780`; note `4` new `21:38Z` launches `0781`, `0443`, `0698`, `0770` just entered Stage
1/2 at audit cutoff). Minutes unless suffixed `s`; `count / median / longest`.

| Step                                                           | Merged PRs (`5`: `COH #140–#142`, `HAC #615, #609`)       | Other active / halted flows (`6`)                           | Class               |
| -------------------------------------------------------------- | --------------------------------------------------------- | ----------------------------------------------------------- | ------------------- |
| Pre-flight (initial launch; overlap + base-ci + wt)            | 5 / 0.1 / 3.7 (`#141` `base-ci` 3.6m, `#615` 2.6m)        | 6 / 0.1 / 0.1                                               | working + CI wait   |
| Pre-flight (`0.0s` stopped on `intent-coverage`)               | 0                                                         | 6 / 0.0 / 0.0 (`0762` 2x, `0743`, `0779`, `0754s2`, `0780`) | churn (`0775`)      |
| Pre-flight (resume)                                            | 5 / 0.0 / 0.0                                             | 1 / 3.1 / 3.1 (`0779` `base-ci` 185.3s)                     | working + CI wait   |
| Stage 1 intent                                                 | 5 / 0.3 / 0.4                                             | 6 / 0.3 / 0.3                                               | working             |
| Stage 2 plan (success)                                         | 5 / 3.3 / 5.6                                             | 7 / 3.9 / 9.7 (`0779` stall-salvage 4.5m + re-plan 9.7m)    | working (`0785`)    |
| Stage 2 plan (failed: red `base main 1261750`)                 | 0                                                         | 1 / 1.6 / 1.6 (`0762` re-plan refused)                      | blocked on `main`   |
| Stage 3 execute (success)                                      | 5 / 8.1 / 33.0 (`#609` 33.0m, `#615` 26.2m)               | 4 / 11.7 / 21.5 (`0780` 18.6m; `0754s2` still running)      | working             |
| Stage 3 execute (failed: quota / touch-set / null `touch_set`) | 1 / 1.1 / 1.1 (`#615`)                                    | 2 / 2.7 / 4.9 (`0762` out-of-set 4.9m; `0779` null 0.5m)    | churn (`0785`)      |
| Stage 4 review (approved run)                                  | 5 / 7.7 / 45.7 (`#609` 45.7m, `#615` 11.3m)               | 1 / 3.9 / 3.9 (`#144`)                                      | working + CI        |
| Stage 4 review (halted: `0770` Prettier / quota / red `main`)  | 3 / 14.1 / 43.1 (`#609` 43.1m, `#140` 14.1m, `#141` 9.6m) | 1 / 7.9 / 7.9 (`#143` halted on red `main 1261750`)         | churn / blocked     |
| Review iterations (total / first-pass clean)                   | 10 / 2 of 5 (`#142`, `#615` 1 iter)                       | 2 / 1 of 2 (`#144` 1 iter; `#143` halted iter 1)            |                     |
| Review iteration (wall)                                        | 10 / 8.1 / 15.4                                           | 2 / 4.7 / 6.0                                               | work + CI           |
| Reviewer ensemble turn (Stage 4 inner)                         | 10 / 6.9 / 11.6                                           | 2 / 3.7 / 4.3                                               | working             |
| Resolver pass (incl. carried-finding pass)                     | 8 / 3.5 / 20.9                                            | 1 / 1.3 / 1.3 (`#143`)                                      | working             |
| Full re-review with no reviewable change                       | 1 (`#141` iter 2, 3.8m)                                   | 0                                                           | churn (`0409/0497`) |
| Stage 4 CI registration wait                                   | 6 / 1.0 s / 2.0 s                                         | 2 / 1.0 s / 1.0 s                                           | waiting on CI       |
| Stage 4 settled CI wait (recorded)                             | 1 / 1.1 / 1.1 (`#609` iter 4, 65.3s)                      | 1 / 0.3 / 0.3 (`#144` iter 1, 16.7s)                        | waiting on CI       |
| Stage 5 calibrate (total; incl. CI waits)                      | 5 / 4.5 / 11.1 (`#615` 10.88m, `#609` 11.05m > 10m)       | 1 / 1.7 / 1.7 (`#144`)                                      | work + CI (`0383`)  |
| Stage 5 merged-head CI wait (carry-over commit)                | 2 / 8.0 / 8.5 (`#615` 7.43m, `#609` 8.52m; COH 0s)        | 0 (`#144` 0s)                                               | waiting on CI       |
| Stage 5 final-head CI wait                                     | 5 / 1.6 / 3.5 (9.5m total)                                | 1 / 0.8 / 0.8 (`#144` 48.6s)                                | waiting on CI       |
| Wrapper `verify`                                               | 5 / 0.1 / 0.1                                             | 1 / 0.1 / 0.1                                               | working             |
| Idle gap (stop/halt -> resume)                                 | 5 / 1339.9 / 1738.2 (5,229.2m total)                      | 7 / 0.5 / 1.6 (4.9m total)                                  | idle / parked       |
| PR open -> maintainer merge                                    | 5 / 52.2 / 1828.7 (`#609` 1828.7m, `#142` 47.7m)          | —                                                           | waiting on a human  |
| Inner S3 LLM/pytest split, pushes, per-reviewer turn, merges   | `NOT_MEASURED`                                            | `NOT_MEASURED`                                              | `0412`              |

**Churn to reach both gates:**

- **5 merged PRs (`COH #140–#142`, `HAC #615`, `#609`):** `70` commits total, **`39` (`55.7%`)** Stage 4/5
  bookkeeping/sync commits across `25` CI heads and **`241`** workflow runs (`204` passed, `20` failed, `17` cancelled —
  all `17` cancellations on `HAC #609`, `15` failures on `#609` + `5` on `#140`/`#141` from `0770` Prettier).
- **`COH #143` + `COH #144`:** `14` commits (`10` bookkeeping/sync), `4` CI heads, `32` runs (`30` passed, `2` failed on
  `#143` from red `main 12617509`; `0` cancellations).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0145`, 146 rows; repeat rate 92.5%)

- No new rows appended since `2026-12-06T21:19:52Z`, **but two unrecorded repeats occurred in this window:**
  1. **Batch-readiness skip (`CF-0003` / `0725` / `0749`):** `COH #140–#142` merged at `21:22:40Z` with no
     `pr_readiness.py` batch verdict recorded in `.agents/ledger/batch-readiness.jsonl` (last row
     `2026-12-05T14:16:34Z`), letting `#141 + #142` break `COH main` at `12617509`.
  2. **`intent-coverage` pre-launch miss (`CF-0049` / `CF-0128`):** `5/5` launches at `21:14:47Z–21:14:53Z` (`0762`,
     `0743`, `0779`, `0754`, `0780`) failed `preflight` (`0.0s`) on `intent-coverage-*.json` before fixing and
     relaunching (`0775`).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area   | Change / Evidence                                                                                                 |
| -------- | -------- | --------------- | ----------------------------------------------------------------------------------------------------------------- |
| **0784** | new      | 8, 12 / Stage 4 | Don't truncate `evidence` at 500c before `out_of_touch_set_evidence` parses paths (`tests/test_shallo` on `#143`) |
| **0785** | new      | 8, 12 / Stage 2 | Fail closed in Stage 2 when stall-salvaged plan omits `## Touch Set` (`0779` `touch_set: null`, ~13m lost)        |
| **0786** | new      | 7, 11 / Stage 3 | Implement `0725` Options 1/3: guard whole-tree ratchets vs splits in admission/keys (`#141+#142` red `main`)      |
| **0782** | extended | 10, 12 / audit  | COH also hit `tokens_median` from `n=3/102` (`2.94%`); HAC `3/533` (`0.56%`); guard `< 5` coverage                |
| **0775** | extended | 12 / harness    | Enforce `intent-coverage` before launch (`5/5` `21:14Z` misses) and batch `pr_readiness.py` before sweeps         |
| **0383** | extended | 12 / Stage 5    | `HAC #609` Stage 5 ran `11.05m` (`8.52m` merged-head CI on `c9157825` + `1.08m` final-head CI)                    |
| **0403** | extended | 12 / pipeline   | `39/70` (`55.7%`) commits on the 5 merged PRs were Stage 4/5 bookkeeping/sync across `241` CI runs                |
| **0412** | extended | 10 / flow logs  | `11/11` logs kept (`100%`); Stage 3 inner split, pushes, per-reviewer turns, target merges `NOT_MEASURED`         |

_(Active/launching/parked do-not-touch beans observed and reported to parent without editing `.beans/*.md`: `0443`,
`0698`, `0739`, `0743`, `0747`, `0754`, `0762`, `0770`, `0779`, `0780`, `0781`, `0783`.)_

---

## 6. Examined and Found in Order

- `11/11` tracked flows retained UTC-stamped `todo/flow-*.log` files (`0` missing logs).
- `COH #142` (`0719`, `17.3m` end-to-end), `HAC #615` (`0747` s2, Stage 4 1 iter), and `COH #144` (`0783` repair,
  `11.3m` end-to-end) each reached **3/3 APPROVED** in **1 review iteration** with **0 failed** and **0 cancelled** CI
  runs.
- `HAC main` (`82456afc`) is **100% green** (`7/7` workflows); `0` reverts; `0` `--skip-review`; `0` bare `except` or
  silent `pass`; `0` unpinned Actions/Docker `FROM`; `100.0%` return-typed in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-06T13:42:54Z` | `holon-agentic-coder` | `aac09d5f9` | 0.816327 | 40 / 49        |
| `2026-12-06T13:42:54Z` | `holon-coherence`     | `62c5c14f3` | 0.857143 | 30 / 35        |
| `2026-12-06T21:09:56Z` | `holon-agentic-coder` | `d617f4b0d` | 0.816327 | 40 / 49        |
| `2026-12-06T21:09:56Z` | `holon-coherence`     | `39d62330b` | 0.857143 | 30 / 35        |
| `2026-12-06T21:38:10Z` | `holon-agentic-coder` | `82456afc6` | 0.816327 | 40 / 49        |
| `2026-12-06T21:38:10Z` | `holon-coherence`     | `12617509b` | 0.857143 | 30 / 35        |
