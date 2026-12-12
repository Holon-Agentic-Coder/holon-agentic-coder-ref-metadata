# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T00-14-33Z)

**Trigger:** fifth-merge self-improvement audit (`5` merges since `2026-12-06T23:38:55Z`,
[ecosystem-audit-report-2026-12-06T23-29-16Z.md](ecosystem-audit-report-2026-12-06T23-29-16Z.md)): `HAC #625`
(`ef28e340`, bean `0787`), `COH #143` (`f6a64636`, bean `0743`), `COH #145` (`a15fdc84`, calibration PR `#124`),
`COH #146` (`09c9ebed`, bean `0762` v2), and `COH #147` (`5cc09778`, bean `0763`).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T00-14-33Z.json`. Flow timing from all `4` `todo/flow-<slug>.log` files active in
this window (`HAC #625`, `COH #143` resume/S5, `COH #146`, `COH #147`; plus carried-over halted `HAC #622` / `0443s2`
and follow-up `COH #145` with no flow log); commits, workflow runs, and PR times from GitHub; coordinator failure ledger
rows `CF-0001..CF-0147` (`148` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are GREEN:** `HAC #625` (`ef28e340`, bean `0787`) split
  `apps/sandbox-executor/tests/flow/stages/test_children.py` (`914L -> <800L`), eliminating `tests.files_over_900`
  (`1 -> 0`) and restoring `holon-agentic-coder` `main` to **`7/7` green workflows** (`HAC Verification 8.8 -> 9.3`,
  `Self-improvement 9.0 -> 9.2`). `holon-coherence` `main` (`5cc09778`) stayed **`6/6` green workflows** across `4`
  merges (`COH #143`, `#145`, `#146`, `#147`).
- **Coherence `sys.exit` ratchet zeroed and security/resilience fixes landed:** `COH #143` (`0743`) migrated the last
  two non-entry-point `sys.exit(1)` calls in `commands/start.py` to `CommandExit` and cleared `SYS_EXIT_ALLOWANCE = {}`
  (`sys_exit_calls` `13 -> 11`, `Clean code 9.2 -> 9.4`, `Extensibility 9.2 -> 9.3`). `COH #146` (`0762` v2) closed all
  `4` wire-log secret redaction gaps in `scrubbing.py` (`Security 9.5 -> 9.6`), and `COH #147` (`0763`) fixed
  `merge_consecutive_roles` dropping `tool_calls` and `None` content.
- **Coherence held-out benchmark saturated at `1.0 (35/35)`:** `COH #146` and `#147` resolved the last `5` open defects
  on Coherence `main`, lifting `held_out_pass_at_1` from `0.857143 (30/35)` to **`1.0 (35/35)`**
  (`COH Self-improvement 9.2 -> 9.1`). Extended open bean **0790** to add new verified real open-defect tasks (never
  synthetic) on `5cc09778+`.
- **Clean first-pass flow execution (`4/4` 1-iter approved, `0` failed CI, `0` cancels in window):** All `4` flow runs
  in this window (`HAC #625`, `COH #143` i2, `COH #146`, `COH #147`) passed consensus in `1` iteration with `0` failed
  and `0` cancelled CI runs and `0` `0.0s` `intent-coverage` stops (`3/3` new launches clean).
- **Sweep-verification gap & temp worktree leaks (`0791`, new):** Even after bean `0788` landed `--verify-sweep`,
  `.agents/ledger/batch-readiness.jsonl` row 17 (`00:03:37Z`) certified `#143 #146 #147` while omitting open `COH #145`,
  yet all four merged together at `00:06:44Z–00:07:21Z`, and `HAC #625` merged at `00:06:12Z` without a row. Two
  orphaned `combined-check-*` temp worktrees also remain in `apps/holon-agentic-coder` `git worktree list`, and
  `.agents/pr-merging.md:94-95` still says `4` concurrent flows below line 92's `8`.

---

## 1. Metrics (current vs `2026-12-06T23-29-16Z`)

| Metric                               | `holon-agentic-coder@ef28e3400`                      | `holon-coherence@5cc09778c`                                 |
| ------------------------------------ | ---------------------------------------------------- | ----------------------------------------------------------- |
| Non-test files / LOC                 | 488 / 70,091 (=)                                     | 116 / 14,262 (= / +7)                                       |
| Test files / LOC / tests             | 528 / 138,787 / 6,409 (+1 / +20 / =)                 | 107 / 28,101 / 1,451 (+1 / +288 / +15)                      |
| Return-typed / typechecker           | 100.0% / mypy (4,361/4,361)                          | 100.0% / mypy (853/853, +3)                                 |
| Files >200 / >350 / >400 / >900      | 110 / 17 / 15 / 0 (=)                                | 14 / 3 / 0 / 0 (=)                                          |
| Max CC / max nesting / noqa          | 18 / 6 / 24 (=)                                      | 14 / 4 / 5 (=)                                              |
| Shallow wrappers                     | 254 (5.8%) (=)                                       | 49 (5.7%, was 5.8%)                                         |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 11) (=)                        | 0 / 0 / 5 (shrinkable 9) (=)                                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                      | 0 / 5 / 0 (=)                                               |
| Docstrings / `# why:` / other prose  | 9 / 959 / 3 (=)                                      | 0 / 40 / 0 (+1 why)                                         |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                          | 11 / 5 (`sys.exit` 13 -> 11 via `#143`)                     |
| `unittest` imports / tests >900L     | 0 / **0** (1 -> 0 via `#625`)                        | 0 / 0 (=)                                                   |
| Import SCCs / top hub / unimported   | 1 / `flow` 159 / 0 (`fan_in` +1)                     | 0 / `settings` 28 / 0 (=)                                   |
| Unpinned Actions / Docker FROM       | 0 / 0                                                | 0 / 0                                                       |
| Pending fragments files/rows; chrono | 858 / 10,074 (+3f / +17r); 0                         | 252 / 2,441 (+9f / +78r); 16                                |
| Reverts / guardrail touches (w=50)   | 0 / 4 (=)                                            | 0 / 6 (=)                                                   |
| Touch-set precision / recall         | 0.942 / 0.898 (=)                                    | 0.992 / 0.991 (was 0.991 / 0.991)                           |
| EV error median / bug drag           | 13.09 / 23 (was 13.105 / 23)                         | 0.56 / 0 (was 0.59 / 0)                                     |
| Held-out pass@1                      | 0.816327 (40/49) (=)                                 | **1.0 (35/35)** (was 0.857143 30/35; saturated -> **0790**) |
| Duration median / tokens             | 925.7 s / 185,832.5 (`n=12/542` = `2.21%`; **0782**) | 245.5 s / 92,017.0 (`n=7/107` = `6.54%`; **0782**)          |
| `main` CI                            | **green** (7/7 workflows on `ef28e340`; `#625`)      | **green** (6/6 workflows on `5cc09778`; `#147`)             |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 858`, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and partial `tokens_per_verified_merge` (`n=12/542` `2.21%` HAC, `n=7/107` `6.54%`
COH; **0782**).

**Done well vs could be better:**

- **Done well:** Both target `main` branches green (`HAC` `7/7`, `COH` `6/6`), `tests.files_over_900` restored to `0/0`,
  `COH` non-entry `sys.exit` allowances cleared to `{}` (`#143`), all `4` wire-log redaction gaps closed (`#146`), and
  `4/4` window flow runs cleared Stage 4 in `1` iteration with `0` cancels and `0` `intent-coverage` stops.
- **Could be better:** Coherence held-out benchmark reached `1.0` saturation (**0790**), `COH #145` slipped past
  `--verify-sweep` (`0791`), Coherence still lacks the `ubuntu-latest` gate job (`19/34` `55.9%` bookkeeping commits,
  `65–66s` Stage 5 CI waits; **0403** / **0383**), `123.0s` Stage 1 pre-dispatch silence on `COH #146` (**0412**), and
  pending ledger fragment backlog (`858` HAC / `252` COH files; **0636** / **0620**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                        |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | --------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar.                                                               |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (=)          | 0.2 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537**. COH: **0786**, **0637** (5 stale overrides).        |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (Slice 3: `scripts/measure_ci_head_durations.py` CC 18, `pre_commit_credentials` CC 16).          |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 9.4 (+0.2)       | 0.1 | HAC: **0223**, **0534**, **0533**. COH: `#143` (`0743`) zeroed `SYS_EXIT_ALLOWANCE` (`sys_exit` `13 -> 11`).    |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`959` / `40` `# why:` in src).                                                                     |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.3 (+0.1)       | 0.2 | HAC: **0533** / **0223**, **0270**. COH: `#143` `CommandExit`, `#146` unified key rule.                         |
| 7   | Verification & determinism    | 9.3 (+0.5)       | 0.2 | **9.5** (+0.1)   | —   | HAC: **0759** (`#625` restored green `main` & `files_over_900` `1->0`). COH at bar (`6/6` green, `+15` tests).  |
| 8   | Resilience & failure modes    | **9.5** (=)      | —   | **9.5** (=)      | —   | Both at bar; HAC **0789** (`NOT_LOGGED_IN` retry), COH `#147` fixed `merge_consecutive_roles`.                  |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (+0.1)   | —   | Both at bar; COH `#146` closed `4` `scrubbing.py` wire-log redaction gaps.                                      |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (=)          | 1.7 | HAC: **0636** (858 pending), **0782** (`12/542`), **0412**. COH: **0620** (252 pending, 16 chrono), **0782**.   |
| 11  | Self-improvement efficacy     | 9.2 (+0.2)       | 0.3 | 9.1 (-0.1)       | 0.4 | HAC: `#625` green `main`, `0788` landed, **0786** open. COH: **0790** (pass@1 `1.0` saturated), **0791**.       |
| 12  | Loop efficiency & economics   | 7.4 (=)          | 2.1 | 8.7 (+0.1)       | 0.8 | HAC: **0443** (`#622`), **0383**, **0403**, **0775**, **0789**. COH: **0403** (`ubuntu-latest` gate), **0383**. |
|     | **Mean (12 aspects)**         | **8.89** (+0.06) |     | **9.23** (+0.04) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.    |

---

## 3. Per-step timing (`todo/flow-*.log`, active flows since `2026-12-06T23:38:55Z`)

Tracked all `5` merged PRs (`HAC #625` / `0787`; `COH #143` / `0743` resume + S5 in window; `COH #145` follow-up PR
`#124` with no flow log; `COH #146` / `0762` v2; `COH #147` / `0763`), plus carried-over halted `HAC #622` (`0443` s2,
halted before window at `23:00:00Z`). Format: `count / median / longest`.

| Step                                                                           | Active / Merged window flows (`4` logged + `COH #145`)                                               | Class                       |
| ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- | --------------------------- |
| Pre-flight (initial launch; overlap + base-ci + wt)                            | 4 / 7.2s / 8.4s (`0787` a1 `8.4s`, `0787` a2 `5.8s`, `#146` `6.5s`, `#147` `8.0s`)                   | working                     |
| Pre-flight (`0.0s` stopped on `intent-coverage`)                               | 0 (`3/3` new launches passed; `#143` had a `0.0s` stop at `21:14Z` earlier)                          | —                           |
| Pre-flight (credential abort `NOT_LOGGED_IN`)                                  | 1 / 45.3s / 45.3s (`0787` attempt 1 at `23:29:57Z` -> **0789**)                                      | churn (`0789`)              |
| Pre-flight (resume)                                                            | 1 / 1.2s / 1.2s (`COH #143` at `23:28:57Z`)                                                          | working                     |
| Stage 1 intent                                                                 | 3 / 16.7s / 134.2s (`COH #146` spent `123.0s` before container dispatch)                             | working + unlogged (`0412`) |
| Stage 2 plan (success)                                                         | 3 / 2.6m / 2.7m (`#625` `2.7m`, `#146` `2.6m`, `#147` `2.3m`)                                        | working                     |
| Stage 3 execute (success)                                                      | 3 / 5.0m / 12.4m (`#625` `12.4m`, `#146` `3.8m`, `#147` `4.9m`)                                      | working                     |
| Stage 4 review (approved run)                                                  | 4 / 4.5m / 8.5m (`#625` `8.5m`, `#143` i2 `5.2m`, `#146` `3.9m`, `#147` `3.9m`)                      | working + CI                |
| Review iterations (total in window / 1st-pass approved)                        | 4 / 4 of 4 (`0` failed CI, `0` cancelled CI in window)                                               |                             |
| Review iteration (wall)                                                        | 4 / 3.5m / 7.5m (`#625` `7.5m`, `#143` i2 `2.9m`, `#146` `3.5m`, `#147` `3.5m`)                      | working + CI                |
| Reviewer ensemble turn (Stage 4 inner)                                         | 4 / 3.4m / 7.3m (`#625` `7.3m`, `#143` i2 `2.8m`, `#146` `3.4m`, `#147` `3.4m`)                      | working                     |
| Stage 4 CI registration wait                                                   | 4 / 1.0s / 2.0s                                                                                      | waiting on CI               |
| Stage 4 settled CI wait (recorded)                                             | 1 / 32.7s / 32.7s (`HAC #625`; `#143`, `#146`, `#147` already green)                                 | waiting on CI               |
| Stage 5 calibrate (total; incl. CI waits)                                      | 4 / 2.0m / 2.8m (`#625` `2.8m`, `#143` `1.9m`, `#146` `1.9m`, `#147` `1.9m`; `0` overruns)           | work + CI                   |
| Stage 5 final-head CI reg wait                                                 | 4 / 18.0s / 18.0s                                                                                    | waiting on CI               |
| Stage 5 final-head CI settle wait                                              | 4 / 65.7s / 98.0s (`#625` `98.0s`, `#143` `65.0s`, `#146` `65.3s`, `#147` `66.1s`)                   | waiting on CI               |
| Wrapper `verify`                                                               | 4 / 4.0s / 5.2s                                                                                      | working                     |
| Idle gap (stop/halt -> resume)                                                 | 2 / 60.3m / 117.8m (`0787` `2.8m` after `NOT_LOGGED_IN`; `#143` `117.8m` waiting on `#144`)          | idle / parked               |
| PR open -> maintainer merge (`5` merged PRs)                                   | 5 / 29.0m / 163.2m (`#625` `17.6m`, `#143` `163.2m`, `#145` `37.8m`, `#146` `29.0m`, `#147` `11.6m`) | waiting on a human          |
| `Stage 1` pre-dispatch, `S3` LLM/pytest, pushes, per-reviewer turn, `COH #145` | `NOT_MEASURED`                                                                                       | `NOT_MEASURED`              | **0412** |

**Churn to reach both gates (`5` merged PRs: `HAC #625`, `COH #143`, `COH #145`, `COH #146`, `COH #147`):**

- `34` commits total, **`19` (`55.9%`, up from `33.3%`)** bookkeeping/sync commits across `11` CI heads and **`92`**
  workflow runs (`90` passed, `2` failed on `COH #143` i1 from pre-`#144` red main, `0` cancelled; all `4` new runs in
  this window had `0` failed and `0` cancelled runs).
- Carried-over open `HAC #622` (`0443` s2, halted `23:00:00Z`): `10` commits (`2` bookkeeping), `3` CI heads, `30` runs
  (`24` passed, `6` cancelled).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0147`, 148 rows; repeat rate 92.6%)

- **New rows (`0`):** No new entries logged in `.agents/ledger/coordinator-failures.jsonl` since `2026-12-06T23:38:55Z`.
- **Unrecorded repeats / gaps observed in this window:**
  1. **Uncertified PR merged alongside verified sweep (`CF-0003` / `0788` / `0791`):** `batch-readiness.jsonl` row 17
     (`2026-12-07T00:03:37Z`) certified `#143 #146 #147` while omitting open `COH #145`, yet `#143 #145 #146 #147`
     merged together (`00:06:44Z–00:07:21Z`), and `HAC #625` merged at `00:06:12Z` without a row.
  2. **Transient `NOT_LOGGED_IN` preflight abort (`0789`):** `0787` (`23:29:57Z`) lost `45.3s` + `2.8m` idle before
     manual relaunch (already captured in `0789` by the prior audit).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                   |
| -------- | -------- | ------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **0791** | new      | 11, 12 / harness    | `--verify-sweep` open-PR omission check (`COH #145`), prune leaked `combined-check-*` worktrees, `4 -> 8` cap doc   |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@5cc09778` reached `pass_at_1 = 1.0 (35/35)` saturation via `COH #146` + `#147`           |
| **0782** | extended | 10, 12 / audit      | `HAC tokens_median` `185,832.5` (`n=12/542 = 2.21%`); `COH` `92,017.0` (`n=7/107 = 6.54%`), no coverage display yet |
| **0775** | extended | 12 / harness        | `3/3` clean initial `intent-coverage` launches (`HAC #625`, `COH #146`, `COH #147`), `COH #145` batch gap           |
| **0403** | extended | 12 / pipeline       | `19/34` (`55.9%`) bookkeeping/sync commits across `92` runs; Coherence still lacks `ubuntu-latest` gate (`#145` 8x) |
| **0412** | extended | 10 / flow logs      | `4/4` flow-driven PRs logged; `123.0s` unlogged Stage 1 pre-dispatch wait on `COH #146`, S3/reviewer splits missing |
| **0383** | extended | 12 / Stage 5        | `4/4` Stage 5 runs `<= 2.8m` (`2.0m` med, `0` overruns), still paying `65.7s` med / `98.0s` max final-head CI wait  |

_(Do-not-touch in-flight beans observed without editing `.beans/*.md`: `0443`, `0789`, `0786`, `0747`, `0608`, `0379`;
completed in this window: `0787`, `0743`, `0762`, `0763`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@ef28e340` (`7/7` workflows via `#625`) and
  `holon-coherence@5cc09778` (`6/6` workflows via `#147`).
- `4/4` flow-driven runs in the window (`HAC #625`, `COH #143` i2, `COH #146`, `COH #147`) retained UTC-stamped
  `todo/flow-*.log`, passed `intent-coverage` on launch (`3/3` new), and reached **3/3 APPROVED** in **1 iteration**
  with **`0` failed** and **`0` cancelled** CI runs.
- `4/4` Stage 5 calibration runs finished within the `10m` budget (`2.0m` med, `2.8m` max, `0` overruns).
- `0` reverts; `0` `--skip-review`; `0` bare `except` or silent `pass`; `0` unpinned Actions/Docker `FROM`; `100.0%`
  return-typed in both targets; `0` test files `>900L` in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-06T21:09:56Z` | `holon-agentic-coder` | `d617f4b0d` | 0.816327 | 40 / 49        |
| `2026-12-06T21:09:56Z` | `holon-coherence`     | `39d62330b` | 0.857143 | 30 / 35        |
| `2026-12-06T21:38:10Z` | `holon-agentic-coder` | `82456afc6` | 0.816327 | 40 / 49        |
| `2026-12-06T21:38:10Z` | `holon-coherence`     | `12617509b` | 0.857143 | 30 / 35        |
| `2026-12-06T23:29:16Z` | `holon-agentic-coder` | `debd441fd` | 0.816327 | 40 / 49        |
| `2026-12-06T23:29:16Z` | `holon-coherence`     | `94e7b768d` | 0.857143 | 30 / 35        |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef28e3400` | 0.816327 | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | 1.0      | 35 / 35        |
