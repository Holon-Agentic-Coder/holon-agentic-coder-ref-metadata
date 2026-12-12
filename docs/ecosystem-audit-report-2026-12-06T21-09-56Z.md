# Holon Ecosystem Architecture & Source-Code Audit (2026-12-06T21-09-56Z)

**Trigger:** fifth-merge self-improvement audit; 5 PRs merged since
[ecosystem-audit-report-2026-12-06T13-42-54Z.md](ecosystem-audit-report-2026-12-06T13-42-54Z.md): HAC `#613`
(`f0381695`, bean `0778`), COH `#135` (`39d62330`, bean `0743` slice 1), HAC `#611` (`19a515ee`, bean `0754` slice 1),
HAC `#612` (`d551403c`, bean `0714`), and HAC `#614` (`d617f4b0`, bean `0748`), plus `COH #139` closed (`CF-0145`) and 5
open PRs (`COH #140–#142`, `HAC #609`, `HAC #615`).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-06T21-09-56Z.json`. Flow timing from all `11` `todo/flow-<slug>.log` files active
since `2026-12-06T13:43Z`; commits, workflow runs, and PR times from GitHub; coordinator failure ledger rows
`CF-0001..CF-0145` (`146` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are GREEN:** `HAC #613` (`f0381695`, bean `0778`) replaced the hardcoded `2026-11-22` seed in
  `test_calibrate_full_stage5.py` with relative timestamps and restored green HAC `main` (`7/7` workflows green on
  `d617f4b0`, lifting HAC Verification `9.1 -> 9.3`). `COH main` (`39d62330`) is `6/6` green.
- **Coherence Clean Code jumps `8.6 -> 9.2` (+0.6):** `COH #135` (`0743` slice 1) moved return typing from `98.8%` to
  **`100.0%` (`865/865`)** with `test_return_annotation_ratchet.py`, cut `sys_exit_calls` from `30` to **`13`** via
  `CommandExit` + `test_sys_exit_ratchet.py`, and lifted Coherence mean **`9.08 -> 9.14`** (`+0.06`).
- **HAC `tests.files_over_900` regresses `1 -> 2`:** `HAC #614` (`0748`) grew
  `apps/sandbox-executor/tests/test_agent_runner.py` from `894L` to **`926L`** alongside
  `test_url_credential_redaction.py` (`911L`), reinforcing `0780` (gate `apps/*/tests/**/*.py` at `900L`). HAC mean
  **`8.83 -> 8.86`** (`+0.03`).
- **New engine defect exposed on `COH #135` (`0781`, high):** After maintainer Prettier fix `8f89d6d5` settled
  `COH #135` on `b441bb77`, `_clear_stale_ci_finding` (`carried_findings.py:173`) refused to clear `18` carried
  `FIND-CI-*` findings (`len != 1`), `resolve_carried_first` left all `18` `"applied"` dispositions with
  `commit_sha=None` because `outcome.pushed=False`, and `_evaluate_approved_exit` blocked a `3/3 APPROVED + green CI`
  consensus at iteration 18 (`5.8m`), forcing iteration 19 (`6.8m`) and iteration 20 (`2.8m`).
- **Recurring Stage 4/5 churn persists:**
  1. `0770` (`prettier@latest` vs Coherence CI `prettier@3.8.4` on `plans/`) halted **both** `COH #140` (`14.1m`) and
     `COH #141` (`9.6m`) at iteration 1 even after `style(plan)` ran.
  2. `0443` Slice 2 (resolver `fix(review)` -> `chore(review)` push batching) cancelled **`26` CI runs** across
     `HAC #611` (`9`) and `HAC #609` (`17`), while `HAC #615` Stage 5 overran its `10m` budget at `10.88m` (`7.43m`
     merged-head CI + `2.45m` final-head CI; `0383`).
  3. `tokens_median` first populated on HAC (`71654.5`), but from **`n=2/531`** Antigravity rows (`#613`, `#614`);
     `ecosystem_audit.py` drops `tokens_per_verified_merge` from `NOT_MEASURED` without showing coverage (`0782`).

---

## 1. Metrics (current vs `2026-12-06T13-42-54Z`)

| Metric                               | `holon-agentic-coder@d617f4b0d`                        | `holon-coherence@39d62330b`             |
| ------------------------------------ | ------------------------------------------------------ | --------------------------------------- |
| Non-test files / LOC                 | 485 / 68,785 (+3 / +497)                               | 114 / 14,244 (+1 / +9)                  |
| Test files / LOC / tests             | 522 / 136,348 / 6,312 (+4 / +936 / +66)                | 105 / 27,394 / 1,424 (+2 / +292 / +17)  |
| Return-typed / typechecker           | 100.0% / mypy (4,245/4,245)                            | **100.0%** / mypy (865/865, was 98.8%)  |
| Files >200 / >350 / >400 / >900      | 105 / 17 / 15 / 0 (>200 +1)                            | 14 / 4 / 1 / 0 (=)                      |
| Max CC / max nesting / noqa          | 19 / 6 / 24 (=)                                        | 14 / 4 / 5 (=)                          |
| Shallow wrappers                     | 254 (6.0%) (=)                                         | 60 (6.9%, was 7.0%)                     |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 12 -> 11)                        | 0 / 0 / 5 (=)                           |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                                        | 0 / 5 / 0 (=)                           |
| Docstrings / `# why:` / other prose  | 9 / 953 / 3 (why +3)                                   | 0 / 38 / 0 (why +1)                     |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                            | **13** / 5 (`sys.exit` was 30; #135)    |
| `unittest` imports / tests >900L     | 0 / **2** (`test_agent_runner` 926L, `redaction` 911L) | 0 / 0 (=)                               |
| Import SCCs / top hub / unimported   | 1 / `flow` 158 / 0                                     | 0 / `settings` 28 / 0                   |
| Unpinned Actions / Docker FROM       | 0 / 0                                                  | 0 / 0                                   |
| Pending fragments files/rows; chrono | 825 / 9,803 (+12f / +101r); 0                          | 231 / 2,263 (+3f / +214r); 16           |
| Reverts / guardrail touches (w=50)   | 0 / 5                                                  | 0 / 7                                   |
| Touch-set precision / recall         | 0.941 / 0.896 (was 0.895)                              | 0.991 / 0.990 (=)                       |
| EV error median / bug drag           | 13.325 / 23 (=; #612 applies to new plans)             | 0.59 / 0 (was 0.575)                    |
| Held-out pass@1                      | 0.816327 (40/49) (=)                                   | 0.857143 (30/35) (=)                    |
| Duration median / tokens             | 916.15 s / 71,654.5 (`n=2/531` Antigravity only; 0782) | 238.7 s / NOT_MEASURED                  |
| `main` CI                            | **green** (7/7 workflows on `d617f4b0`; #613)          | **green** (6/6 workflows on `39d62330`) |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
423 -> 825, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and `tokens_per_verified_merge` (`NOT_MEASURED` in Coherence; partial `n=2/531` in
HAC until post-`#614` Claude calibrations accumulate, `0782`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                                                            |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar.                                                                                                   |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.0 (=)          | 0.5 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537** (1 orphan + 6 stale). COH: **0719** (`#142` open), **0776** (`#141` open).               |
| 3   | Complexity & control flow     | 9.3 (=)          | 0.2 | **9.5** (=)      | —   | HAC: **0747** (`#615` open/approved). COH at bar.                                                                                                   |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 9.2 (+0.6)       | 0.3 | HAC: **0223**, **0534**, **0533**. COH: **0743** slice 2 (`commands/start.py` 2 `sys.exit` left; `#135` lifted typing to 100.0%).                   |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.5** (=)      | —   | Both at bar (`953` / `38` `# why:` comments).                                                                                                       |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.2 (+0.1)       | 0.3 | HAC: **0533** / **0223**, **0270**. COH: **0743** (`CommandExit` boundary added in `#135`).                                                         |
| 7   | Verification & determinism    | 9.3 (+0.2)       | 0.2 | 9.4 (+0.1)       | 0.1 | HAC: green `main` (`#613`), `base_ci_gate` (`#611`), minus **0780** (`files_over_900` 1->2), **0759**. COH: **0759**.                               |
| 8   | Resilience & failure modes    | 9.3 (=)          | 0.2 | **9.5** (=)      | —   | HAC: **0779** (provider quota scope), **0781** (new: carried-finding exit), **0625**. COH at bar.                                                   |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.5** (=)      | —   | Both at bar.                                                                                                                                        |
| 10  | Observability & knowledge     | 8.1 (+0.1)       | 1.4 | 7.7 (=)          | 1.8 | HAC: **0636** (825 pending), **0748** (`#614` merged; post-`#614` Claude data pending), **0782**, **0412**. COH: **0620** (231 pending, 16 chrono). |
| 11  | Self-improvement efficacy     | 9.4 (+0.1)       | 0.1 | 9.1 (=)          | 0.4 | HAC: `#612` (`0714`) shipped EV residual correction. COH: **0762**, **0763**.                                                                       |
| 12  | Loop efficiency & economics   | 7.1 (=)          | 2.4 | 8.6 (-0.1)       | 0.9 | HAC: **0779**, **0443**, **0383**, **0403**, **0775**. COH: **0770**, **0497**, **0409**, **0775**, **0781**.                                       |
|     | **Mean (12 aspects)**         | **8.86** (+0.03) |     | **9.14** (+0.06) |     | At or above 9.5: HAC Self-doc, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.                                              |

---

## 3. Per-step timing (`todo/flow-*.log`, active `2026-12-06T13:43Z–21:12Z`)

`11` flows tracked (`5` merged: `HAC #611–#614`, `COH #135`; `6` other: closed `COH #139` + open `COH #140–#142`,
`HAC #609`, `HAC #615`). Minutes; `count / median / longest`.

| Step                                                     | Merged PRs (`5`: `HAC #611–#614`, `COH #135`)               | Open / closed flows (`6`: `COH #139–#142`, `HAC #609,#615`)            | Class                 |
| -------------------------------------------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------- | --------------------- |
| Pre-flight (initial launch; overlap + base-ci + wt)      | 5 / 0.1 / 0.2                                               | 6 / 0.1 / 3.7 (`#141` `base-ci` 3.6m, `#615` 2.6m)                     | working + CI wait     |
| Pre-flight (resume)                                      | 5 / 0.0 / 0.0                                               | 6 / 0.0 / 0.0                                                          | working               |
| Stage 1 intent                                           | 5 / 0.3 / 0.4                                               | 6 / 0.3 / 0.4                                                          | working               |
| Stage 2 plan (first attempt)                             | 5 / 3.5 / 4.6                                               | 6 / 3.3 / 5.6                                                          | working               |
| Stage 2 re-plan (touch-set expansion)                    | 1 / 4.7 / 4.7 (`#611` on `conftest.py`)                     | 0                                                                      | churn (`CF-0141`)     |
| Stage 3 execute (success)                                | 5 / 15.9 / 21.5                                             | 6 / 7.1 / 33.0 (`#609` 33.0m, `#615` 26.2m)                            | working               |
| Stage 3 execute (failed: overlap / quota)                | 3 / 12.2 / 31.6 (`#611` 31.6m, `#614` 12.2m, `#612` 0.7m)   | 2 / 2.5 / 3.9 (`#139` 3.9m, `#615` 1.1m)                               | churn (`0779`)        |
| Stage 4 review (approved run)                            | 5 / 13.4 / 28.7                                             | 5 / 7.7 / 45.7 (`#609` 45.7m, `#615` 11.3m, `#142` 4.9m)               | working + CI          |
| Stage 4 review (halted / quota / Prettier / `0781`)      | 3 / 19.7 / 105.3 (`#135` 105.3m, `#611` 19.7m, `#612` 7.1m) | 4 / 11.8 / 43.1 (`#609` 43.1m, `#140` 14.1m, `#141` 9.6m, `#139` 8.3m) | churn (`0770`,`0779`) |
| Review iterations (total / first-pass clean)             | 26 / 2 of 5 (`#613`, `#614` 1 iter; `#135` 20 iters)        | 11 / 2 of 6 (`#142`, `#615` 1 iter; `#139` halted iter 1)              |                       |
| Review iteration (wall)                                  | 26 / 4.9 / 13.6                                             | 11 / 7.3 / 15.4                                                        | work + CI             |
| Reviewer ensemble turn (Stage 4 inner)                   | 26 / 4.2 / 13.5                                             | 11 / 5.7 / 11.7                                                        | working               |
| Resolver pass (incl. carried-finding pass)               | 28 / 2.9 / 21.6                                             | 12 / 3.0 / 20.6                                                        | working               |
| Full re-review with no reviewable change                 | 15 (`#135` iters 2–15, 19; ~65m)                            | 1 (`#141` iter 2, 5.8m)                                                | churn (`0409/0497`)   |
| Stage 4 CI registration wait                             | 20 / 1.0 s / 2.0 s                                          | 6 / 1.0 s / 2.0 s                                                      | waiting on CI         |
| Stage 4 settled CI wait (recorded)                       | 3 / 0.5 / 1.6                                               | 1 / 1.1 / 1.1                                                          | waiting on CI         |
| Stage 5 calibrate (total; incl. CI waits)                | 5 / 3.1 / 4.5                                               | 4 / 3.5 / 10.9 (`#615` 10.88m > 10m budget; `0383`)                    | work + CI             |
| Stage 5 final-head CI wait                               | 5 / 1.9 / 3.5 (10.4m total)                                 | 4 / 1.9 / 3.5 (8.4m total)                                             | waiting on CI         |
| Wrapper `verify`                                         | 5 / 0.1 / 0.1                                               | 4 / 0.1 / 0.1                                                          | working               |
| Quota step-down preflight retries (wrapper)              | 6 / 0.0 / 0.1                                               | 2 / 0.0 / 0.1                                                          | churn (`0779`)        |
| Idle gap (stop/quota/Prettier halt -> resume)            | 5 / 1736.5 / 1740.9 (8,103m total)                          | 6 / 1339.5 / 1738.2 (6,568m total)                                     | idle / parked         |
| PR open -> maintainer merge                              | 5 / 1773.9 / 1840.0 (last commit -> merge: med 16.3m)       | —                                                                      | waiting on a human    |
| Per-reviewer latency, S3 tool/model split, git push time | `NOT_MEASURED`                                              | `NOT_MEASURED`                                                         | `0412`                |

**Churn to reach both gates:**

- **5 merged PRs (`#611–#614`, `#135`):** `91` commits total, **`53` (`58.2%`)** Stage 4/5 bookkeeping/sync commits
  (`#135` had `27/33` = `81.8%`); **`350`** workflow runs across `40` CI heads (`307` passed, **`27` failed**, **`16`
  cancelled** — `9` cancelled on `#611` `e331ccc5` +66s after `beccaa89` ledger commit, `7` cancelled on `#612`).
- **6 open/closed flows (`#139–#142`, `#609`, `#615`):** `73` commits (`35` Stage 4/5 bookkeeping/sync = `47.9%`), `232`
  workflow runs (`193` passed, `20` failed, `17` cancelled — all on `#609` from `e1cbea08->8ab881b9` and
  `fb128bf9->d5a7105c`, `2` pending on `#609`; `#142` and `#615` had `0` failures and `0` cancellations).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0145`, 146 rows; repeat rate 92.5%)

- **`CF-0145`** (`intent-scope`, `2026-12-06T14:00:12Z`, Bean `0776` / `COH #139`): `intent-scope` repeat #49 (`33.6%`
  of all ledger rows) — intent pinned shallow-wrapper cap `<= 50` against a stale count (`60` at `50f52d0` vs actual
  `61` at `62c5c14`) and omitted `docs/methods/prompt_cache_optimization.md:35` referencing a deleted symbol (`6.0m`
  Stage 3 + `8.3m` Stage 4 wasted, PR closed).
- **`CF-0139` live repeats (2x):** `COH #140` (`14:05:31Z`, `14.1m`) and `COH #141` (`20:39:46Z`, `9.6m`) both halted at
  Stage 4 iteration 1 on `plans/.../P-*.md` failing `prettier@3.8.4` (`0770` + `0775` Slice 2 still unlanded).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area   | Change / Evidence                                                                                     |
| -------- | -------- | --------------- | ----------------------------------------------------------------------------------------------------- |
| **0781** | new      | 8, 12 / Stage 4 | Clear multi-CI carried `FIND-CI-*` when green; don't block 3/3 approved exit on clean-tree `applied`  |
| **0782** | new      | 10, 12 / audit  | Emit `tokens_measured_count` / `total` in `measure_agent_loop.py`; guard partial `2/531` medians      |
| **0770** | extended | 12 / Stage 3-4  | Bumped to `high`: recurred on `COH #140` (`14.1m`) & `COH #141` (`9.6m`) even after `style(plan)`     |
| 0443     | extended | 12 / Stage 4    | Slice 2 unlanded: `26` self-inflicted cancellations (`#611` 9, `#609` 17) on `fix->chore` double push |
| 0497     | extended | 12 / Stage 4    | `COH #140`/`#141` halted on `0770` `plans/` mismatch; `COH #135` closed 20-iter loop                  |
| 0409     | extended | 12 / Stage 4    | `COH #135` iter 19 (`6.8m`) & `COH #141` iter 2 (`5.8m`) ran `full (no reviewable change)`            |
| 0383     | extended | 12 / Stage 5    | `HAC #615` (`0747 s2`) Stage 5 ran `10.88m` (>10m budget): `7.43m` merged-head + `2.45m` final-head   |
| 0403     | extended | 12 / pipeline   | `53/91` (`58.2%`) commits on the 5 merged PRs were Stage 4/5 bookkeeping/sync across `350` CI runs    |
| 0412     | extended | 10 / flow logs  | `11/11` logs kept (`100%`); Stage 3 tool/model split, git pushes, per-reviewer turns still missing    |

_(Active do-not-touch beans observed and reported to coordinator without editing `.beans/*.md`: `0780` needs
`test_agent_runner.py` `926L` added from `#614`; `0779`, `0743`, `0754`, `0747`, `0776`, `0608`, `0719`.)_

---

## 6. Examined and Found in Order

- `11/11` flows kept UTC-stamped `todo/flow-*.log` files (`0` missing logs).
- `HAC #613`, `HAC #614`, `COH #142`, and `HAC #615` each passed Stage 4 in **1 review iteration** with **0 failed** CI
  runs (`#613`, `#614`, `#142` also had **0 cancelled** runs; `COH #142` completed end-to-end in `17.3 min`).
- Both `main` branches (`HAC d617f4b0`, `COH 39d62330`) are **100% green** (`0` reverts, `0` `--skip-review`, `0` bare
  `except` or silent `pass`, `0` unpinned Actions/Docker `FROM`).

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-06T13:42:54Z` | `holon-agentic-coder` | `aac09d5f9` | 0.816327 | 40 / 49        |
| `2026-12-06T13:42:54Z` | `holon-coherence`     | `62c5c14f3` | 0.857143 | 30 / 35        |
| `2026-12-06T21:09:56Z` | `holon-agentic-coder` | `d617f4b0d` | 0.816327 | 40 / 49        |
| `2026-12-06T21:09:56Z` | `holon-coherence`     | `39d62330b` | 0.857143 | 30 / 35        |
