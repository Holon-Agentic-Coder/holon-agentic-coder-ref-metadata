# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T03-41-32Z)

**Trigger:** fifth-merge self-improvement audit. `10` merges since the `2026-12-08T22:20:37Z` entry
([ecosystem-audit-report-2026-12-08T22-10-34Z.md](ecosystem-audit-report-2026-12-08T22-10-34Z.md)): `HAC #694`
(`8a937b513`, bean `0747` slice 5b), `HAC #695` (`c7c6e1f9d`, bean `0854`), `HAC #701` (`f4f7773bb`, bean `0418`),
`HAC #702` (`bbf2d2213`, bean `0825`), `COH #160` and `#161` (beans `0837`, `0833`), `COH #162`-`#165` (beans `0850`,
`0852`, `0849`, `0851`), merged `00:43:36Z-03:25:12Z`.\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` in script-managed throwaway detached
worktrees at `origin/main` (`HAC bbf2d2213`, `COH 95b68f27f`; never `apps/*/main`, `CF-0153`, `CF-0163`); JSON snapshot
`todo/ecosystem-audit-report-2026-12-09T03-41-32Z.json`, diffed against
`todo/ecosystem-audit-report-2026-12-08T22-10-34Z.json`. The script's Markdown was replaced by this hand-written report
at the same timestamp (`0830`). Target code read only with `git log` on `origin/main`. Flow timing from the `8` window
logs (`todo/flow-hac-complexity-final-s5b.log`, `-hac-image-bakes-target-prettier`, `-hac-replan-keeps-scope-files`,
`-hac-s4-resume-salvage-edits`, `-coh-split-openai-history`, `-coh-decompose-split-authority`,
`-coh-split-proxy-readiness`, `-coh-split-gemini-history`), the two `*.wrong-*-hac.log` runs, and the quota sections of
the six flows still running; GitHub pull requests and the workflow runs created since `22:20Z` (`HAC` `200`, `COH`
`90`); `coordinator-failures.jsonl` (`171` rows; `CF-0167`-`CF-0170` new). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` heads are green on GitHub**: `HAC` `191/200` runs succeeded since `22:20Z`; the `2` failures and `6`
  cancels are on running flow branches. `COH` `90/90`.
- **Approval to merge fell from a median of `389.7 min` to `44.7 min`** (`7.2-71.3 min`, `8` PRs). Waiting on a human is
  no longer the longest step; `COH #160` and `#161` still waited about `11.7 h` from the previous window.
- **`claude-fable-5-2` hit its monthly spend limit at about `02:09Z`.** All `8` HAC flows in Stage 4 stepped down to
  `claude-opus-5-5` by themselves (the engine read "monthly spend limit" as quota), and both affected merges (`#701`,
  `#702`) approved on opus with no rework. The cost was avoidable: each failed iteration ran `14-16 min` after its three
  reviewers had already failed within `3 s` (new **0857**), the step-down did not hold for a later iteration on
  `hac-noise-rerun-after-run-ends` (fable again at `03:26:51Z`, a second `15.4 min` loss; new **0858**), and `7` of the
  failed iterations pushed a ledger-only head (`0793`, extended; `25.6 min` of CI wait on `#701`).
- **HAC Stage 3 measures no tests any more.** Every HAC flow on `bc9eec7d` or later (`7/7`) logs
  `the test task timed out after 900 seconds`; the previous four measured `14,111-14,166` tests. Stage 3 median rose
  from `1,161.7 s` to `2,520.6 s`. Two canary tests in `test_review_environment_child_suite_contract.py` fail in the
  role container as "pre-existing on the base" (new **0856**, high).
- **All four Coherence split flows halted at the end of Stage 2** on the role-image Prettier pin (`CF-0169`, fixed by
  `#695`), losing `3,321 s` of finished planner work; each resume ignored the plan branch and planned again (`2,639 s`;
  new **0859**). Two of them first ran against HAC by mistake (`CF-0168`, `1,300 s`; bean `0853`).
- **Coherence held-out pass@1 `0.836735 (41/49)` -> `0.897959 (44/49)`, `open_tasks 5` = floor `5`.** The next coherence
  fix that closes a held-out task saturates the benchmark; new open-defect tasks must come first (`0847`, extended).
- **Code quality moved the right way:** Coherence has `0` files over `350` lines (`3 -> 0`, `#162`, `#164`, `#165`); HAC
  max nesting `5 -> 4` (`#694` closes the complexity sweep, `0747`); `tool_call_failure_rate` is measured for the first
  time (`0.0`, `0/525` calls HAC, `0/152` COH; coverage `10/578` and `6/130` executions).

---

## 1. Metrics (current vs `2026-12-08T22-10-34Z`)

| Metric                               | `holon-agentic-coder@bbf2d2213`                                  | `holon-coherence@95b68f27f`                    |
| ------------------------------------ | ---------------------------------------------------------------- | ---------------------------------------------- |
| Non-test files / LOC                 | 497 / 73,753 (+2 / +240)                                         | 119 / 14,410 (+3 / +37)                        |
| Test files / LOC / tests             | 553 / 152,085 / 6,932 (+2 / +989 / +56)                          | 110 / 28,925 / 1,489 (+2 / +451 / +23)         |
| Return-typed / typechecker           | 100.0% / mypy (4,558/4,558)                                      | 100.0% / mypy (864/864)                        |
| Files >200 / >350 / >400 / >900      | 123 / 17 / 15 / 0 (`122 -> 123`)                                 | 14 / **0** / 0 / 0 (`>350`: `3 -> 0`)          |
| Max CC / max nesting / noqa          | 15 / **4** / 22 (nesting `5 -> 4`)                               | 14 / 4 / 4 (noqa `5 -> 4`)                     |
| Shallow wrappers (audit AST)         | 217 (4.8%, =)                                                    | 49 (5.7%, =)                                   |
| Shallow wrappers (target's script)   | 252 / 4,618 (5.46%), first quoted from the snapshot              | `NOT_MEASURED` (no script in the repository)   |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                    | 0 / 0 / 5 (=); shrinkable `9 -> 10`            |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                  | 0 / 5 / 0 (=)                                  |
| Docstrings / `# why:` / other prose  | 9 / 989 / 3 (+11 `# why:`)                                       | 0 / 43 / 0 (+2 `# why:`)                       |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                      | 11 / 5 (=)                                     |
| Import SCCs / unimported             | 1 / 0 (=)                                                        | 0 / 0 (=)                                      |
| Unpinned Actions / Docker FROM       | 0 / 0                                                            | 0 / 0                                          |
| Pending fragments files/rows; chrono | 1,068 / 11,718 (+12f / +75r); 0                                  | 300 / 2,708 (+18f / +90r); 16                  |
| Reverts / guardrail touches (w=50)   | 0 / 3 (`2 -> 3`: `#695` changes the role image Prettier set)     | 0 / 2 (`3 -> 2`)                               |
| Touch-set precision / recall         | 0.947 / 0.912 (+0.001 / +0.001)                                  | 0.991 / 0.992                                  |
| EV error median / bug drag           | 12.06 / 23                                                       | 0.56 / 0                                       |
| Diff lines median                    | 481.0 (`482.0 -> 481.0`)                                         | 319.0 (`324.0 -> 319.0`)                       |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                         | **0.897959 (44/49) / 5** (floor `5`: at floor) |
| Duration median / tokens             | 962.8 s / 151,173.0 (`n=80/610`)                                 | 254.95 s / 84,217.0 (`n=23/123`)               |
| Tool-call failure rate               | **0.0** (`0/525` calls; `10/578` executions)                     | **0.0** (`0/152` calls; `6/130` executions)    |
| Coordinator failures / repeat rate   | 171 / 93.6% (`intent-scope` 59, `brief` 35, `readiness` 21)      | (shared harness ledger)                        |
| `main` CI                            | green (`191/200` runs success since `22:20Z`; failures on flows) | green (`90/90`)                                |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`), `patch_to_verdict_latency_seconds`
(`0759`, `0829`), Coherence `target_shallow_wrapper_ratchet` (no script), HAC Stage 3 test rate on `7/7` flows
(**0856**).

**Done well vs could be better:**

- **Done well:** `8/8` window flows reached all five stages; the engine stepped down a model with no reset time on its
  own; `#701` and `#702` close two resume failure modes (`0418`, `0825`); Coherence first-iteration approval on `3/4`
  flows with Stage 3 under `325 s`; approval-to-merge `44.7 min` median; `0` reverts, `0` `--skip-review`, `0` overlap
  or admission refusals.
- **Could be better:** `9` review iterations lost to the spend limit at `14-16 min` each (`0857`, `0858`, `0793`); Stage
  3 test measurement gone on HAC (`0856`); finished plans thrown away on an environment failure (`0859`); two launches
  on the wrong repository and four on an image that could not format a Coherence plan (`CF-0168`, `CF-0169`); HAC
  planner turns of `17-22 min` (`0412`, `0425`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                               |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ------------------------------------------------------------------------------------------------------ |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)      | —   | HAC: **0531** (1 SCC), **0685**.                                                                       |
| 2   | Modularity & sizing           | 8.6 (=)          | 0.9 | **9.5** (+0.2)   | —   | HAC: **0713** (252 wrappers by its own script), **0812**, **0746**, **0537**. COH: **0637** (5 stale). |
| 3   | Complexity & control flow     | **9.5** (+0.1)   | —   | **9.6** (+0.1)   | —   | HAC: nesting `5 -> 4` (`#694`); 22 `noqa` remain. COH: `#163`.                                         |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)          | 0.1 | HAC: **0533**, **0223**, **0846**. COH: `11` `sys.exit`.                                               |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar.                                                                                           |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)          | 0.1 | HAC: **0270**, **0794**.                                                                               |
| 7   | Verification & determinism    | 9.3 (-0.2)       | 0.2 | **9.5** (=)      | —   | HAC: **0856** (Stage 3 tests time out on `7/7` flows), **0759**.                                       |
| 8   | Resilience & failure modes    | **9.6** (-0.1)   | —   | **9.6** (=)      | —   | HAC: **0857**, **0858**, **0859**, **0842**, **0843**.                                                 |
| 9   | Security & guardrails         | **9.6** (=)      | —   | **9.8** (+0.1)   | —   | COH: `#160`, `#161` (address check, secret scrubbing). Process: **0839**.                              |
| 10  | Observability & knowledge     | 8.7 (+0.2)       | 0.8 | 8.0 (+0.2)       | 1.5 | **0636** (`1,068` / `300` pending), **0412**, **0829**, **0441**, **0856**.                            |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.4 (-0.1)       | 0.1 | HAC: **0844**, **0838**, **0791**. COH: **0847** (benchmark at floor).                                 |
| 12  | Loop efficiency & economics   | 7.9 (-0.2)       | 1.6 | 8.6 (-0.2)       | 0.9 | HAC: **0857**, **0858**, **0793**, **0856**, **0844**, **0403**. COH: **0859**, **0853**, **0844**.    |
|     | **Mean (12 aspects)**         | **9.11** (-0.02) |     | **9.33** (+0.02) |     | At or above 9.5: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9.                                              |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals. Reasons for the
deltas: HAC 3 (+0.1) max nesting is `4` everywhere after `#694`; HAC 7 (-0.2) Stage 3 records no test result on `7/7`
flows since `bc9eec7d` and two canary tests fail in the role container; HAC 8 (-0.1) the automatic step-down is real
progress, but it does not hold and a failed iteration takes `15 min` to notice a `3 s` failure; HAC 10 (+0.2) and COH 10
(+0.2) tool-call failure rate is now measured; HAC 12 (-0.2) Stage 3 median `1,161.7 -> 2,520.6 s`, `9` quota iterations
(`114.6 min` over the five that could be timed) and `7` ledger-only heads; COH 2 (+0.2) `0` files over `350` lines; COH
3 (+0.1) `_split_authority` decomposed, `noqa 5 -> 4`; COH 9 (+0.1) two security defects fixed; COH 11 (-0.1) the
benchmark sits on its floor; COH 12 (-0.2) `3,321 s` of planner work lost and `2,639 s` re-planned, two wrong-repository
runs. HAC mean `109.3 / 12 = 9.108` against `9.125`; COH `112.0 / 12 = 9.333` against `9.31`.

---

## 3. Per-step timing (`8` window flows)

Format: `count / median / longest`. Runner: `claude-agent / claude-fable-5-2` throughout, `claude-opus-5-5` after the
step-down (`#701`, `#702` Stage 4 iteration 2 and Stage 5).

| Step                               | Window flows                                                                                       | Class                    |
| ---------------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------ |
| Pre-flight (launch)                | 8 / 11.5 s / 13.2 s (base green every time)                                                        | working                  |
| Pre-flight (resume)                | 4 / 6.3 s / 6.5 s                                                                                  | working                  |
| Stage 1 intent                     | 8 / 17.7 s / 22.7 s                                                                                | working                  |
| Stage 2 plan, HAC                  | 4 / 771.0 s / 1,345.4 s (`522.4`, `534.0`, `1,007.9`, `1,345.4`)                                   | working (`0412`)         |
| Stage 2 plan, COH (success)        | 4 / 608.7 s / 936.2 s (`485.2`, `487.3`, `730.0`, `936.2`; all re-plans)                           | working, redone (`0859`) |
| Stage 2 plan, COH (halted)         | 4 / 835.5 s / 917.9 s (`732.6`, `801.0`, `869.9`, `917.9`; Prettier registry TLS)                  | lost (`CF-0169`)         |
| Idle, halt -> resume (COH)         | 4 / 41.7 min / 43.3 min (`23:54-23:58Z` -> `00:38Z`)                                               | waiting on a fix         |
| Wrong-repository runs              | 2: `584.2 s`, `716.3 s` (plan `396.7`, `511.5`; Stage 3 refused)                                   | lost (`CF-0168`, `0853`) |
| Stage 3 admission                  | 8 passed / 0 s wait; `0` overlap refusals                                                          | —                        |
| Stage 3 execute, HAC               | 4 / 2,520.6 s / 3,827.8 s (each includes a `900 s` test task that timed out)                       | working (`0856`)         |
| Stage 3 execute, COH               | 4 / 314.3 s / 324.9 s (`2,592-2,606` tests measured, rate `1.000`)                                 | working                  |
| Stage 4 review (approved), HAC     | 4 / 2,523.0 s / 3,625.2 s (`1,253.6`, `1,444.3`, `3,601.6`, `3,625.2`)                             | working + CI             |
| Stage 4 review (approved), COH     | 4 / 443.8 s / 573.5 s                                                                              | working + CI             |
| Review iterations to approval      | HAC `1`, `1`, `2`, `2` (both second iterations after a quota failure); COH `2`, `1`, `1`, `1`      | —                        |
| Full review turn (fable, approved) | HAC 2 / 22.0 min / 23.5 min; COH 4 / 5.9 min / 7.6 min                                             | working                  |
| Quota-failed iteration             | 9 events; 5 timed: `14.0`, `15.4`, `15.9`, `15.9`, `53.4 min`                                      | idle (`0857`)            |
| Opus iteration after step-down     | 2 / 43.4 min / 43.6 min (`17.4`-`17.8 min` reviewers, `25.6 min` test evidence on ledger head)     | working + CI (`0793`)    |
| Stage 5 calibrate                  | HAC 4 / 211.9 s / 217.4 s; COH 4 / 127.0 s / 136.6 s; `main` never moved under a flow              | working + CI             |
| Stage 5 final-head CI              | 7 green; 1 `not verified` (`#164`) yet exit 0 and `verify ok`                                      | (`0441`)                 |
| Wrapper `verify`                   | 8 / 4.1 s / 4.6 s                                                                                  | working                  |
| `holon-run` total (success)        | HAC `3,499.4`, `4,825.6`, `7,245.6`, `9,044.4 s`; COH `1,334.3`, `1,469.6`, `1,554.7`, `1,893.5 s` | mixed                    |
| Container removal grace            | HAC: `7` "Detaching hung docker run client" (`15 s` each) in `4` flows; COH `0`                    | idle (small)             |
| Approval -> merge                  | 8 / 44.7 min / 71.3 min (HAC `7.2`, `12.9`, `23.3`, `26.9`; COH `62.5-71.3`)                       | waiting on a human       |

Split of the longest flow (`#702`, `9,044 s`): Stages 1-2 `1,368 s`; Stage 3 `3,828 s` (of which `900 s` timed-out test
task); Stage 4 `3,625 s` = `949 s` quota-failed iteration on fable + `1,080 s` opus reviewers + `1,531 s` waiting for
test evidence on the ledger-only head; Stage 5 `216 s`. About `37%` of the run (`3,380 s`) was the spend limit and the
timed-out test task.

**Not measured in these logs (`0412`):** the parts of the planner turn (HAC `17-22 min` on two flows), the content of
the `900 s` Stage 3 test task, per-reviewer turn times, and CI queue time per check.

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow                  | Pipeline heads (approx.) | Review iterations | Made necessary by churn                                            |
| --------------------- | ------------------------ | ----------------- | ------------------------------------------------------------------ |
| `0747` s5b `HAC #694` | 3                        | 1                 | 1 Stage 5 head                                                     |
| `0854` `HAC #695`     | 3                        | 1                 | 1 Stage 5 head                                                     |
| `0418` `HAC #701`     | 4                        | 2                 | 1 quota iteration and its ledger head (`41.5 min`); 1 Stage 5 head |
| `0825` `HAC #702`     | 4                        | 2                 | 1 quota iteration and its ledger head (`41.3 min`); 1 Stage 5 head |
| `0850` `COH #162`     | 4                        | 2                 | 1 halted wrapper run (`821 s`) and a full re-plan; 1 Stage 5 head  |
| `0852` `COH #163`     | 3                        | 1                 | 1 halted run (`754 s`), re-plan; 1 Stage 5 head                    |
| `0849` `COH #164`     | 3                        | 1                 | 1 wrong-repository run (`584 s`), 1 halted run (`940 s`), re-plan  |
| `0851` `COH #165`     | 3                        | 1                 | 1 wrong-repository run (`716 s`), 1 halted run (`891 s`), re-plan  |

`7/8` code changes needed no resolver pass; the only real finding (`#162` Testing role) took one `2.3 min` re-review.
Every other extra head or iteration came from the environment: the spend limit, the image Prettier pin, or a wrong
launch line.

**Coordinator failures `CF-0167`-`CF-0170`:**

| Row       | Category          | Cost                                                       | Rule held since? / bean                                                      |
| --------- | ----------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `CF-0167` | post-merge        | one redundant `harness_commit.py` call, no damage          | held in this audit (600 s timeout, `git log` before retry); **0581**         |
| `CF-0168` | brief             | two wrong-repository runs (`1,300 s`), stray HAC worktrees | `brief` now `35` rows, the largest repeat after `intent-scope`; **0853**     |
| `CF-0169` | readiness-check   | four halted Stage 2 runs (`3,321 s`) and four re-plans     | engine fix merged as `#695` (`0854`); resume waste is **0859**               |
| `CF-0170` | resume-checkpoint | two wasted resumes (about `5 min`)                         | `#702` salvages resolver edits on resume (`0825`); quota misread is **0855** |

`CF-0168` repeats the `brief` category (`35` rows) and `CF-0169`/`CF-0170` repeat `readiness-check` (`21`) and
`resume-checkpoint` (`12`); each now has an engine or wrapper bean rather than another rule. The spend limit itself has
no CF row: the engine handled it without the coordinator, which is the intended end state; what remains is engine cost
(`0857`, `0858`, `0793`) and the launch default (`0844`).

---

## 5. Remediation matrix

| Bean     | Status   | Aspect / area          | Evidence in this window                                                                                     |
| -------- | -------- | ---------------------- | ----------------------------------------------------------------------------------------------------------- |
| **0856** | new      | 7, 12 / Stage 3 tests  | `7/7` HAC flows on `bc9eec7d+`: `test task timed out after 900 seconds`; canary pair fails in container     |
| **0857** | new      | 8, 12 / Stage 4 quota  | reviewers failed at `02:12:54-02:13:00Z`, iteration reported at `02:28:03Z` (`15.9 min`), `9` such events   |
| **0858** | new      | 8, 12 / step-down      | `hac-noise-rerun-after-run-ends`: stepped down `02:25:16Z`, fable dispatched again `03:26:51Z`              |
| **0859** | new      | 8, 12 / Stage 2 resume | `4` plans lost to the Prettier gate (`3,321 s`), `incomplete plan branch ... ignored`, `2,639 s` re-planned |
| **0793** | extended | 12 / quota abort head  | `7` ledger-only heads on quota-failed iterations; `25.6 min` test-evidence wait on `#701`                   |
| **0844** | extended | 11, 12 / pre-flight    | spend limit with no reset time; launches and resumes still name `claude-fable-5-2`                          |
| **0441** | extended | 10 / Stage 5           | `#164`: final head `not verified ... Not merge-ready`, yet exit 0 and `verify ok`                           |
| **0847** | extended | 11 / benchmark floor   | Coherence `open_tasks 5` = floor `5`                                                                        |
| **0853** | open     | 12 / launch line       | `CF-0168` wrong-repository runs                                                                             |
| **0855** | open     | 8 / wrapper            | `CF-0170`                                                                                                   |
| **0412** | open     | 10 / timing            | HAC planner turns `17-22 min` with no split                                                                 |
| **0713** | open     | 2 / wrappers           | target script `252 / 4,618`; audit AST `217`                                                                |

_(Completed in window: `0747` slice 5b via `#694`, `0854` via `#695`, `0833` via `COH #161`, `0837` via `COH #160`,
`0849`-`0852` via `COH #162`-`#165`. Merged `03:25Z`, post-merge bookkeeping in progress by another agent: `0418` via
`#701`, `0825` via `#702`. Beans `0418`, `0825` and `0854` were not edited by this audit.)_

---

## 6. Examined and Found in Order

- `0` overlap refusals, `0` admission refusals, `0` touch-set violations, `0` stall kills, `0` re-plans from a touch-set
  violation in `8` flows (the `#701` path was not exercised).
- The spend-limit step-down needed no human: `8/8` flows continued on `claude-opus-5-5` and `#701`/`#702` approved `3/3`
  on opus with `0` findings.
- `main` never moved under a flow in Stage 5; no double CI wait (the `#693` fix is still untested by a moving base).
- `#694` closes the complexity sweep: HAC max nesting `4`, max CC `15`.
- `#695`'s guardrail touch installs the target's pinned Prettier in the role image; it widens no check.
- Coherence Stage 3 ran `2,592-2,606` tests at rate `1.000` in `289-325 s`; `0` CI failures in `90` runs.
- `0` reverts, `0` `--skip-review`, `0` bare `except`, `0` unpinned Actions or Docker `FROM`, `100.0%` return-typed, `0`
  test files over `900` lines, `0` docstring growth.
- The `7` "Detaching hung docker run client" events add `15 s` each on HAC only; they cost under `1 min` per flow, so no
  bean.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total | Open tasks |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- | ---------- |
| `2026-12-08T12:40:36Z` | `holon-agentic-coder` | `4aa9dc527` | 0.836735     | 41 / 49        | —          |
| `2026-12-08T12:40:36Z` | `holon-coherence`     | `3d050163d` | 1.0          | 41 / 41        | —          |
| `2026-12-08T22:10:34Z` | `holon-agentic-coder` | `bc9eec7d9` | 0.836735     | 41 / 49        | 8          |
| `2026-12-08T22:10:34Z` | `holon-coherence`     | `c58132cf8` | 0.836735     | 41 / 49        | 8          |
| `2026-12-09T03:41:32Z` | `holon-agentic-coder` | `bbf2d2213` | 0.836735     | 41 / 49        | 8          |
| `2026-12-09T03:41:32Z` | `holon-coherence`     | `95b68f27f` | **0.897959** | **44 / 49**    | **5**      |

Full series: `uv run python .agents/skills/ecosystem_audit/scripts/held_out_history.py todo docs`.
