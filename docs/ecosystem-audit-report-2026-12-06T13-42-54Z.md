# Holon Ecosystem Architecture & Source-Code Audit (2026-12-06T13-42-54Z)

**Trigger:** session-start self-improvement audit; 4 PRs merged since
[ecosystem-audit-report-2026-12-05T14-54-27Z.md](ecosystem-audit-report-2026-12-05T14-54-27Z.md): HAC `#608`
(`1f76813bc`), `#610` (`aac09d5f9`, merged `2026-12-05T15:11:29Z`) and coherence `#137` (`f5be0be`), `#138` (`62c5c14`,
merged `2026-12-05T15:12:17Z–15:13:06Z`), plus 4 open PRs (`HAC #609/#611/#612`, `COH #135`) and 4 pre-PR flows halted
at `2026-12-05T15:22Z–15:37Z`.\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-06T13-42-54Z.json`. Flow timing from the 12 `todo/flow-<slug>.log` files active
since `2026-12-05T14:54Z`; commits, workflow runs and PR times from GitHub; coordinator failure ledger rows
`CF-0142..CF-0144` (145 rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **HAC `main` (`aac09d5f9`) turned RED on scheduled runs today (`2026-12-06`):** while all 7 workflows passed at merge
  (`2026-12-05T15:11:31Z`), `Test - Unit` (`12:13:46Z`, `macos-latest` shard 1/2) and `Test - Stress` (`12:36:11Z`,
  `Workspace survival`) failed on
  `test_calibrate_full_stage5.py::test_json_output_is_one_document_with_the_stage5_outcome` (`rows_appended: 2 != 1`)
  because its hardcoded `2026-11-22T10:00:00+00:00` timestamp aged past `reconcile_records`'s 14-day TTL at
  `2026-12-06T10:00:00Z`. Already `in-progress` in Bean **0778**; **COH `main` (`62c5c14`)** is green.
- **Coherence Self-doc reaches `9.5` (5/12 aspects now at bar):** `#137` restored 7 `# why:` comments in
  `metrics_math.py` and `metrics/aggregation.py` (`why_comments` 30 -> 37) and `#138` allowed own-line `# why:` across
  Makefiles, Dockerfiles, shell scripts, and GitHub YAML. Coherence mean **9.10 -> 9.08** (loop score pulled down by
  `#135`).
- **HAC Verification regresses `tests.files_over_900` `0 -> 1`:** `#610` decomposed 3 CC-19 functions (`noqa` 25 -> 24,
  Complexity 9.2 -> 9.3), **but** grew `apps/sandbox-executor/tests/test_url_credential_redaction.py` from 869 to
  **911L** (`max_cc=20`) because `check_module_budgets.py` skips `tests/` (new Bean **0780**). HAC mean **8.87 ->
  8.83**.
- **Quota step-down & Prettier loop defects in live flows (`15:22Z–15:37Z`):**
  1. `review_failure.py:40` does not call `preflight_quota_scope.classify_quota_scope`, so `"org's monthly spend limit"`
     sets `account_wide=False`; `quota_step_down.py` and `run_holon_flow.py` stepped down `opus -> sonnet -> haiku` on
     the same exhausted `claude-agent` provider across 5 flows (new high Bean **0779**).
  2. `COH #135` burned **105.3 min across 17 Stage 4 iterations** on an unchanged diff
     (`Review mode: full (no reviewable change)`), minting `FIND-CI-001..017` for the same Prettier mismatch (`0770`)
     until Claude exhausted its spend limit (extended Beans **0497**, **0409**).

---

## 1. Metrics (current vs `2026-12-05T14-54-27Z`)

| Metric                               | `holon-agentic-coder@aac09d5f9`                  | `holon-coherence@62c5c14f3`              |
| ------------------------------------ | ------------------------------------------------ | ---------------------------------------- |
| Non-test files / LOC                 | 482 / 68,288 (+0 / +126)                         | 113 / 14,235 (+0 / +5)                   |
| Test files / LOC / tests             | 518 / 135,412 / 6,246 (+1 / +522 / +22)          | 103 / 27,102 / 1,407 (+0 / +51 / +5)     |
| Return-typed / typechecker           | 100.0% / mypy                                    | 98.8% / mypy (=)                         |
| Files >200 / >350 / >400 / >900      | **104** / 17 / **15** / 0 (was 102 / 17 / 14)    | 14 / 4 / 1 / 0 (=)                       |
| Max CC / max nesting / noqa          | 19 / 6 / **24** (`noqa` was 25; #610)            | 14 / 4 / 5 (=)                           |
| Shallow wrappers                     | **254 (6.0%)** (was 252, 6.0%)                   | 60 (7.0%) (=)                            |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                    | 0 / 0 / 5 (=)                            |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                                  | 0 / 5 / 0 (=)                            |
| Docstrings / `# why:` / other prose  | 9 / 950 / 3 (why +1)                             | 0 / **37** / 0 (was 30; #137)            |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                      | 30 / 5 (=)                               |
| `unittest` imports / tests >900L     | 0 / **1** (`test_url_credential_redaction` 911L) | 0 / 0 (=)                                |
| Import SCCs / top hub / unimported   | 1 / `flow` 157 / 0                               | 0 / `settings` 28 / 0                    |
| Unpinned Actions / Docker FROM       | 0 / 0                                            | 0 / 0                                    |
| Pending fragments files/rows; chrono | 813 / 9,702 (+6f / +58r); 0                      | 228 / 2,049 (+6f / +34r); 16             |
| Reverts / guardrail touches (w=50)   | 0 / 5                                            | 0 / 7                                    |
| Touch-set precision / recall         | 0.941 / 0.895                                    | 0.991 / 0.990                            |
| EV error median / bug drag           | 13.325 / 23                                      | **0.575** (was 0.59) / 0                 |
| Held-out pass@1                      | 0.816327 (40/49) (=)                             | 0.857143 (30/35) (=)                     |
| Duration median / tokens             | 917.2 s / NOT_MEASURED                           | **236.7 s** (was 240.7 s) / NOT_MEASURED |
| `main` CI                            | **red** (scheduled Dec 6 TTL test; 0778)         | green                                    |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: 3 src files / 784L, 0.0%
return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
423 -> 813, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Uninstrumented across both targets:
`tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`, `patch_to_verdict_latency_seconds`,
`tokens_per_verified_merge` (`0759`, `0748`, `0680`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                     |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ------------------------------------------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar.                                                            |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.0 (=)          | 0.5 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537** (1 orphan + 6 stale). COH: **0719**, **0776**.    |
| 3   | Complexity & control flow     | 9.3 (+0.1)       | 0.2 | **9.5** (=)      | —   | HAC: **0747** (only `scaffold.py::_update_gitignore` CC 19 left; `noqa` 24). COH at bar.                     |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 8.6 (=)          | 0.9 | HAC: **0223**, **0534**, **0533**. COH: **0743** (`#135` open, 98.8% typed, 30 `sys.exit`).                  |
| 5   | Self-documenting code         | 9.8 (=)          | —   | **9.5** (+0.1)   | —   | Both at bar (`#137` + `#138` lifted COH `# why:` 30 -> 37 with unified build/YAML gate).                     |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.1 (=)          | 0.4 | HAC: **0533** / **0223**, **0270**. COH: **0743**.                                                           |
| 7   | Verification & determinism    | 9.1 (-0.3)       | 0.4 | 9.3 (=)          | 0.2 | HAC: **0778** (red TTL test), **0780** (`test_url_credential_redaction` 911L), **0759**. COH: **0759**.      |
| 8   | Resilience & failure modes    | 9.3 (-0.2)       | 0.2 | **9.5** (=)      | —   | HAC: **0779** (`review_failure.py` misses `QuotaScope.PROVIDER`), **0625**. COH at bar.                      |
| 9   | Security & guardrails         | 9.5 (=)          | —   | **9.5** (=)      | —   | Both at bar.                                                                                                 |
| 10  | Observability & knowledge     | 8.0 (=)          | 1.5 | 7.7 (=)          | 1.8 | HAC: **0636** (813 pending), **0748**, **0412**, **0613**. COH: **0620** (228 pending, 16 chrono), **0748**. |
| 11  | Self-improvement efficacy     | 9.3 (=)          | 0.2 | 9.1 (=)          | 0.4 | HAC: **0714** (`#612` open). COH: **0762**, **0763**.                                                        |
| 12  | Loop efficiency & economics   | 7.1 (-0.1)       | 2.4 | 8.7 (-0.3)       | 0.8 | HAC: **0779**, **0775**, **0383**, **0403**, **0409**. COH: **0770**, **0497**, **0409**, **0775**.          |
|     | **Mean (12 aspects)**         | **8.83** (-0.04) |     | **9.08** (-0.02) |     | At or above 9.5: HAC Self-doc, Security; COH Architecture, Complexity, Self-doc (new), Resilience, Security. |

---

## 3. Per-step timing (`todo/flow-*.log`, active since `2026-12-05T14:54Z`)

Minutes; `count / median / longest`.

| Step                                              | Merged flows (2 HAC `#608,#610`; 2 COH `#137,#138`) | Open / halted flows (`#609,#611,#612,#135` + 4 pre-PR) | Class               |
| ------------------------------------------------- | --------------------------------------------------- | ------------------------------------------------------ | ------------------- |
| Pre-flight (wrapper start -> Pipeline start)      | 4 / 0.1 / 0.2                                       | 7 / 0.2 / 2.8 (`hac-cc16-18` 2.8m)                     | working             |
| Stage 1 intent                                    | 4 / 0.3 / 0.3                                       | 8 / 0.3 / 0.4                                          | working             |
| Stage 2 plan (first attempt)                      | 4 / 2.9 / 4.3                                       | 8 / 3.7 / 5.6                                          | working             |
| Stage 2 re-plan (touch-set expansion)             | 0                                                   | 1 / 4.7 / 4.7 (`#611` on `conftest.py`)                | churn (`0754`)      |
| Stage 3 execute (success)                         | 4 / 13.2 / 30.5 (HAC 22.3/30.5; COH 4.1/3.7)        | 4 / 19.2 / 33.0 (`#609,#611,#612,#135`)                | working             |
| Stage 3 execute (failed/quota/re-plan)            | 0                                                   | 5 / 3.9 / 31.6 (`#611` 31.6m; quota step-down retries) | churn (`0779`)      |
| Stage 4 review (whole stage)                      | 4 / 8.2 / 32.1 (HAC 10.2/32.1; COH 4.0/6.1)         | 4 / 31.4 / 105.3 (`#135` 105.3m, `#609` 43.1m, quota)  | work + churn        |
| Review iterations (count / first-pass)            | 5 / 3 of 4 (`#608` 2 iters)                         | 21 / 0 of 4 (`#135` 17 iters on unchanged head)        |                     |
| Review iteration                                  | 5 / 7.2 / 9.5                                       | 21 / 4.1 / 10.3                                        | work + churn        |
| Full re-review with no reviewable change          | 0                                                   | 16 (`#135` iters 2–17, 70.1m total)                    | churn (`0409/0497`) |
| CI wait inside Stage 4/5                          | 7 / 1.4 / 3.5 (11.2m total)                         | `NOT_MEASURED` inside failed Stage 4                   | waiting on CI       |
| Stage 5 calibrate (incl. CI wait)                 | 4 / 2.7 / 11.0 (`#608` 11.0m > 10m budget; `0383`)  | 0 (not reached)                                        | working + CI        |
| PR open -> maintainer merge                       | 4 / 11.6 / 47.1 (HAC 47.1/15.1; COH 7.4/8.1)        | —                                                      | waiting on a human  |
| Per-reviewer turn, resolver vs CI split, S3 split | `NOT_MEASURED`                                      | `NOT_MEASURED`                                         | `0412`              |

**Churn to reach both gates (4 merged PRs):** 45 commits total across 4 PRs, **18 bookkeeping/sync** (`40.0%`), 102
workflow runs (93 passed, 0 failed, 9 cancelled — all 9 cancellations on `#608`, 5 heads; `#610`, `#137`, `#138` had 0
failures and 0 cancellations). Across open PRs, `#135` has **20/26 bookkeeping/sync commits** across 13 CI heads (15
failed hygiene runs).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0144`, 145 rows)

3 new rows since `CF-0141` (`CF-0142..CF-0144`):

- `CF-0142` (`readiness-check`, `2026-12-05T14:55:50Z`): briefed Bean `0719` while open `COH #135` held
  `scripts/ci_timing_gate.py` — repeating `CF-0140` (already covered by high-priority Bean **0775**, slice 1 shipped).
- `CF-0143` (`readiness-check`, `15:10:46Z`) & `CF-0144` (`brief`, `15:13:28Z`): **2 immediate repeats within 3 min**
  launching coherence flows right after HAC merges `#605–#607` while `holon/agent-claude` still held commit `d2c8d6a`
  and host `holon` had moved to `a1223b3` (already added to Bean **0775**).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change                                                                                                |
| -------- | -------- | ------------------- | ----------------------------------------------------------------------------------------------------- |
| **0779** | new      | 8, 12 / engine+wrap | Use `classify_quota_scope` in `review_failure.py`; stop `run_holon_flow.py` step-down on provider cap |
| **0780** | new      | 7 / HAC tests       | Split `test_url_credential_redaction.py` (`911L`, CC 20) `<800L`; gate `tests/**/*.py` at `900L`      |
| 0497     | extended | 12 / Stage 4        | `COH #135` 17-iter `105.3m` `FIND-CI-001..017` loop on unchanged Prettier failure (`0770`)            |
| 0409     | extended | 12 / Stage 4        | `COH #135` 16 full re-reviews (`70.1m`) on `full (no reviewable change)`                              |
| 0383     | extended | 12 / Stage 5        | `HAC #608` Stage 5 `10.97m` overran 10m budget                                                        |
| 0403     | extended | 12 / pipeline       | 18/45 merged commits (`40.0%`) and 20/26 `#135` commits were bookkeeping/sync                         |
| 0412     | extended | 10 / flow logs      | `12/12` logs retained (`100%`); Stage 4 inner reviewer/resolver/CI & Stage 3 splits still missing     |

---

## 6. Examined and Found in Order

- `12/12` active flows wrote UTC-stamped `todo/flow-*.log` files (`0` missing logs).
- `HAC #610`, `COH #137`, `COH #138` each completed Stage 4 in **1 review iteration** with **0 failed** and **0
  cancelled** CI runs; `0` reverts in either repo; `0` `--skip-review` uses; `0` silent `pass` or bare `except` in
  either repo.
- `tests/test_knowledge.py` uses relative `time.gmtime()` for 14-day TTL checks (only `test_calibrate_full_stage5.py`,
  tracked in `0778`, carried a `2026-11-22` seed).
