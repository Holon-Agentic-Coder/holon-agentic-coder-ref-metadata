# Holon Ecosystem Architecture & Source-Code Audit (2026-12-05T11:47:50Z)

**Trigger:** fifth-merge self-improvement audit; 8 coherence PRs merged since
[ecosystem-audit-report-2026-12-05T10-01-22Z.md](ecosystem-audit-report-2026-12-05T10-01-22Z.md): `#117`, `#118`,
`#119`–`#124` (`ad42272 -> 55c0576`). No HAC merge since `#596` (`9935ff189`); HAC `main` is still red pending PR #597
(bean 0727; #597 is OPEN, MERGEABLE, with `Workspace survival (ubuntu-latest)` failing at audit time). Not fixed here.\
**Method:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees (script-managed); HAC against the
latched baseline `todo/ecosystem-baseline-hac.json`. JSON: `todo/ecosystem-audit-report-2026-12-05T11-47-50Z-hac.json`,
`todo/ecosystem-audit-report-2026-12-05T11-47-50Z-coh.json`. Nesting hotspot from a separate AST pass in a throwaway
detached coherence worktree (removed). Flow timing from the 9 coherence `todo/flow-coh-*.log` files of this window and 8
HAC `todo/flow-hac-*.log` files active since 10:03Z; coordinator ledger rows CF-0116..CF-0127. The audit script's
unimported-module count now counts submodule imports (harness `b45ab70`, bean 0738), so coherence's earlier "2
unimported" was a false positive. Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Coherence is green and fast.** #117 restored `main` at 10:11Z (`f7dff01`, all jobs green). The 8 flows of this
  window each reached 3/3 APPROVED (0/0/0) at review iteration 1; median 5-stage wall time about 13 min. All completed
  jobs on the 6-PR sweep heads (`609bd03`..`55c0576`) are green; `Test - Unit` on `55c0576` was still running.
- **HAC lost about 4.3 h of agent time to its red `main`.** Five HAC flows (0478, 0702, 0715, 0717, 0723) were launched
  or resumed on red `main` between 10:05Z and 10:25Z. Each executor "fixed" the red test outside its touch set (236 min
  in total), was sent back to re-plan (19.6 min), then refused at Stage 3 admission on overlap with #597, and parked.
  `post-pr-merge` prints `HOLD LAUNCHES`, but nothing enforces it and it does not cover resumes: **bean 0740** (gate) +
  **0735** (engine side, extended).

---

## 1. Metrics (current vs previous report)

| Metric                               | `holon-agentic-coder@9935ff189` (unchanged head) | `holon-coherence@55c0576`                                       |
| ------------------------------------ | ------------------------------------------------ | --------------------------------------------------------------- |
| Non-test files / LOC                 | 479 / 67,165                                     | 100 / 13,594 (+7 / +223L, splits)                               |
| Test files / LOC / tests             | 513 / 133,459 / 6,136                            | 95 / 25,438 / 1,299 (+8 / +116L / +6)                           |
| Return-typed / typechecker           | 100.0% / mypy gated                              | 98.8% / mypy over src+tests, **no ignore baseline** (#121)      |
| Files >200 / >350 / >400 / >900      | 95 / 17 / 14 / 0                                 | 14 / **6** / **3** / 0 (was 15 / 7 / 5 / 0)                     |
| Max CC / max nesting / noqa          | 19 / 6 / 25                                      | 16 / 7 / 6 (=)                                                  |
| Shallow wrappers                     | 243 (5.9%)                                       | 53 (6.6%)                                                       |
| Budget overrides over/orphan/stale   | 0 / 1 / 6                                        | 0 / 0 / **5** (was 4; #119 left `translation.py` 11/442)        |
| Bare / broad except / silent pass    | 0 / 144 / 0                                      | 0 / 13 / **0** (was 1; #117)                                    |
| Docstrings / `# why:` / other prose  | 9 / 939 / 3                                      | 0 / 10 / 0                                                      |
| `sys.exit` / direct env reads        | 63 / 76                                          | 30 / 5                                                          |
| `unittest` imports / tests >900L     | 0 / 0                                            | **3** (was 5) / **0** (was 2; #118)                             |
| Import SCCs / top hub / unimported   | 1 / `flow` 177 / 0                               | 0 / `holon_coherence` 130 / **0** (was 2, false positive, 0738) |
| Unpinned Actions / Docker FROM       | 0 / 0                                            | 0 / 0                                                           |
| Pending fragments files/rows; chrono | 774 / 9,325; 0                                   | **189 / 1,777** (was 165 / 1,652); 16                           |
| Reverts / guardrail touches (w=50)   | 0 / 6                                            | 0 / 8                                                           |
| Touch-set precision / recall         | 0.944 / 0.892                                    | 0.991 / 0.989                                                   |
| EV error median / bug drag           | 13.49 / 23                                       | 0.59 / 0                                                        |
| Held-out pass@1                      | 0.952 (40/42)                                    | NOT_MEASURED (no entrypoint; 0745)                              |
| Duration median / tokens             | 925.7s / NOT_MEASURED                            | 273.9s (was 320.8s) / NOT_MEASURED (0748)                       |
| `main` CI                            | **red** (Integration, Unit, Stress; #597 open)   | green (#117), sweep Unit pending at audit time                  |

**Baseline latch (HAC):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files` 423 -> 774), same as the
previous report. Other NOT_MEASURED (both): tool-call failure rate, context compaction loss, test flakiness rate,
patch-to-verdict latency, tokens per verified merge.

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory) — what keeps each aspect below 9.5

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that moves it to 9.5                                                                                                                                                                                                   |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | 9.3 (+0.2)       | 0.2 | HAC: **0531** (last SCC `entrypoint.execution_workspace` + `flow`, `flow` fan-in 177). COH: **0527** (closed `ProviderName`, `KNOWN_PROVIDERS`; #123 AST guard landed).                                                     |
| 2   | Modularity & sizing           | 8.5 (=)          | 1.0 | 8.7 (+0.3)       | 0.8 | HAC: **0746** (17 files >350), **0713** (243 wrappers), **0537** (6 stale + 1 orphan). COH: **0719** (`agents.py` 451 in flight, `start.py` 428, `lifecycle.py` 396, `openai.py` 395, `gemini.py` 366), **0637** (5 stale). |
| 3   | Complexity & control flow     | 9.2 (=)          | 0.3 | 8.9 (=)          | 0.6 | HAC: **0747** (four CC 19, noqa 25). COH: **0741** (CC 16 `runner.execute_interactive_process`, nesting 7 `openai._extract_messages_system_texts`).                                                                         |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 8.6 (+0.2)       | 0.9 | HAC: **0223** (76 env reads), **0534** (63 `sys.exit`), **0533** (mypy baseline). COH: **0743** (98.8% typing, 30 `sys.exit`).                                                                                              |
| 5   | Self-documenting code         | 9.8 (=)          | —   | 8.9 (+0.1)       | 0.6 | HAC at bar. COH: **0608** (restore lost `# why:` reasons; only 10 today).                                                                                                                                                   |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 8.9 (+0.4)       | 0.6 | HAC: **0533** / **0223** (runtime env from `env_registry`). COH: **0527** (open provider registry seam; #123 forbids provider-name branching).                                                                              |
| 7   | Verification & determinism    | 9.2 (-0.1)       | 0.3 | 8.9 (+0.3)       | 0.6 | HAC: **0727** (#597), **0737** (test pollution), **0704**. COH: **0706** (3 unittest files left), flakiness NOT_MEASURED.                                                                                                   |
| 8   | Resilience & failure modes    | 9.5 (=)          | —   | 9.1 (+0.2)       | 0.4 | HAC at bar (broad 144 is the next lever). COH: **0744** (13 broad excepts, symbol-keyed ratchet).                                                                                                                           |
| 9   | Security & guardrails         | 9.5 (=)          | —   | 9.3 (=)          | 0.2 | HAC at bar. COH: **0742** (proxy container without `--cap-drop`, `no-new-privileges` or limits while it holds the CA key).                                                                                                  |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.9 (=)          | 1.6 | HAC: **0636** (774 pending), **0748** (tokens null on the Claude runner), **0412**. COH: **0620** (189 pending, 16 chrono violations), **0748**.                                                                            |
| 11  | Self-improvement efficacy     | 9.2 (=)          | 0.3 | 8.6 (+0.1)       | 0.9 | HAC: **0714** (EV error 13.49), **0715** (open-defect tasks, parked on #597). COH: **0745** (no held-out benchmark).                                                                                                        |
| 12  | Loop efficiency & economics   | 6.4 (-0.2)       | 3.1 | 8.6 (+1.0)       | 0.9 | HAC: **0740** + **0735** (236 min lost on red `main`), **0409**, **0414**, **0478**. COH: **0648** (#118 Stage 2 halt), **0748** (cost unmeasured).                                                                         |
|     | **Mean (12 aspects)**         | **8.79** (-0.03) |     | **8.81** (+0.23) |     | At or above 9.5: HAC Self-doc, Resilience, Security. Coherence: none (closest: Architecture, Security 0.2).                                                                                                                 |

Coherence overtook HAC on the mean for the first time, driven by Loop efficiency (8/8 first-pass) and the split/typing
work. HAC's numbers are frozen at `9935ff189`; its only movement is process cost while `main` stays red.

---

## 3. Per-step timing (flows since 10:03Z)

Minutes. COH: 9 flows (8 merged #117–#124, plus `coh-split-agents-command` in Stage 4). HAC: 5 flows parked on red
`main`, plus #597's fix flow.

| Step                                    | COH n / median / longest                                        | HAC                                                    | Class                    |
| --------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------ | ------------------------ |
| Stage 1 intent                          | 9 / 0.3 / 0.3                                                   | 0.3 each                                               | working                  |
| Stage 2 plan (ok)                       | 9 / 2.6 / 4.9                                                   | 3 / 3.0 / 3.5 (first plans)                            | working                  |
| Stage 2 plan (failed)                   | 1 run, 4.1 (#118 unittest allowlist outside scope, CF-0118)     | 0                                                      | churn (0648)             |
| Stage 3 execute (ok)                    | 9 / 3.3 / 6.7                                                   | #597 fix 13.5                                          | working                  |
| Stage 3 execute (discarded, red `main`) | 0                                                               | **5 runs, 236.0 total** (46.3, 49.2, 49.5, 37.3, 53.6) | churn (0740, 0735)       |
| Re-plan after out-of-set edit           | 0                                                               | 5 runs, 19.6 total                                     | churn                    |
| Stage 3 admission refusal -> park       | 0                                                               | 5 (overlap with #597 on `test_loop_modules.py`)        | waiting on another flow  |
| Stage 4 review                          | 8 / 3.5 / 4.2                                                   | —                                                      | working + CI wait        |
| Review iterations                       | 8 total, all 1; 8/8 first-pass, 0 findings                      | —                                                      |                          |
| CI wait settle (Stage 4)                | 16–65 s                                                         | —                                                      | waiting on CI            |
| Stage 5 calibrate                       | 7 / 1.8 / 2.9; #124 failed (merged mid-Stage 5, 3.4)            | —                                                      | working / churn (0716)   |
| Flow end to human merge                 | #117 ~1 min; #119–#123 11 to 28 min; #124 merged before Stage 5 | #597 open                                              | waiting on a human       |
| "Consensus: CHANGES_REQUESTED" at 3/3   | 6 of 8 flows (CI one check pending)                             | —                                                      | misleading output (0705) |
| Per-reviewer turn, resolver vs CI split | NOT_MEASURED                                                    | NOT_MEASURED                                           | 0412                     |

Churn count to reach both gates (pipeline pass + consensus pass): coherence 0 extra pipeline runs and 0 extra review
iterations across 8 flows. HAC: no flow reached either gate in this window; 255.6 min of agent time was spent and
parked.

---

## 4. Done well

- Coherence restored a red `main` in 11 min end to end (#117) and made the silent-pass allowance exact.
- Coherence removed its last mypy ignore baseline (#121), its two >900L test files (#118), 2 more unittest files (#120),
  split `translation.py` 440 -> 11L facade (#119), `lifecycle.py` 604 -> 396 (#122), the ab-test replay (#124), and
  added an AST guard against branching on provider-name strings (#123).
- Small, single-purpose intents keep working: 8/8 first-pass approvals with 0 findings, median Stage 4 3.5 min.
- Every flow kept a wrapper log (9/9 coherence, all HAC).

## 5. Could be better

- Launching and resuming flows on a red `main` (0740, 0735): the largest single waste this window.
- Splits stop at "below 400" while the rubric bar is 350 and the coherence default budget is 200, and each split leaves
  its own override stale (0719, 0637).
- Path-keyed whole-tree guards still surprise intents (CF-0118; 0648).
- Merge sweeps leave no record of the batch readiness verdict (0749).
- Tokens are still null after 0682 because flows run on the Claude runner (0748).
- #124 was merged 14 s into its Stage 5, so its calibration was refused on an unknown merged-head CI and never published
  (0716, repeat of #573/#578).

## 6. Remediation matrix

| Gap                                                       | Bean                                   |
| --------------------------------------------------------- | -------------------------------------- |
| Launch/resume on red `main` (5 flows, 256 min)            | **0740** (new, high), 0735 (extended)  |
| Coherence proxy container hardening                       | **0742** (new, high)                   |
| Coherence CC 16 / nesting 7                               | **0741** (new); 0709 likely resolved   |
| Coherence typing 98.8% / 30 `sys.exit`                    | **0743** (new)                         |
| Coherence 13 broad excepts                                | **0744** (new)                         |
| Coherence held-out benchmark                              | **0745** (new)                         |
| HAC 17 modules >350L                                      | **0746** (new)                         |
| HAC four CC 19 functions, 25 noqa                         | **0747** (new)                         |
| Tokens null on the Claude runner                          | **0748** (new)                         |
| Batch readiness verdict not recorded                      | **0749** (new, low)                    |
| "Consensus: CHANGES_REQUESTED" at 3/3 approved            | 0705 (extended)                        |
| Intent misses path-keyed guard allowlists                 | 0648 (extended)                        |
| Splits leave stale overrides (5 in coherence)             | 0637 (extended)                        |
| PR merged before Stage 5 calibration (#124)               | 0716 (extended)                        |
| HAC `main` red                                            | 0727 (#597, in progress; not touched)  |
| Remaining coherence splits, unittest files, provider seam | 0719, 0706, 0527 (post-merge updating) |
