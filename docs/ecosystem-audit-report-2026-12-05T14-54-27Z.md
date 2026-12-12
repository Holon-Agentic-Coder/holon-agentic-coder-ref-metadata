# Holon Ecosystem Architecture & Source-Code Audit (2026-12-05T14:54:27Z)

**Trigger:** fifth-merge self-improvement audit; 15 PRs merged since
[ecosystem-audit-report-2026-12-05T12-35-30Z.md](ecosystem-audit-report-2026-12-05T12-35-30Z.md): HAC #599-#607
(`125d87621`..`a1223b390`, merged 14:38:55Z-14:41:10Z) and coherence #130-#134, #136 (`d41cd07`..`50f52d0`, merged
14:43:43Z-14:44:38Z).\
**Method:** `ecosystem_audit.py --ref origin/main` in script-managed throwaway detached worktrees (never `apps/*/main`),
HAC against the latched baseline `todo/ecosystem-baseline-hac.json`. JSON:
`todo/ecosystem-audit-report-2026-12-05T14-54-27Z-hac.json`,
`todo/ecosystem-audit-report-2026-12-05T14-54-27Z-coh.json`. Flow timing from the 15 `todo/flow-<slug>.log` files of the
merged PRs; commits, workflow runs and PR times from GitHub; coordinator ledger rows CF-0130..CF-0141; the coherence
post-merge transcript for the todo/ sweep. Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are green** on every workflow: HAC `a1223b390` (Unit, Integration, Hygiene, Make, Docker Build,
  Stress, Push on main) and coherence `50f52d0` (Unit, Integration, Hygiene, Make, Docker Build, Promote Pending
  Ledger).
- **Zero failed CI runs across all 15 PRs**, and coherence reached consensus at the first review iteration in 6 of 6
  flows (2 of 5 last window).
- **Coherence mean 8.93 -> 9.10**; it now meets 9.5 on Architecture and Complexity as well as Resilience and Security.
  **HAC mean 8.84 -> 8.87**: process gains (no halts, 0 CI failures) offset slightly by file-count and wrapper growth.
- **Held-out pass@1 is now measured in both repositories**: coherence 30/35 = 0.857 (new, #132); HAC 40/49 = 0.816 (was
  40/42) because #606 added 7 open-defect tasks on purpose, so the benchmark is no longer saturated.
- **Largest remaining waste is coordination, not code:** the 9 HAC flows carried 241 min of failed Stage 3 runs from the
  main-red parking of the previous window, and today's 9 new coordinator-ledger rows (CF-0133..CF-0141) are all
  pre-launch mistakes a script could catch (new bean **0775**).

---

## 1. Metrics (current vs previous report)

| Metric                               | `holon-agentic-coder@a1223b390`              | `holon-coherence@50f52d0`                   |
| ------------------------------------ | -------------------------------------------- | ------------------------------------------- |
| Non-test files / LOC                 | 482 / 68,162 (+3 / +996)                     | 113 / 14,230 (+10 / +571)                   |
| Test files / LOC / tests             | 517 / 134,890 / 6,224 (+4 / +1,432 / +88)    | 103 / 27,051 / 1,402 (+3 / +489 / +37)      |
| Return-typed / typechecker           | 100.0% / mypy                                | 98.8% / mypy (=)                            |
| Files >200 / >350 / >400 / >900      | **102** / 17 / 14 / 0 (was 95 / 17 / 14 / 0) | 14 / **4** / **1** / 0 (was 14 / 5 / 2 / 0) |
| Max CC / max nesting / noqa          | 19 / 6 / 25 (=)                              | 14 / **4** / 5 (nesting was 5; #131)        |
| Shallow wrappers                     | **252 (6.0%)** (was 244, 5.9%)               | **60 (7.0%)** (was 53, 6.5%)                |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                | 0 / 0 / 5 (=)                               |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                              | 0 / 5 / 0 (=)                               |
| Docstrings / `# why:` / other prose  | 9 / 949 / 3 (why +10)                        | 0 / **30** / 0 (was 14; #133, #136)         |
| `sys.exit` / direct env reads        | 63 / 76 (=)                                  | 30 / 5 (=)                                  |
| `unittest` imports / tests >900L     | 0 / 0                                        | 0 / 0                                       |
| Import SCCs / top hub / unimported   | 1 / `flow` 156 / 0 (see note)                | 0 / `settings` 28 / 0 (root 136 gone; #134) |
| Unpinned Actions / Docker FROM       | 0 / 0                                        | 0 / 0                                       |
| Pending fragments files/rows; chrono | 807 / 9,644 (+27); 0                         | 222 / 2,015 (+18); 16                       |
| Reverts / guardrail touches (w=50)   | 0 / 5                                        | 0 / 7                                       |
| Touch-set precision / recall         | 0.941 / 0.894                                | 0.991 / 0.990                               |
| EV error median / bug drag           | 13.33 / 23                                   | 0.59 / 0                                    |
| Held-out pass@1                      | **0.816 (40/49)**, was 0.952 (40/42)         | **0.857 (30/35)**, was NOT_MEASURED         |
| Duration median / tokens             | 916.2 s / NOT_MEASURED                       | **240.7 s** (was 287.2 s) / NOT_MEASURED    |
| `main` CI                            | green                                        | green                                       |

**Note on hub fan-in:** the drop of the HAC `flow` hub (reported 378 in the previous JSON) and of the coherence root
package is partly a measurement change: dfe010a (bean 0768) made fan-in count direct imports only. The coherence change
is also real: #134 made `holon_coherence/__init__.py` import-light (PEP 562), so no module pulls seven subsystems
through the root.

**Baseline latch (HAC):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files` 423 -> 807, still waiting on
`HOLON_LEDGER_BOT_TOKEN`). NOT_MEASURED in both: tool-call failure rate, context compaction loss, test flakiness rate,
patch-to-verdict latency, tokens per verified merge (beans 0759, 0748, 0680).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and the bean that closes it

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that moves it to 9.5                                                                                                                                                    |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | **9.5** (+0.2)   | —   | HAC: **0531** (last SCC `entrypoint.execution_workspace` <-> `flow`, 15 modules). COH at bar (0758 delivered by #134).                                                       |
| 2   | Modularity & sizing           | 8.4 (-0.1)       | 1.1 | 9.0 (+0.1)       | 0.5 | HAC: **0746** (17 files >350), **0713** (252 wrappers), **0537** (6 stale + 1 orphan). COH: **0719** (`ci_timing_gate.py` 486 + 3 more >350), **0776** (new), **0637**.      |
| 3   | Complexity & control flow     | 9.2 (=)          | 0.3 | **9.5** (+0.2)   | —   | HAC: **0747** (four CC 19; PR #610 open), 25 noqa. COH at bar (CC 14, nesting 4; 0741 delivered by #131).                                                                    |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 8.6 (=)          | 0.9 | HAC: **0223** (76 env reads), **0534** (63 `sys.exit`), **0533**. COH: **0743** (98.8% typing, 30 `sys.exit`; PR #135 blocked on Prettier version, **0770**).                |
| 5   | Self-documenting code         | 9.8 (=)          | —   | 9.4 (+0.4)       | 0.1 | HAC at bar. COH: **0608** (further restore batches after #136).                                                                                                              |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 9.1 (+0.2)       | 0.4 | HAC: **0533** / **0223** (runtime env from `env_registry`), **0270** (runner models discovered, not tabled). COH: subsystems now load independently (#134); next lever 0743. |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | 9.3 (=)          | 0.2 | Both: **0759** (flake rate and patch-to-verdict latency NOT_MEASURED). HAC: **0704**.                                                                                        |
| 8   | Resilience & failure modes    | 9.5 (=)          | —   | 9.5 (=)          | —   | Both at bar (#603 serial rerun of flaky failures, #604 skips unknown-model rungs, #607 teardown retry).                                                                      |
| 9   | Security & guardrails         | 9.5 (=)          | —   | 9.5 (=)          | —   | Both at bar (#601 caps role containers at `--memory=12g`).                                                                                                                   |
| 10  | Observability & knowledge     | 8.0 (-0.1)       | 1.5 | 7.7 (-0.1)       | 1.8 | HAC: **0636** (807 pending), **0748** (tokens null), **0412**, **0613**. COH: **0620** (222 pending, 16 chrono), **0748**. Pending beans wait on the maintainer token.       |
| 11  | Self-improvement efficacy     | 9.3 (+0.1)       | 0.2 | 9.1 (+0.5)       | 0.4 | HAC: **0714** (EV error 13.3; PR #592 open). COH: **0762** (4 failing redaction tasks), **0763** (1 failing tool_calls task).                                                |
| 12  | Loop efficiency & economics   | 7.2 (+0.4)       | 2.3 | 9.0 (+0.5)       | 0.5 | HAC: **0775** (new), **0409**, **0403**, **0414**, **0497**. COH: **0775** (2 plan-scope refusals), **0403**, **0770** (#135 loop).                                          |
|     | **Mean (12 aspects)**         | **8.87** (+0.03) |     | **9.10** (+0.17) |     | At or above 9.5: HAC Self-doc, Resilience, Security; coherence Architecture, Complexity (new), Resilience, Security.                                                         |

### What moved and why

- **COH Architecture 9.3 -> 9.5:** #134 replaced the eager root `__init__` (seven subsystems, fan-in 136) with a lazy
  PEP 562 root; 0 SCCs; top hub is now `settings` (28).
- **COH Complexity 9.3 -> 9.5:** #131 flattened `is_flow_passive` and emptied the nesting allowance; max nesting 5 -> 4,
  max CC 14.
- **COH Self-doc 9.0 -> 9.4:** #133 merged the two self-doc gates into one that allows `# why:`; #136 restored lost
  reasons in six source files (`# why:` 14 -> 30, 0 docstrings, 0 prose).
- **COH Self-improvement 8.6 -> 9.1:** #132 added `holon_coherence.benchmark` (35 tasks, 5 open-defect tasks failing),
  so pass@1 is measured for the first time; EV error stays 0.59.
- **COH Loop 8.5 -> 9.0:** 6/6 first-pass approvals, 0 CI failures, median 5-stage wall 13.8 min (was 18.4), duration
  median 287 -> 241 s. Held back by 2 plan-scope refusals (6.4 min, CF-0130, CF-0136) and #135 looping on a Prettier
  version mismatch (CF-0139, 0770).
- **COH Modularity 8.9 -> 9.0, Extensibility 8.9 -> 9.1:** #130 split `start.py` (>350 5 -> 4, >400 2 -> 1); wrappers
  grew 53 -> 60 (new bean 0776). Lazy root lets subsystems load and be replaced independently.
- **HAC Loop 6.8 -> 7.2:** no halts and 0 CI failures in 9 flows; 5/9 first-pass approvals; resumed flows re-adopted
  their plans in seconds after #597. Only 2 churn iterations (6.5 min, both full re-reviews after a resolver rejected
  every finding; 0409). Still costly: the main-red parking of the previous window left 241 min of failed Stage 3 runs on
  these same flows (counted last window), and 16 of 25 pipeline heads were bookkeeping-only (0403).
- **HAC Self-improvement 9.2 -> 9.3:** #606 grew the held-out benchmark to 49 tasks with 7 open-defect tasks (0715), so
  pass@1 (0.816) can now show a gain.
- **HAC Modularity 8.5 -> 8.4:** files over 200 lines 95 -> 102 and wrappers 244 -> 252 from the nine feature PRs; files
  over 350 unchanged (17).
- **Observability -0.1 in both:** pending fragments grew (HAC +27, COH +18) with promotion still unconfigured.
- **Unchanged:** HAC Architecture, Complexity, Clean code, Self-doc, Extensibility, Verification, Resilience, Security;
  coherence Clean code, Verification, Resilience, Security.

---

## 3. Per-step timing (flows of the 15 merged PRs)

Minutes; n / median / longest. Successful runs, all attempts in the logs.

| Step                                       | HAC (9 flows)                                   | COH (6 flows)               | Class               |
| ------------------------------------------ | ----------------------------------------------- | --------------------------- | ------------------- |
| Stage 1 intent                             | 11 / 0.3 / 0.8                                  | 6 / 0.3 / 0.3               | working             |
| Stage 2 plan (incl. re-adoptions ~0.2)     | 21 / 3.1 / 8.1                                  | 6 / 2.2 / 2.9               | working             |
| Stage 2 plan refused (scope guard)         | 0                                               | 3 / 2.9 / 3.4 (6.4 total)   | churn (0775, 0463)  |
| Stage 3 execute (success)                  | 9 / 14.0 / 22.6                                 | 6 / 4.0 / 7.1               | working             |
| Stage 3 execute (failed attempts)          | 14 / 0.7 / 53.6 (241.2 total, main-red parking) | 0                           | churn (previous)    |
| Stage 4 review (whole stage)               | 9 / 11.3 / 38.4                                 | 6 / 3.5 / 4.1               | working + CI wait   |
| Review iterations (count / first-pass)     | 14 / 5 of 9                                     | 6 / 6 of 6                  |                     |
| Review iteration                           | 14 / 6.5 / 10.2                                 | 6 / 3.1 / 3.7               | working             |
| Full re-review with no reviewable change   | 2 (#603 3.2, #606 3.3)                          | 0                           | churn (0409)        |
| CI wait inside Stage 4/5                   | 16 / 1.6 / 4.3 (27.4 total)                     | 9 / 1.1 / 1.4 (8.1 total)   | waiting on CI       |
| Stage 5 calibrate (incl. 2nd CI wait)      | 9 / 2.7 / 3.3                                   | 6 / 1.9 / 2.2               | working + CI (0383) |
| Clean single-run wall time (pre-flight..5) | #601 34.8, #607 26.2                            | median 13.8 (11.4-18.3)     |                     |
| PR open -> maintainer merge                | 39-109 (batch merge 14:38-14:41Z)               | 61-126 (batch 14:43-14:44Z) | waiting on a human  |
| Per-reviewer turn, resolver vs CI split    | NOT_MEASURED                                    | NOT_MEASURED                | 0412                |

**Churn to reach both gates:** pipeline heads HAC 25 (16 bookkeeping or main-merge) and COH 12 (6 calibration heads), 0
failed runs (0403). Review: HAC 2 of 14 iterations were churn (6.5 min), COH 0 of 6. The flow logs print "Non-defect
churn: 0" for both churn iterations (0613).

---

## 4. Specific checks requested by the coordinator

1. **`main_ci_check` "no BATCH READY verdict" warning:** confirmed false positive for coherence. `batch_ledger.covers()`
   accepts only `verdict: ready` rows; the only row (0d29a4e) lists #130-#136 as `not-ready` because of #135, although
   its summary records the combined check green for exactly the merged subset. For HAC the warning is real but unnamed:
   #606 is in no recorded batch (the READY row at 14:16:34Z covers #599-#605, #607). Bean **0774**.
2. **Coherence post-merge prune removed HAC intent files (0697/0702/0715/0717):** not a guard bug. The prune ran
   14:51:31Z-14:52:40Z; the HAC post-merge agent had set all four beans to `completed` on disk at 14:48:55Z-14:48:57Z
   (uncommitted; HEAD still says `in-progress`), and their PRs merged 14:39:53Z-14:40:37Z. `_todo_protection` keys
   intent files on open bean ids read from disk, so the files were correctly unprotected. No bean.
3. **CF-0133..CF-0141 as a launch-readiness script:** 8 of the 9 rows map to a mechanical check (overlap with flow
   worktrees, parked checkpoints and open PRs; maintainer-only acceptance; plan branch adopted on resume; I-branch scope
   vs JSON scope; pinned Prettier on flow artifacts; advisories for `__init__` hygiene tests, lazy-export regeneration
   and checkout-cwd tests). Only "does this test exercise a changed function" stays judgement. Bean **0775** (high: the
   ledger's repeat rate is 92.3%, intent-scope 48 rows, brief 32).

---

## 5. Remediation matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area        | Change                                                                                          |
| -------- | -------- | -------------------- | ----------------------------------------------------------------------------------------------- |
| **0775** | new      | 12 / harness, flow   | One launch-readiness script replaces 8 prose CF rules; folds 0628, 0545, 0648, 0655, 0490, 0685 |
| **0774** | new      | harness / post-merge | Batch ledger: record green subset as READY; warning names uncovered PRs                         |
| **0776** | new      | 2 / coherence        | Shallow-wrapper ratchet for coherence; audit JSON lists each wrapper                            |
| 0409     | extended | 12 / Stage 4         | #603, #606: full re-review after an all-rejected resolver pass (6.5 min)                        |
| 0613     | extended | 10 / flow logs       | Churn counter prints 0 for rejected-finding re-reviews                                          |
| 0403     | extended | 12 / pipeline        | 22 of 37 heads bookkeeping-only across 15 PRs                                                   |
| 0762     | extended | 11 / coherence       | 4 of 5 failing held-out tasks are its redaction defects                                         |
| 0763     | extended | 11 / coherence       | 1 failing held-out task (`merge_roles_keeps_tool_calls`)                                        |

---

## 6. Done well / examined and found in order

- 0 CI failures in 15 PRs; both `main` green; all 15 PRs merged in two batches after recorded readiness verdicts.
- Coherence flows are small, single-concern and fast (median 13.8 min end to end, first-pass approvals 6/6).
- Resumes after the #597 main-red fix re-adopted existing plans in 0.2-0.3 min, with no re-plan (CF-0134/0135 rules
  applied).
- Scoped re-reviews worked as designed: #599 (delta 3 lines), #604 (25), #606 (1) each approved in one scoped iteration.
- Coordinator ledger: 9 new rows this window, all with preventive rules; repeats flagged above (0775).
