# Holon Ecosystem Architecture & Source-Code Audit (2026-12-06T23-29-16Z)

**Trigger:** fifth-merge self-improvement audit (`9` merges since
[ecosystem-audit-report-2026-12-06T21-38-10Z.md](ecosystem-audit-report-2026-12-06T21-38-10Z.md)): HAC `#616`
(`9fba42b6`, bean `0780`), HAC `#617` (`a2eae914`, bean `0754` s2), HAC `#618` (`903904a2`, bean `0779`), HAC `#619`
(`b0e03ce6`, bean `0762` hac), HAC `#620` (`ca004c7b`, bean `0781`), HAC `#621` (`f11e4da0`, bean `0770`), HAC `#623`
(`1f83cc66`, bean `0784`), HAC `#624` (`debd441f`, bean `0785`), and COH `#144` (`94e7b768`, bean `0783`).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-06T23-29-16Z.json`. Flow timing from all `14` `todo/flow-<slug>.log` files active
or completed in this window (`9` merged + `5` other/in-flight/halted); commits, workflow runs, and PR times from GitHub;
coordinator failure ledger rows `CF-0001..CF-0147` (`148` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`holon-coherence` `main` is GREEN (`94e7b768`, 6/6 workflows) via `COH #144`:** Bean `0783` (`COH #144`, `11.3m`
  end-to-end, `1` iter, `0` cancels) repaired `tests/test_shallow_wrapper_ratchet.py` after `#141 + #142`, lifting COH
  Verification `8.9 -> 9.4` (+0.5) and unblocking `COH #143` (`0743`, resumed iter 2 at `23:28:58Z`, `3/3 APPROVED` in
  `5.2m`) and `0762` v2 (`23:28:58Z`).
- **`holon-agentic-coder` `main` went RED at `a2eae914..debd441f` (`#616` + `#617` batch collision):** `HAC #616`
  (`9fba42b6`, `0780`) split `test_url_credential_redaction.py` (`911L`) and `test_agent_runner.py` (`926L`, cutting
  `tests.files_over_900` `2 -> 1`) and introduced `TEST_MODULE_MAX_LINES = 900` in `scripts/check_module_budgets.py`.
  Branched earlier, `HAC #617` (`a2eae914`, `0754` s2) grew `apps/sandbox-executor/tests/flow/stages/test_children.py`
  from `891L` to **`914L`** during Stage 4 iter 1 (`e1870433`). `pr_readiness.py` **explicitly flagged this collision**
  at `22:42:28Z` (`batch-readiness.jsonl` row 14: `verdict: "not-ready"`,
  `"adding PR #617 turns the combined suites red"`) and row 15 (`22:50:36Z`) certified ONLY `#616 #618 #619 #620`
  (`BATCH READY`). Yet `#617` was merged anyway at `23:04:49Z` (`18s` after `#616`), breaking `Test - Hygiene`,
  `Test - Stress`, and `Test - Unit` across `a2eae914..debd441f` (emergency repair Bean `0787` active); `#621`, `#623`,
  and `#624` (`23:14:20Z–23:14:39Z`) also merged with no `batch-readiness.jsonl` row. Logged **0788** (high) and
  extended **0786** and **0775**.
- **Major Resilience & Loop-Efficiency wave shipped (`HAC Resilience 9.3 -> 9.5`, `Loop 7.1 -> 7.4`):** In one wave, HAC
  merged `0754` s2 (`#617`), `0779` (`#618` org-quota `QuotaScope.PROVIDER`), `0762h` (`#619` log redactor init), `0781`
  (`#620` carried-finding clean-tree exit), `0770` (`#621` pinned Prettier plan formatting), `0784` (`#623` 500c
  evidence path preservation), and `0785` (`#624` Stage 2 fail-closed on null `touch_set`). Before `#624` merged, the
  `0785` bug cost `3` flows (`0779` `17.8m`, `0770` `11.4m`, `0443s2` `17.5m` = **`46.7m`**) on stall-salvaged plans
  missing `## Touch Set`.
- **Clean first-pass execution across `7/9` merged PRs:** `7/9` merged PRs
  (`#616, #618, #619, #620, #623, #624, COH #144`) reached `3/3 APPROVED` in **1 review iteration** with **0 failed**
  and **0 cancelled** CI runs; bookkeeping/sync commit share dropped `55.7% -> 33.3%` (`30/90` commits), and Stage 5 ran
  in `2.9m` median (`3.3m` max, `0` overruns).
- **Remaining loop drags:** `0443` Slice 2 (`#622`) halted at Stage 4 iter 1 (`31.1m`, `CF-0146` missing
  `target_sync_merge.py` / `target_sync_result.py` / `loop.py`), `8/13` initial launches hit `0.0s` `intent-coverage`
  stops (`0775`), `0787` hit a `45.3s` `holon/agent-antigravity` `NOT_LOGGED_IN` preflight abort under concurrent
  container probes (**0789**), and HAC `tokens_median` jumped `+130%` (`84,755 -> 195,371`) as coverage moved
  `3/533 -> 11/541` (`2.03%`, `0782`).

---

## 1. Metrics (current vs `2026-12-06T21-38-10Z`)

| Metric                               | `holon-agentic-coder@debd441fd`                     | `holon-coherence@94e7b768d`                     |
| ------------------------------------ | --------------------------------------------------- | ----------------------------------------------- |
| Non-test files / LOC                 | 488 / 70,091 (+0 / +546)                            | 116 / 14,255 (=)                                |
| Test files / LOC / tests             | 527 / 138,767 / 6,409 (+2 / +1,329 / +55)           | 106 / 27,813 / 1,436 (=)                        |
| Return-typed / typechecker           | 100.0% / mypy (4,361/4,361)                         | 100.0% / mypy (850/850)                         |
| Files >200 / >350 / >400 / >900      | 110 / 17 / 15 / 0 (>200 +3)                         | 14 / 3 / 0 / 0 (=)                              |
| Max CC / max nesting / noqa          | 18 / 6 / 24 (=)                                     | 14 / 4 / 5 (=)                                  |
| Shallow wrappers                     | 254 (5.8%, was 5.9%)                                | 49 (5.8%, =)                                    |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 11)                           | 0 / 0 / 5 (shrinkable 9)                        |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                                     | 0 / 5 / 0 (=)                                   |
| Docstrings / `# why:` / other prose  | 9 / 959 / 3 (why +2)                                | 0 / 39 / 0 (=)                                  |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                         | 13 / 5 (=)                                      |
| `unittest` imports / tests >900L     | 0 / **1** (`test_children.py` 914L; 2->1 via #616)  | 0 / 0 (=)                                       |
| Import SCCs / top hub / unimported   | 1 / `flow` 158 / 0 (=)                              | 0 / `settings` 28 / 0 (=)                       |
| Unpinned Actions / Docker FROM       | 0 / 0                                               | 0 / 0                                           |
| Pending fragments files/rows; chrono | 855 / 10,057 (+24f / +165r); 0                      | 243 / 2,363 (+3f / +17r); 16                    |
| Reverts / guardrail touches (w=50)   | 0 / 4 (was 0 / 5)                                   | 0 / 6 (was 0 / 7)                               |
| Touch-set precision / recall         | 0.942 / 0.898 (was 0.941 / 0.896)                   | 0.991 / 0.991 (=)                               |
| EV error median / bug drag           | 13.105 / 23 (was 13.415 / 23)                       | 0.59 / 0 (=)                                    |
| Held-out pass@1                      | 0.816327 (40/49) (=)                                | 0.857143 (30/35) (=)                            |
| Duration median / tokens             | 926.2 s / 195,371.0 (`n=11/541` = `2.03%`; 0782)    | 250.6 s / 102,738.0 (`n=4/103` = `3.88%`; 0782) |
| `main` CI                            | **RED** (`Hygiene`, `Stress`, `Unit` on `debd441f`) | **green** (6/6 workflows on `94e7b768`; #144)   |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 855`, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and partial `tokens_per_verified_merge` (`n=11/541` `2.03%` HAC, `n=4/103` `3.88%`
COH; **0782**).

**Done well vs could be better:**

- **Done well:** Self-documenting hygiene (`100.0%` return typing, `9.8` HAC / `9.6` COH), zero bare `except` or silent
  `pass`, pinned CI/Docker (`0` unpinned), rapid target-repo bug resolution (`0779`, `0781`, `0783`, `0784`, `0785` all
  shipped cleanly), and `7/9` first-pass clean Stage 4 reviews.
- **Could be better:** Batch-merge enforcement (`#617` merged despite `not-ready` verdict, `#621/#623/#624` uncertified
  in `batch-readiness.jsonl` -> **0788**), whole-tree ratchet collision guarding (**0786**), `0443` Slice 2 (`#622`
  double-push halt), `intent-coverage` launch preflight discipline (**0775**), and pending ledger fragment promotion
  (`855` HAC / `243` COH files, **0636** / **0620**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                                |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ----------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar.                                                                       |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (=)          | 0.2 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537**. COH: **0786**, **0637** (5 stale overrides).                |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (Slice 3: `scripts/measure_ci_head_durations.py` CC 18, `pre_commit_credentials` CC 16/nesting 6).        |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 9.2 (=)          | 0.3 | HAC: **0223**, **0534**, **0533**. COH: **0743** (`#143` approved iter 2, in Stage 5).                                  |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`959` / `39` `# why:` in src).                                                                             |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.2 (=)          | 0.3 | HAC: **0533** / **0223**, **0270**. COH: **0743**.                                                                      |
| 7   | Verification & determinism    | 8.8 (-0.5)       | 0.7 | 9.4 (+0.5)       | 0.1 | HAC: **0787** (`main` red on `test_children.py` 914L), **0759**; (`#616` cut >900L 2->1). COH: `#144` green `main`.     |
| 8   | Resilience & failure modes    | **9.5** (+0.2)   | —   | **9.5** (=)      | —   | HAC reached bar (`#618` `0779`, `#620` `0781`, `#623` `0784`, `#624` `0785`); **0789** (`NOT_LOGGED_IN` retry).         |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.5** (=)      | —   | Both at bar (`#619` fixed log-redactor `key:`; COH **0762** v2 in Stage 2).                                             |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (=)          | 1.7 | HAC: **0636** (855 pending), **0782** (`11/541`), **0412**. COH: **0620** (243 pending, 16 chrono), **0782** (`4/103`). |
| 11  | Self-improvement efficacy     | 9.0 (-0.4)       | 0.5 | 9.2 (+0.2)       | 0.3 | HAC: **0788** (pre-merge batch gate), **0786**, **0787**. COH: `#144` restored `main`; **0786**, **0762**, **0763**.    |
| 12  | Loop efficiency & economics   | 7.4 (+0.3)       | 2.1 | 8.6 (=)          | 0.9 | HAC: **0443** (Slice 2 v2), **0383**, **0403**, **0775**, **0789**. COH: **0775**, **0762**.                            |
|     | **Mean (12 aspects)**         | **8.83** (-0.04) |     | **9.19** (+0.06) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.      |

---

## 3. Per-step timing (`todo/flow-*.log`, `14` flows active/completed in window)

Tracked `9` merged PRs (`HAC #616–#621, #623, #624`, `COH #144`) and `5` other/in-flight/halted flows (`HAC #622` /
`0443s2`, `COH #143` / `0743`, `COH 0762 v1`, `COH 0762 v2`, `HAC 0787`). Minutes unless suffixed `s`;
`count / median / longest`.

| Step                                                            | Merged PRs (`9`: `HAC #616–#621, #623, #624`, `COH #144`)     | Other active / halted flows (`5`)                              | Class              |
| --------------------------------------------------------------- | ------------------------------------------------------------- | -------------------------------------------------------------- | ------------------ |
| Pre-flight (initial launch; overlap + base-ci + wt)             | 9 / 0.1 / 0.2                                                 | 6 / 0.1 / 0.1 (`0787` aborted 45.3s `NOT_LOGGED_IN`)           | working (`0789`)   |
| Pre-flight (`0.0s` stopped on `intent-coverage`)                | 5 / 0.0 / 0.0 (`0780`, `0754s2`, `0779`, `0781`, `0785`)      | 4 / 0.0 / 0.0 (`0443s2`, `0743`, `0762` 2x)                    | churn (`0775`)     |
| Pre-flight (resume)                                             | 2 / 1.6 / 3.1 (`0779` `base-ci` 185.4s, `0770` 1.3s)          | 2 / 0.0 / 0.0 (`0443s2` 1.2s, `0743` 1.2s)                     | working + CI wait  |
| Stage 1 intent                                                  | 9 / 0.3 / 0.3                                                 | 5 / 0.3 / 2.2 (`0762` v2 134.2s)                               | working            |
| Stage 2 plan (success)                                          | 11 / 4.4 / 9.7 (`0779` stall-salvage 4.5m + re-plan 9.7m)     | 5 / 2.6 / 10.9 (`0443s2` stall-salvage 10.9m + re-plan 6.3m)   | working (`0785`)   |
| Stage 2 plan (failed: red `base main 1261750`)                  | 0                                                             | 1 / 1.6 / 1.6 (`0762` v1 re-plan refused)                      | blocked on `main`  |
| Stage 3 execute (success)                                       | 9 / 18.6 / 30.7 (`#624` 30.7m, `#623` 27.6m, `COH #144` 3.5m) | 2 / 17.2 / 29.6 (`0443s2` 29.6m, `0743` 4.9m)                  | working            |
| Stage 3 execute (failed: null `touch_set` / touch-set mismatch) | 2 / 0.4 / 0.5 (`0779` 27.3s, `0770` 19.0s — `0785`)           | 2 / 2.6 / 4.9 (`0443s2` null 20.0s; `0762` v1 out-of-set 4.9m) | churn (`0785`)     |
| Stage 4 review (approved run)                                   | 9 / 11.1 / 48.0 (`#621` 48.0m, `#617` 35.9m, `COH #144` 3.9m) | 1 / 5.2 / 5.2 (`COH #143` iter 2)                              | working + CI       |
| Stage 4 review (halted: out-of-touch / 500c clip)               | 0                                                             | 2 / 19.5 / 31.1 (`#622` 31.1m `CF-0146`, `#143` iter 1 7.9m)   | churn / blocked    |
| Review iterations (total / first-pass clean)                    | 11 / 7 of 9 (only `#617`, `#621` took 2 iters)                | 3 / 0 of 2 (`#622` halted iter 1; `#143` approved iter 2)      |                    |
| Review iteration (wall)                                         | 11 / 9.9 / 21.3                                               | 3 / 6.0 / 12.6                                                 | work + CI          |
| Reviewer ensemble turn (Stage 4 inner)                          | 11 / 9.8 / 21.3 (`#621` i1 21.3m)                             | 3 / 4.4 / 12.6                                                 | working            |
| Resolver pass (incl. post-halt fail)                            | 2 / 16.1 / 17.9 (`#617` 14.3m, `#621` 17.9m)                  | 2 / 9.6 / 17.7 (`#622` 17.7m, `#143` i1 1.6m)                  | working            |
| Stage 4 CI registration wait                                    | 3 / 1.0s / 2.0s                                               | 1 / 1.0s / 1.0s                                                | waiting on CI      |
| Stage 4 settled CI wait (recorded)                              | 2 / 0.4 / 0.5 (`#617` i2 32.4s, `#144` i1 16.7s)              | 0 (`#143` i2 settled in 2s on prior CI)                        | waiting on CI      |
| Stage 5 calibrate (total; incl. CI waits)                       | 9 / 2.9 / 3.3 (`0` overruns vs 10m budget)                    | 0 (`#143` entering S5 at audit cutoff)                         | work + CI          |
| Stage 5 merged-head CI wait (carry-over commit)                 | 0 (`0` target merges during these flows)                      | 0                                                              | waiting on CI      |
| Stage 5 final-head CI wait (incl. reg wait)                     | 9 / 1.7 / 2.2 (reg: 7 / 18.0s / 18.0s)                        | 0                                                              | waiting on CI      |
| Wrapper `verify`                                                | 9 / 0.1 / 0.1                                                 | 0                                                              | working            |
| Idle gap (stop/halt -> resume)                                  | 7 / 0.5 / 2.4                                                 | 7 / 0.8 / 117.8 (`COH #143` 117.8m waiting on `#144`)          | idle / parked      |
| PR open -> maintainer merge                                     | 9 / 65.4 / 98.9 (`#144` 98.9m, `#616` 85.3m, `#624` 22.0m)    | —                                                              | waiting on a human |
| Inner S3 LLM/pytest split, pushes, per-reviewer turn, merges    | `NOT_MEASURED`                                                | `NOT_MEASURED`                                                 | `0412`             |

**Churn to reach both gates:**

- **9 merged PRs (`HAC #616–#621, #623, #624`, `COH #144`):** `90` commits total, **`30` (`33.3%`, down from `55.7%`)**
  bookkeeping/sync commits across `22` CI heads and **`216`** workflow runs (`197` passed, `1` failed on `#621` i1, `18`
  cancelled — `9` on `#617` i1 and `9` on `#621` i1; **`7/9` PRs had `0` failed and `0` cancelled CI runs**).
- **Open `#622` (`0443s2`) + `#143` (`0743`):** `18` commits (`4` bookkeeping), `6` CI heads, `54` runs (`46` passed,
  `2` failed on `#143` from red `main 12617509`, `6` cancelled on `#622`).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0147`, 148 rows; repeat rate 92.6%)

- **New rows (`2`):** `CF-0146` (`23:08:37Z`, `intent-scope`, `0443` s2 `#622` missing `target_sync_merge.py` /
  `target_sync_result.py` / `loop.py`) and `CF-0147` (`23:24:04Z`, `intent-scope`, `0762` v1 missing
  `tests/test_mitm_addon_wire_and_edge.py`).
- **Unrecorded repeats in this window:**
  1. **Ignored `not-ready` batch verdict / missing batch check (`CF-0003` / `0725` / `0788`):** `#617` merged at
     `23:04:49Z` despite `batch-readiness.jsonl` row 14 (`22:42:28Z`, `not-ready`,
     `"adding PR #617 turns the combined suites red"`), and `#621/#623/#624` merged at `23:14:20Z–23:14:39Z` with no
     covering `BATCH READY` row.
  2. **`intent-coverage` pre-launch miss (`CF-0049` / `CF-0128` / `0775`):** `0785` (`22:16:43Z`) failed `0.0s`
     `preflight` on missing `intent-coverage-0785.json` after `21:45:06Z` (plus `0781` at `21:38:55Z` and `0443s2` at
     `21:38:59Z`).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area     | Change / Evidence                                                                                                   |
| -------- | -------- | ----------------- | ------------------------------------------------------------------------------------------------------------------- |
| **0788** | new      | 11, 12 / harness  | Enforce pre-merge sweep gate against `batch-readiness.jsonl`; block `not-ready` (`#617`) & uncertified sweeps       |
| **0789** | new      | 8, 12 / preflight | Retry transient `NOT_LOGGED_IN` once in `preflight.py` when `antigravity` session dir exists (`0787` `45.3s` abort) |
| **0786** | extended | 2, 11 / Stage 3   | Second whole-tree ratchet collision: `HAC #616` (900L test cap) + `#617` (`test_children.py` 914L -> red `main`)    |
| **0782** | extended | 10, 12 / audit    | `HAC tokens_median` jumped +130% (`84,755 -> 195,371`) on `11/541` (`2.03%`); `COH` `4/103` (`3.88%`)               |
| **0775** | extended | 12 / harness      | `0785` (`22:16:43Z`), `0781`, `0443s2` hit `0.0s` `intent-coverage` stops (`8/13` initial launches); `#621` batch   |
| **0403** | extended | 12 / pipeline     | `30/90` (`33.3%`, down from `55.7%`) bookkeeping/sync commits across `216` runs (`18` cancelled on `#617` & `#621`) |
| **0412** | extended | 10 / flow logs    | `14/14` (`100%`) logs kept; S3 inner LLM/pytest split (`18.6m`), pushes, per-reviewer turn (`9.8m`) `NOT_MEASURED`  |

_(Active/in-flight do-not-touch beans observed without editing `.beans/*.md`: `0787`, `0443`, `0762`, `0743`, `0754`.)_

---

## 6. Examined and Found in Order

- `14/14` tracked flows retained UTC-stamped `todo/flow-*.log` files (`100%`).
- `COH main` (`94e7b768`) is **100% green** (`6/6` workflows via `#144` `0783`).
- `7/9` merged PRs (`HAC #616, #618, #619, #620, #623, #624`, `COH #144`) reached **3/3 APPROVED** in **1 review
  iteration** with **0 failed** and **0 cancelled** CI runs; `9/9` Stage 5 runs stayed within budget (`2.9m` med, `3.3m`
  max).
- `0` reverts; `0` `--skip-review`; `0` bare `except` or silent `pass`; `0` unpinned Actions/Docker `FROM`; `100.0%`
  return-typed in both targets.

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
| `2026-12-06T23:29:16Z` | `holon-agentic-coder` | `debd441fd` | 0.816327 | 40 / 49        |
| `2026-12-06T23:29:16Z` | `holon-coherence`     | `94e7b768d` | 0.857143 | 30 / 35        |
