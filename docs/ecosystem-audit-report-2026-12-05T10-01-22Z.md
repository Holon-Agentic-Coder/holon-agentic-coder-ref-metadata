# Holon Ecosystem Architecture & Source-Code Audit (2026-12-05T10:01:22Z)

**Trigger:** fifth-merge self-improvement audit; 30 target PRs merged since
[ecosystem-audit-report-2026-12-04T05-24-59Z.md](ecosystem-audit-report-2026-12-04T05-24-59Z.md): HAC `#568`, `#571`,
`#577`–`#591`, `#593`–`#596` (`6e62edc5e -> 9935ff189`); coherence `#108`–`#116` (`74d5864 -> ad42272`). Scope frozen at
those heads; PRs merged later count toward the next audit.\
**Method:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees (script-managed), HAC compared with
the latched baseline `todo/ecosystem-baseline-hac.json`; JSON snapshots
`todo/ecosystem-audit-report-2026-12-05T10-01-22Z-hac.json` and
`todo/ecosystem-audit-report-2026-12-05T09-55-08Z-coh.json`. Flow timing from 27 `todo/flow-*.log` files (all 27 flow
PRs kept a log; `#578` is the calibration PR of `#573`), PR create/merge times, and 136 coherence PR workflow runs plus
the push-to-`main` runs after the merge sweep. Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline: the merge sweep turned both `main` branches red

The maintainer merged all 30 PRs in one sweep (2026-12-05T09:53Z–10:00Z) after a median **26.7 h** wait (longest 32.9
h). Every PR was green on its own base; none was re-tested on the combined state.

| Repo      | Broken from      | Failing check                                                                                                                        | Cause                                                                                                                                                | Bean                |
| --------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| coherence | `5f19bae` (#115) | `Test - Unit`: `test_broad_except_ratchet.py::test_no_silent_except_pass_outside_allowance`                                          | #111 moved `hostname_addresses()` (with `except OSError: pass`) into new `host_addresses.py`; #115 pinned `SILENT_PASS_ALLOWANCE` to `host_local.py` | **0724** (critical) |
| HAC       | `1808a58` (#581) | `Test - Integration`: `ModuleNotFoundError: sandbox_executor.flow.lazy_exports_review` in `tests/flow/review/test_loop_modules.py:8` | #579 deleted the module (derived map); #581 added a test importing it                                                                                | **0727** (critical) |

Both are semantic conflicts with disjoint touch sets: one PR moves or deletes a file, the other adds a whole-tree or
import-level guard keyed by its old path. Stage 3 admission cannot see them, and `post-pr-merge` does not read `main`
CI. Systemic fixes: **0725** (combined pre-merge check / guard-aware admission) and **0726** (post-merge verifies `main`
CI and bisects a sweep).

---

## 1. Metrics (current vs previous report)

| Metric                               | `holon-agentic-coder@9935ff189`                    | `holon-coherence@ad42272`                                                  |
| ------------------------------------ | -------------------------------------------------- | -------------------------------------------------------------------------- |
| Non-test files / LOC                 | 479 / 67,165 (+17 / +915L)                         | 93 / 13,371 (+10 / +231L)                                                  |
| Test files / LOC / tests             | 513 / 133,459 / 6,136 (+20 / +3,648L / +198)       | 87 / 25,322 / 1,293 (+8 / +1,240L / +54)                                   |
| Return-typed / typechecker           | 100.0% / mypy gated                                | 98.7% / mypy now covers tests (#113)                                       |
| Files >200 / >350 / >400 / >900      | 95 / 17 / 14 / **0** (was 94 / 18 / 15 / 2)        | 15 / **7** / **5** / 0 (was 16 / 10 / 7 / 0)                               |
| Max CC / max nesting / noqa          | 19 / 6 / 25 (=)                                    | **16** (was 24) / 7 / **6** (was 11)                                       |
| Shallow wrappers                     | **243 (5.9%)** (was 260, 6.5%)                     | 53 (6.6%)                                                                  |
| Budget overrides over/orphan/stale   | 0 / 1 / **6** (was 5; #581 left `loop.py` 164/950) | 0 / 0 / **4** (was 3; #111 left `evaluation.py` 36/644)                    |
| Bare / broad except / silent pass    | 0 / 144 / 0                                        | 0 / **13** / **1** (was 26 / 5)                                            |
| Docstrings / `# why:` / other prose  | **9 / 939 / 3** (was 286 / 754 / 43)               | 0 / 10 / 0 (was 0 / 0 / 0)                                                 |
| `sys.exit` / direct env reads        | **63 / 76** (was 74 / 91)                          | 30 / 5 (was 37 / 5)                                                        |
| `unittest` imports / tests >900L     | 0 / 0                                              | **5** (was 27) / 2                                                         |
| Import SCCs / top hub / unimported   | **1** (was 3) / `flow` 177 / 0                     | **0** (was 1) / `settings` 26 / 2 (`proxy.normalise`, `proxy.translation`) |
| Unpinned Actions / Docker FROM       | 0 / **0** (was 2; #589)                            | **0** (was 29; #108) / 0                                                   |
| Pending fragments files/rows; chrono | 774 / 9,325 (was 714 / 8,609); 0                   | 165 / 1,652 (was 138); 16                                                  |
| Reverts / guardrail touches (w=50)   | 0 / 6                                              | 0 / 9                                                                      |
| Touch-set precision / recall         | 0.944 / 0.892                                      | 0.990 / 0.987                                                              |
| EV error median / bug drag           | 13.49 / 23                                         | 0.59 / 0                                                                   |
| Held-out pass@1                      | **0.952 (40/42)**, no longer saturated (#594)      | NOT_MEASURED (no entrypoint)                                               |
| Duration median / tokens             | 925.7s / NOT_MEASURED                              | 320.8s / NOT_MEASURED                                                      |
| `main` CI after sweep                | **red** (Integration, 0727)                        | **red** (Unit, 0724)                                                       |

**Baseline latch (HAC):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files` 423 -> 774). Other
NOT_MEASURED (both): tool-call failure rate, context compaction loss, test flakiness rate, patch-to-verdict latency,
tokens per verified merge (#571 emits Antigravity token usage, but ledgers still hold `tokens: null`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory)

| #   | Aspect                        | HAC (delta)      | COH (delta)      | Gap to 9.5 and closing beans                                                                                                                                                                                            |
| --- | ----------------------------- | ---------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (+0.3)       | 9.1 (+0.4)       | HAC: 1 SCC left (`entrypoint.execution_workspace` + `flow`, 15 modules), `flow` fan-in 177 (0531). COH: 0 SCC; 2 unimported packages (0527).                                                                            |
| 2   | Modularity & sizing           | 8.5 (+0.3)       | 8.4 (+0.4)       | HAC: 17 files >350, wrappers 5.9% (0713), 6 stale + 1 orphan override (0537). COH: 7 files >350 vs default 200 (0719), 4 stale (0637). Splits leave their own override stale.                                           |
| 3   | Complexity & control flow     | 9.2 (0.0)        | 8.9 (+0.9)       | HAC: 3 functions at CC 19 (`_finalize_loop`, `reconcile_records`, `trusted_url_authority`), noqa 25. COH: `execute_interactive_process` CC 16, nesting 7 (0707).                                                        |
| 4   | Clean code & idiomatic Python | 8.7 (+0.3)       | 8.4 (+0.3)       | HAC: env reads 76 (0223), sys.exit 63, mypy ignore baseline (0533). COH: typing 98.7%, sys.exit 30.                                                                                                                     |
| 5   | Self-documenting code         | 9.8 (+0.4)       | 8.8 (+0.3)       | HAC above bar: docstrings 9, prose 3, #593 checks removed comments for lost reasons. COH: restore `# why:` reasons (0608).                                                                                              |
| 6   | Extensibility & seams         | 8.6 (+0.2)       | 8.5 (+0.4)       | HAC: lazy exports derived (#579), env registry first batch (#587). COH: registry-driven local protocols (#114).                                                                                                         |
| 7   | Verification & determinism    | 9.3 (-0.4)       | 8.6 (-0.2)       | Both `main` red after the sweep (0724, 0727, 0725). HAC resolver flake halt on #568 (0704). COH: 5 unittest imports left (0706), 2 files >900L (0711).                                                                  |
| 8   | Resilience & failure modes    | 9.5 (+0.1)       | 8.9 (+0.5)       | HAC at bar: self-resume (#582), quota gating (#583); broad except 144. COH: broad 13, one silent pass (the one breaking `main`).                                                                                        |
| 9   | Security & guardrails         | 9.5 (+0.2)       | 9.3 (+0.6)       | HAC at bar: Dockerfile FROMs digest-pinned (#589). COH: all Actions SHA-pinned (#108).                                                                                                                                  |
| 10  | Observability & knowledge     | 8.1 (+0.1)       | 7.9 (0.0)        | Every flow kept a log (27/27); pending fragments up (0636); tokens null (0682); `main` CI not watched (0726). COH: 16 chrono violations (0620).                                                                         |
| 11  | Self-improvement efficacy     | 9.2 (+0.1)       | 8.5 (0.0)        | HAC: benchmark 42 tasks, pass@1 0.952; EV error 13.49 (0714). COH: no held-out measure (0715).                                                                                                                          |
| 12  | Loop efficiency & economics   | 6.6 (0.0)        | 7.6 (+0.6)       | HAC: review median 27.7 min, 49 iterations / 21 flows, 11 without a new head (0409), 60 min discarded executions (0414). COH: 4/6 first-pass approvals, 0 failed CI runs. Both: 26.7 h median wait for the human merge. |
|     | **Mean (12 aspects)**         | **8.82** (+0.14) | **8.58** (+0.35) | At or above 9.5: HAC Self-doc, Resilience, Security. Coherence: none.                                                                                                                                                   |

---

## 3. Per-step timing (flows that produced the merged PRs)

Minutes. HAC: 21 flows (#568–#596 in scope; #568 and #571 logs start at a resume). COH: 6 flows (#111–#116; #108–#110
were in the previous window's timing).

| Step                                                                            | HAC n / median / longest                                                           | COH n / median / longest                 | Class              |
| ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------- | ------------------ |
| Pre-flight                                                                      | 21 / <0.1 / 0.1                                                                    | 7 / <0.1 / 0.1                           | working            |
| Stage 1 intent                                                                  | 20 / 0.3 / 7.0                                                                     | 7 / 0.3 / 0.5                            | working            |
| Stage 2 plan (ok)                                                               | 22 / 4.0 / 8.1                                                                     | 6 / 3.3 / 4.7                            | working            |
| Stage 2 plan (failed)                                                           | 4 runs, 9.5 total                                                                  | 1 run, 6.4 (#111 prose bullet, 0717)     | churn              |
| Stage 3 execute (ok)                                                            | 18 / 19.3 / 33.7                                                                   | 6 / 8.4 / 26.3                           | working            |
| Stage 3 execute (discarded)                                                     | 4 runs, 60.1 total (#580 23.8, #581 17.5, #596 18.3 touch set; #579 0.5 admission) | 0                                        | churn (0414, 0648) |
| Stage 4 review stage                                                            | 20 / 27.7 / 95.0                                                                   | 6 / 6.4 / 20.6                           | working + CI wait  |
| Stage 4 halted                                                                  | 1 run, 94.1 (#568 resolver pre-push flake)                                         | 0                                        | churn (0704)       |
| Review iterations                                                               | 49 total, median 2, max 6; 7/21 first-pass                                         | 8 total, median 1, max 2; 4/6 first-pass |                    |
| Iterations without a new head                                                   | 11                                                                                 | 0                                        | churn (0409)       |
| CI wait settle (Stage 4/5)                                                      | 12 / 1.9 / 4.6                                                                     | 9 / 1.1 / 4.3                            | waiting on CI      |
| Stage 5 calibrate                                                               | 20 / 2.9 / 11.1                                                                    | 6 / 1.9 / 5.4                            | working            |
| Calibration as a separate PR                                                    | 1 (#578 for #573)                                                                  | 0                                        | churn (0716)       |
| Flow end to human merge                                                         | median 26.7 h, longest 32.9 h (30 PRs)                                             |                                          | waiting on a human |
| Per-reviewer turn, resolver turn vs CI split, halt-to-resume idle for #568/#571 | NOT_MEASURED                                                                       | NOT_MEASURED                             | 0412               |

Coherence PR CI: 136 runs across #111–#116, 0 failures, 14–32 runs per PR (2–4 heads).

---

## 4. Done well

- HAC self-doc work finished: docstrings 286 -> 9, prose 43 -> 3, with #593 checking that no reason was lost.
- HAC files >900 lines 2 -> 0 (#568, #581), SCCs 3 -> 1 (#580), `sys.exit` 74 -> 63 (#577), env reads 91 -> 76 (#587),
  Dockerfile digests pinned (#589), held-out benchmark grown to 42 tasks (#594) so pass@1 now discriminates.
- Coherence: 0 import cycles (#114), max CC 24 -> 16 (#111), broad excepts halved (#115), every Action SHA-pinned
  (#108), mypy over tests (#109, #113), `unittest` 27 -> 5 (#110, #112), Anthropic provider split (#116).
- Small single-purpose coherence flows stayed cheap: median Stage 4 6.4 min, 0 CI failures, 0 halts after Stage 2.

## 5. Could be better

- Merging ready PRs in one sweep with no combined check broke both `main` branches (0724, 0727, 0725, 0726).
- HAC Stage 3 still discards whole executions for test companions outside the touch set (60 min, 0414; intent-scope
  repeat, 0648).
- Splits leave stale budget overrides in both repos (0537, 0637).
- Pending ledger fragments keep growing (774 HAC, 165 coherence; 0636, 0620).
- HAC review loop: 11 iterations re-ran on an unchanged head (0409); #577 took 5 iterations and 95 min.

## 6. Remediation matrix

| Gap                                                              | Bean                                                                   |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Coherence `main` red (silent-pass ratchet)                       | 0724 (new, critical; fix flow running)                                 |
| HAC `main` red (removed lazy_exports_review import)              | 0727 (new, critical; fix flow running)                                 |
| Combined-state check before a merge sweep; guard-aware admission | 0725 (new, high)                                                       |
| `post-pr-merge` reads `main` CI and bisects a sweep              | 0726 (new, high)                                                       |
| Touch-set breach caught during the executor turn                 | 0414 (extended)                                                        |
| Re-review without a new head                                     | 0409 (extended)                                                        |
| Calibration lands as a separate PR after an early merge          | 0716 (extended)                                                        |
| Resolver pre-push flake halt                                     | 0704 (extended)                                                        |
| Stale budget overrides after splits                              | 0537, 0637 (extended)                                                  |
| Pending fragments                                                | 0636 (extended)                                                        |
| Intent-scope repeats (CF ledger 40/116)                          | 0648 (extended)                                                        |
| Coherence unittest 5, unimported 2, >900L tests 2, CC 16         | 0706, 0527, 0711, 0707 (open; not edited, post-merge is updating them) |
| Tokens null, EV error 13.49, coherence held-out                  | 0682, 0714, 0715                                                       |
