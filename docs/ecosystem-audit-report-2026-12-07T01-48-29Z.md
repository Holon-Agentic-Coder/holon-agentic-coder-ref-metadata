# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T01-48-29Z)

**Trigger:** fifth-merge self-improvement audit (`7` merges since `2026-12-07T00:20:19Z`,
[ecosystem-audit-report-2026-12-07T00-14-33Z.md](ecosystem-audit-report-2026-12-07T00-14-33Z.md)): `HAC #626`
(`fcc79e0b`, bean `0379`), `HAC #627` (`39b5dd5c`, bean `0534`), `HAC #628` (`bfcb8ee9`, bean `0789`), `HAC #629`
(`f8ac0a92`, bean `0736`), `HAC #630` (`83ccf7d5`, bean `0786`), `COH #151` (`e3cbfe3a`, bean `0530` v2), and `COH #150`
(`97201a6e`, bean `0608` s12 v2).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T01-48-29Z.json`. Flow timing from all `14` `todo/flow-*.log` files active in
this window (`7` merged PRs `HAC #626`–`#630`, `COH #150`–`#151`; `3` halted runs `COH #148`, `COH #149`, `HAC 0767`;
`4` active Stage 4 runs `HAC #631`, `#632`, `#633`, `0747` s3); commits, workflow runs, and PR times from GitHub;
coordinator failure ledger rows `CF-0001..CF-0149` (`150` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches remain GREEN (`HAC` `7/7`, `COH` `6/6`):** `HAC #630` (`83ccf7d5`) keeps `holon-agentic-coder`
  `7/7` green across `5` merges (`#626`–`#630`), and `COH #150` (`97201a6e`) keeps `holon-coherence` `6/6` green across
  `2` merges (`#150`–`#151`).
- **Boundary, resilience, and self-improvement wins landed across both targets:** `HAC #626` (`0379`) cleared the last
  `runners/__init__.py` logic exemption (`test_no_init_logic.py`), `HAC #627` (`0534`) removed the last library
  `sys.exit()` in `agent_runner.py` (`sys_exit_calls` `63 -> 61`), `HAC #628` (`0789`) fixed transient `NOT_LOGGED_IN`
  preflight aborts, `HAC #629` (`0736`) enabled Stage 3 adoption of completed `E-.../_` branches, `HAC #630` (`0786`)
  landed Stage 3 admission whole-tree ratchet collision guarding, `COH #151` (`0530` v2) retired
  `proxy/steps/_compat.py` and dynamic `sys.modules['holon_coherence.mitm_addon']` probes (`src.files` `116 -> 115`),
  and `COH #150` (`0608` v2) restored `# why:` rationale comments across `7` test modules.
- **Coherence held-out benchmark stays saturated at `1.0 (35/35)` (`0790`):** Neither `COH #150` nor `#151` added new
  real open-defect tasks; extended **0790** (recommend priority bump to `high`).
- **Four systemic churn & failure patterns in this window (3 new high-priority beans `0792`–`0794` + `0384`):**
  1. **`post_merge_prune.py` refuses superseded open PRs and misses renamed `-v2` slugs (`0792`, new):** `COH #148` and
     `#149` remain `OPEN` with stranded worktrees/branches after `#151`/`#150` merged (`#148` caused
     `POST-MERGE PRUNE FAILED` via `open pull request`, while `#149` `coh-restore-why-tests-batch2` failed `base_slug`
     matching against `coh-why-tests-batch2-v2` — same mismatch pending for `HAC #622` vs `#631`).
  2. **Stage 4 `429` quota aborts push wasted CI heads and discard approved reviewer turns (`0793`, new):** `limit-wait`
     (`988s–1308s`) auto-resumed all `4` quota-hit flows (`#150`, `#151`, `#630`, `#631`), but Stage 4 still pushed a
     `chore(review)` ledger commit on `verdict=FAILED` (`adebd226`, `62100d13`, `a20b67fd`, `d3dfcd61` -> `70.0%`
     bookkeeping/sync churn) and re-ran already-`APPROVED` Reviewer 1 on `#150` and `#151`.
  3. **Four consecutive `intent-scope` halts (`CF-0146..CF-0149`, `~72.9m` lost -> `0794`, new):** `intent-scope` is now
     `53/150` (`35.3%`) of the failure ledger (`92.7%` repeat rate); `COH #148` also aborted in `0.0s` at Stage 1 on
     missing `assumption_validation`/`assumption_risk` for `A3`, and `holon intent-check` `Proposed companions` were
     dropped without grepping `src/`/`tests/`.
  4. **Default `90s` Stage 2 planner stall budget kills `gemini-4-neon` (`0384`, extended):** Killed `3` distinct Stage
     2 runs (`5` kills total): `HAC #630` a1 (`275.5s` wasted), `COH #150` (`90.1s`, recovered), and `HAC 0767`
     (`90.1s` + `90.0s` -> `466.4s` Stage 2 halt after committing `touch_set: null`).
  5. **Uncertified merge sweeps (`0791`, extended):** Both merge sweeps (`HAC #626`–`#629` and `#630` +
     `COH #150`–`#151`) merged with `0` new rows in `.agents/ledger/batch-readiness.jsonl` (row 17 at `00:03:37Z`
     remains latest), and `2` leaked `combined-check-*` temp worktrees remain in `apps/holon-agentic-coder`.

---

## 1. Metrics (current vs `2026-12-07T00-14-33Z`)

| Metric                               | `holon-agentic-coder@83ccf7d58`                      | `holon-coherence@97201a6ed`                         |
| ------------------------------------ | ---------------------------------------------------- | --------------------------------------------------- |
| Non-test files / LOC                 | 490 / 70,364 (+2 / +273)                             | 115 / 14,200 (-1 / -62 via `#151`)                  |
| Test files / LOC / tests             | 529 / 139,499 / 6,435 (+1 / +712 / +26)              | 107 / 28,144 / 1,451 (= / +43 / =)                  |
| Return-typed / typechecker           | 100.0% / mypy (4,381/4,381)                          | 100.0% / mypy (847/847, -6)                         |
| Files >200 / >350 / >400 / >900      | 111 / 17 / 15 / 0 (+1 / = / = / =)                   | 14 / 3 / 0 / 0 (=)                                  |
| Max CC / max nesting / noqa          | 18 / 6 / 24 (=)                                      | 14 / 4 / 5 (=)                                      |
| Shallow wrappers                     | 254 (5.8%) (=)                                       | 49 (5.8%, was 5.7% on 847 funcs)                    |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 11) (=)                        | 0 / 0 / 5 (shrinkable 9) (=)                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                      | 0 / 5 / 0 (=)                                       |
| Docstrings / `# why:` / other prose  | 9 / 960 / 3 (= / +1 / =)                             | 0 / 40 / 0 (=)                                      |
| `sys.exit` / direct env reads        | **61** / 76 (`sys_exit` 63 -> 61 via `#627`)         | 11 / 5 (=)                                          |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                            | 0 / 0 (=)                                           |
| Import SCCs / top hub / unimported   | 1 / `flow` 160 / 0 (`fan_in` +1)                     | 0 / `settings` 28 / 0 (=)                           |
| Unpinned Actions / Docker FROM       | 0 / 0                                                | 0 / 0                                               |
| Pending fragments files/rows; chrono | 873 / 10,169 (+15f / +95r); 0                        | 258 / 2,493 (+6f / +52r); 16                        |
| Reverts / guardrail touches (w=50)   | 0 / 4 (=)                                            | 0 / 6 (=)                                           |
| Touch-set precision / recall         | 0.943 / 0.899 (was 0.942 / 0.898)                    | 0.992 / 0.991 (=)                                   |
| EV error median / bug drag           | 13.05 / 23 (was 13.09 / 23)                          | 0.56 / 0 (=)                                        |
| Held-out pass@1                      | 0.816327 (40/49) (=)                                 | **1.0 (35/35)** (=; saturated -> **0790**)          |
| Duration median / tokens             | 934.6 s / 152,568.0 (`n=17/547` = `3.11%`; **0782**) | 254.95 s / 92,017.0 (`n=9/109` = `8.26%`; **0782**) |
| `main` CI                            | **green** (7/7 workflows on `83ccf7d5`; `#630`)      | **green** (6/6 workflows on `97201a6e`; `#150`)     |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 873`, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and partial `tokens_per_verified_merge` (`n=17/547` `3.11%` HAC, `n=9/109` `8.26%`
COH; **0782**).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`7/7` HAC, `6/6` COH), `7/7` merged PRs cleared Stage 4 in `1` complete
  review cycle with `0` failed CI runs, `HAC #626` + `#627` zeroed `runners/__init__.py` logic and library `sys.exit()`,
  `COH #151` retired `_compat.py` + `sys.modules` probes, `HAC #630` added whole-tree ratchet Stage 3 admission guards,
  and `limit-wait` (`988s–1308s`) automatically recovered `4/4` flows from the `429` quota reset without manual action.
- **Could be better:** `post_merge_prune.py` refused/missed superseded open PRs `#148`/`#149` (**0792**), Stage 4 pushed
  `chore(review)` CI heads on `FAILED` quota aborts and re-ran approved `R1` (**0793**), `CF-0146..0149` repeated
  `intent-scope` halts (`72.9m` lost; **0794**), `90s` Stage 2 stall kills hit `3` `gemini-4-neon` runs (**0384**), both
  merge sweeps bypassed `batch-readiness.jsonl` (**0791**), Coherence held-out `pass@1` stays saturated (**0790**), and
  bookkeeping/sync churn hit `49/70` (`70.0%`) (**0403**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                       |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | -------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (+0.1)       | 0.6 | **9.6** (+0.1)   | —   | HAC: `#626` (`0379`) cleared `runners/__init__.py`; **0531** (last SCC, 15 modules). COH: `#151` (`0530`)      |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (=)          | 0.2 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537**. COH: **0786**, **0637** (5 stale overrides).       |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: **0747** (Slice 3 active in S4; `measure_ci_head_durations.py` CC 18, `pre_commit_credentials` CC 16).    |
| 4   | Clean code & idiomatic Python | 8.8 (+0.1)       | 0.7 | 9.4 (=)          | 0.1 | HAC: `#627` (`0534`) zeroed library `sys.exit` (`63->61`); **0533** (active S4), **0223**.                     |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`960` / `40` `# why:` in src; `COH #150` restored `7` test modules).                              |
| 6   | Extensibility & seams         | 8.7 (+0.1)       | 0.8 | 9.4 (+0.1)       | 0.1 | HAC: `#626` `runners/registry.py`, `#627`, `#630`; **0533**, **0223**, **0270**. COH: `#151` removed `_compat` |
| 7   | Verification & determinism    | 9.3 (=)          | 0.2 | **9.5** (=)      | —   | HAC: **0759** (`7/7` green `main`, `+26` tests). COH at bar (`6/6` green, `1,451` tests).                      |
| 8   | Resilience & failure modes    | **9.6** (+0.1)   | —   | **9.5** (=)      | —   | HAC: `#628` (`0789`), `#629` (`0736`); **0384** (`90s` S2 stall), **0793**. COH at bar.                        |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (=)      | —   | Both at bar (`0` unpinned Actions/Docker; precision `0.943` / `0.992`).                                        |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (=)          | 1.7 | HAC: **0636** (873 pending), **0782** (`17/547`), **0412**. COH: **0620** (258 pending, 16 chrono), **0782**.  |
| 11  | Self-improvement efficacy     | 9.3 (+0.1)       | 0.2 | 9.0 (-0.1)       | 0.5 | HAC: `#630` (`0786`), **0791**, **0794**. COH: **0790** (`pass@1` `1.0` saturated), **0792** (`#148/#149`).    |
| 12  | Loop efficiency & economics   | 7.5 (+0.1)       | 2.0 | 8.5 (-0.2)       | 1.0 | HAC: **0443** (`#631`), **0793**, **0794**, **0384**, **0403**. COH: **0403**, **0792**, **0793**, **0383**.   |
|     | **Mean (12 aspects)**         | **8.94** (+0.05) |     | **9.22** (-0.01) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.   |

---

## 3. Per-step timing (`todo/flow-*.log`, all `14` active/completed flows since `2026-12-07T00:20:19Z`)

Tracked `7` merged PRs (`HAC #626`–`#630`, `COH #150`–`#151`), `3` halted runs (`COH #148`, `COH #149`, `HAC 0767`), and
`4` active Stage 4 flows (`HAC #631` / `0443` v2, `HAC #632` / `0533`, `HAC #633` / `0701`, `HAC 0747` s3). Format:
`count / median / longest`.

| Step                                                                    | Window flows (`14` logged flows)                                                                                                | Class              |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| Pre-flight (initial launch; overlap + base-ci + wt)                     | 14 / 3.2s / 5.8s (`0` `intent-coverage` stops; `COH #151` `5.8s` max)                                                           | working            |
| Pre-flight (re-launch / resume)                                         | 2 / 2.0s / 2.5s (`COH #148` `2.5s`, `HAC #630` `1.4s`; plus `4` `limit-wait` auth-env `0.0s`)                                   | working            |
| Stage 1 intent (success)                                                | 14 / 17.2s / 25.5s (pre-dispatch `5.0s` med / `6.0s` max)                                                                       | working + unlogged |
| Stage 1 intent (`0.0s` schema fail `A3`)                                | 1 / 0.0s / 0.0s (`COH #148` missing `assumption_validation`/`assumption_risk` -> `27.0s` idle relaunch; **0794**)               | churn (`0794`)     |
| Stage 2 plan (success)                                                  | 13 / 3.8m / 6.0m (`#631` `6.0m`; `COH #150` hit `90.1s` stall & retried inside `5.6m`)                                          | working            |
| Stage 2 plan (failed `90s` stall)                                       | 2 / 6.2m / 7.8m (`HAC #630` a1 `4.6m` + `34s` relaunch; `0767` `7.8m` after `touch_set:null` commit; **0384**)                  | churn (`0384`)     |
| Stage 3 execute (success)                                               | 13 / 18.1m / 31.7m (`COH` `5.4m–6.4m`; `HAC #626`–`#633`/`0747` `16.3m–22.4m`; `#631` `31.7m`)                                  | working            |
| Stage 4 review (approved run)                                           | 7 / 11.5m / 13.2m (`COH #150` `5.1m`, `#151` `5.2m`; `HAC #626`–`#630` `11.2m–13.2m`)                                           | working + CI       |
| Stage 4 review (halted / quota abort)                                   | 6 / 6.3m / 9.1m (`#149` `7.6m`, `#148` `9.1m` `intent-scope`; `#150` `5.9m`, `#151` `5.6m`, `#630` `6.6m`, `#631` `5.2m` `429`) | churn              |
| Review iteration (wall)                                                 | 14 / 6.4m / 12.8m (`#148` `6.6m`, `#149` `6.2m`, `#626`–`#629` `10.7m–12.8m`, `#150`/`#151` `4.8m–5.4m`, `#630` `6.1m`/`12.2m`) | working + CI       |
| Reviewer ensemble turn (Stage 4 inner)                                  | 14 / 6.2m / 12.6m (`3` sequential `agy` calls; `#631` i2 `12.6m`)                                                               | working            |
| Stage 4 CI registration wait                                            | 3 / 2.0s / 2.0s (`#150` `2s`, `#151` `1s`, `#630` `2s`; others already green)                                                   | waiting on CI      |
| Stage 5 calibrate (total; incl. CI waits)                               | 7 / 3.5m / 5.2m (`HAC` `2.9m–3.6m`, `COH #150` `3.9m`, `COH #151` `5.2m`; `0` overruns)                                         | work + CI          |
| Stage 5 final-head CI reg wait                                          | 6 / 17.5s / 18.0s                                                                                                               | waiting on CI      |
| Stage 5 final-head CI settle wait                                       | 7 / 2.2m / 4.3m (`HAC` `97.6s–131.0s`, med `130.3s`; `COH #150` `179.2s`, `COH #151` `260.5s`; **0403**, **0383**)              | waiting on CI      |
| Wrapper `verify`                                                        | 7 / 3.7s / 4.5s                                                                                                                 | working            |
| Auto `limit-wait` (429 quota reset sleep)                               | 4 / 21.3m / 21.8m (`#150` `21.8m`, `#151` `21.8m`, `#630` `20.8m`, `#631` `16.5m`)                                              | waiting on quota   |
| Idle gap (relaunch after halt/fail)                                     | 1 / 27.0s / 27.0s (`COH #148` `27.0s` after S1 schema fail; `#630` S2->resume `34.0s` included in `limit`/relaunch)             | idle               |
| PR open -> maintainer merge (`7` merged PRs)                            | 7 / 29.6m / 49.5m (`HAC #626`–`#629` `27.1m–29.6m`, `#630` `44.7m`, `COH #151` `48.0m`, `COH #150` `49.5m`)                     | waiting on a human |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn, merges | `NOT_MEASURED`                                                                                                                  | `NOT_MEASURED`     |

**Churn to reach both gates (`7` merged PRs: `HAC #626`–`#630`, `COH #150`–`#151`):**

- `70` commits total, **`49` (`70.0%`, up from `55.9%`)** bookkeeping/sync commits across **`18`** CI heads and
  **`168`** workflow runs (`166` passed, `0` failed, `2` cancelled on `HAC #630`).
- Halted/open PRs in window: `COH #148` (`5` commits / `4` bookkeeping, `2` heads, `16` passed runs), `COH #149` (`6`
  commits / `4` bookkeeping, `2` heads, `16` passed runs), and active `HAC #631` (`12` commits / `4` bookkeeping, `3`
  heads, `30` runs: `28` passed, `2` cancelled).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0149`, 150 rows; repeat rate 92.7%)

- **New rows (`2`):** `CF-0148` (`00:39:44Z`, `intent-scope`, `0608` s12 `COH #149`, `16.8m` halted) and `CF-0149`
  (`00:41:19Z`, `intent-scope`, `0530` `COH #148`, `~17.6m` halted). Together with `CF-0146` and `CF-0147`, **all `4`
  newest CF rows** are `intent-scope` repeats (`53/150` rows = `35.3%` of the ledger; `~72.9m` lost -> **0794**).
- **Unrecorded repeats observed in this window:**
  1. **Uncertified multi-PR sweeps (`CF-0003` / `0788` / `0791`):** Both `HAC #626`–`#629` and `#630` +
     `COH #150`–`#151` merged without new rows in `.agents/ledger/batch-readiness.jsonl`.
  2. **Stage 2 `90s` stall kills on `gemini-4-neon` (`0384`):** `HAC #630` a1 (`275.5s`), `COH #150` (`90.1s` retry),
     and `HAC 0767` (`466.4s` halt).
  3. **`post_merge_prune.py` refusing superseded open PR `#148` (`0792`):** Stranded `#148` and `#149`
     worktrees/branches.

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                  |
| -------- | -------- | ------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **0792** | new      | 11, 12 / harness    | `post_merge_prune.py` handles `--supersedes` / renamed `-v2` slugs and closes superseded open PRs (`#148`, `#149`) |
| **0793** | new      | 8, 12 / Stage 4     | Skip `chore(review)` push on `verdict=FAILED` quota aborts & reuse surviving approved reviewer verdicts on resume  |
| **0794** | new      | 11, 12 / harness    | `launch_readiness.py` checks Stage 1 `assumption_*` fields + `Proposed companions` & split-sibling symbol refs     |
| **0384** | extended | 8, 12 / Stage 2     | `3` `gemini-4-neon` Stage 2 `90s` stall kills (`HAC #630` a1 `275.5s`, `COH #150`, `HAC 0767` `466.4s` halt)       |
| **0791** | extended | 11, 12 / harness    | Both window sweeps bypassed `batch-readiness.jsonl`; `2` `combined-check-*` temp worktrees still leaked in HAC     |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@97201a6ed` still saturated at `pass_at_1 = 1.0 (35/35)` after `#150` + `#151`           |
| **0782** | extended | 10, 12 / audit      | `HAC tokens_median` `152,568.0` (`n=17/547 = 3.11%`); `COH` `92,017.0` (`n=9/109 = 8.26%`), coverage omitted       |
| **0775** | extended | 12 / harness        | `14/14` clean `intent-coverage`, `COH #148` `0.0s` Stage 1 `A3` schema abort, `CF-0146..0149` + sweep bypasses     |
| **0403** | extended | 12 / pipeline       | `49/70` (`70.0%`) bookkeeping/sync commits across `168` runs; `COH #150/#151` ran `24` runs & waited `179s–260s`   |
| **0383** | extended | 12 / Stage 5        | `7/7` Stage 5 runs `<= 5.2m` (`3.5m` med, `0` overruns), final-head CI settle `130.3s` HAC vs `179.2s–260.5s` COH  |
| **0412** | extended | 10 / flow logs      | `14/14` flows kept logs; `limit-wait` timed (`21.3m` med); S1 pre-dispatch, S3 split, pushes, per-reviewer missing |

_(Do-not-touch active/in-flight beans observed without editing `.beans/*.md`: `0443`, `0533`, `0701`, `0747`, `0767`;
completed in this window: `0534`, `0789`, `0379`, `0736`, `0786`, `0530`, `0608`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@83ccf7d5` (`7/7` workflows via `#630`) and
  `holon-coherence@97201a6e` (`6/6` workflows via `#150`).
- `14/14` active/completed flows kept UTC-stamped `todo/flow-*.log` (`100%`), `14/14` initial launches passed
  `intent-coverage`, `7/7` merged PRs cleared Stage 4 in `1` real review cycle with `0` failed CI runs, and `7/7` Stage
  5 runs finished within budget (`3.5m` med, `5.2m` max, `0` overruns).
- `limit-wait` (`988s–1308s`) automatically waited out the `01:16Z` `429` quota reset and resumed all `4` affected flows
  without manual intervention.
- `0` reverts; `0` `--skip-review`; `0` bare `except` or silent `pass`; `0` unpinned Actions/Docker `FROM`; `100.0%`
  return-typed in both targets; `0` test files `>900L` in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-06T21:38:10Z` | `holon-agentic-coder` | `82456afc6` | 0.816327 | 40 / 49        |
| `2026-12-06T21:38:10Z` | `holon-coherence`     | `12617509b` | 0.857143 | 30 / 35        |
| `2026-12-06T23:29:16Z` | `holon-agentic-coder` | `debd441fd` | 0.816327 | 40 / 49        |
| `2026-12-06T23:29:16Z` | `holon-coherence`     | `94e7b768d` | 0.857143 | 30 / 35        |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef28e3400` | 0.816327 | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | 1.0      | 35 / 35        |
| `2026-12-07T01:48:29Z` | `holon-agentic-coder` | `83ccf7d58` | 0.816327 | 40 / 49        |
| `2026-12-07T01:48:29Z` | `holon-coherence`     | `97201a6ed` | 1.0      | 35 / 35        |
