# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T11-58-40Z)

**Trigger:** fifth-merge self-improvement audit. `3` merges since the `2026-12-09T11:06:44Z` entry
([ecosystem-audit-report-2026-12-09T11-01-04Z.md](ecosystem-audit-report-2026-12-09T11-01-04Z.md)): HAC `#704`
(`11:29:26Z`, resolver Markdown gate builds no floating `npx` Prettier), `#706` (`11:42:18Z`, Stage 3 admission reads
`whole_tree_ratchets.json` from the base branch through its schema), `#705` (`11:56:29Z`, a resolver-container quota
step-down sticks for the rest of the flow). Coherence: no merge (`95b68f27f` unchanged).\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` with `NPM_CONFIG_OFFLINE=true`, in
script-managed throwaway detached worktrees at `origin/main` (`HAC f1b8ee97f`, `COH 95b68f27f`, re-read with
`git ls-remote`; never `apps/*/main`). JSON snapshot `todo/ecosystem-audit-report-2026-12-09T11-58-40Z.json`, diffed
against `todo/ecosystem-audit-report-2026-12-09T11-01-04Z.json`. The script's Markdown was replaced by this hand-written
report at the same timestamp (`0830`). Flow timing comes from the three window logs
(`todo/flow-hac-{md-gate-no-floating-npx,ratchets-config-schema-pin,resolver-step-down-sticks}.log`), the logs of the
five running flows and of the dead `hac-quota-ensemble-ends-early`, the flow branches in the HAC common git directory,
GitHub runs on `main` since `11:01Z` and `coordinator-failures.jsonl` (`174` rows; `CF-0172`, `CF-0173` reviewed).
Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`main` is green**: `21` HAC runs on `main` since `11:01Z`, all `success`. `f1b8ee97f` holds all three window PRs.
- **All three window PRs reached 3/3 approval at iteration 1 with `0/0/0` findings and `0` churn iterations**; approval
  to merge was `4.5`, `11.7` and `12.3 min` (median `11.7 min`, was `34.2 min`).
- **Sleep recovery worked for three of four flows, with help.** Two resumes adopted their unrecorded execution branches
  (`hac-ratchets-config-schema-pin`, `hac-resolver-step-down-sticks`); `hac-tests-npm-offline` adopted only after the
  coordinator pushed its local-only branch by hand (`0861`). `hac-md-gate-no-floating-npx` survived the sleep in process
  and logged `host suspended ~17337 s during stage:execute`, so the engine already measures a sleep it lives through
  (`0862`, extended). Each adoption re-ran the executor's full verification step (resumed Stage 3 `1088.8 s` and
  `1164.2 s` against `1400.4 s` uninterrupted) and committed under a new execution id, leaving the dead id's branch on
  `origin` with a failure-row commit (`0861`, extended).
- **Bean 0857's resume failed on an execution-id mismatch** (`CF-0173`): the resumed executor committed `E-1796814097`
  while the checkpoint tracked `E-1796796321` with no summary row; `18.5 min` executor run wasted, re-cut as
  `hac-quota-ensemble-ends-early-v2`.
- **A haiku flow driver halted on a session memory note** that still names `claude-fable-5-2` and on an absent token
  file the wrapper never needs (`0411`, extended: one checked-in runner policy read by the wrapper).
- **Role containers leave a hung `docker run` client in `9/21` window exits** (`122/462` in all logs), each costing
  `~20 s`, and the out-of-band removal failed every time (new **0865**).
- **Stage 3 measured tests on `1/3` window flows** (rate `1.0` on `#705`; was `0/6`); the `0856` fix is still in flight.
  Stage 5 overran its `10 min` budget on `2/3` (`640.2 s`, `665.6 s`), each a single `~9.5 min` CI wait after a
  post-approval merge of `main` that left the PR-own diff unchanged (`0383`, extended).

---

## 1. Metrics (current vs `2026-12-09T11-01-04Z`)

| Metric                               | `holon-agentic-coder@f1b8ee97f`                       | `holon-coherence@95b68f27f`                  |
| ------------------------------------ | ----------------------------------------------------- | -------------------------------------------- |
| Non-test files / LOC                 | 503 / 74,367 (+1 / +49)                               | 119 / 14,410 (=)                             |
| Test files / LOC / tests             | 561 / 154,762 / 7,061 (+2 / +390 / +15)               | 110 / 28,925 / 1,489 (=)                     |
| Return-typed / typechecker           | 100.0% / mypy                                         | 100.0% / mypy                                |
| Files >200 / >350 / >400 / >900      | 123 / 17 / 15 / 0 (=)                                 | 14 / 0 / 0 / 0 (=)                           |
| Max CC / max nesting / noqa          | 15 / 4 / 22 (=)                                       | 14 / 4 / 4 (=)                               |
| Shallow wrappers (audit AST)         | 218 (4.7%, =)                                         | 49 (5.7%, =)                                 |
| Shallow wrappers (target's script)   | 253 / 4,660 (5.43%; was 253 / 4,657)                  | `NOT_MEASURED` (no script in the repository) |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                         | 0 / 0 / 5 (=)                                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                       | 0 / 5 / 0 (=)                                |
| Docstrings / `# why:` / other prose  | 9 / 1,003 / 3 (-1 `# why:`)                           | 0 / 43 / 0 (=)                               |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                           | 11 / 5 (=)                                   |
| Import SCCs / unimported             | 1 / 0 (=)                                             | 0 / 0 (=)                                    |
| Unpinned Actions / Docker FROM       | 0 / 0                                                 | 0 / 0                                        |
| Pending fragments files/rows; chrono | 1,095 / 11,964 (+9f / +49r); 0                        | 300 / 2,708 (=); 16                          |
| Reverts / guardrail touches (w=50)   | 0 / 3 (=)                                             | 0 / 2 (=)                                    |
| Touch-set precision                  | 0.948 (`0.947 -> 0.948`)                              | 0.991 (=)                                    |
| EV error median / bug drag           | 11.84 / 23 (`11.91 -> 11.84`)                         | 0.56 / 0                                     |
| Diff lines median                    | 471.0 (`477.0 -> 471.0`)                              | 319.0 (=)                                    |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                              | 0.897959 (44/49) / 5 (= floor `5`)           |
| Duration median / tokens median      | 984.2 s / 162,056 (`n=89/619`; was 979.3 s / 158,092) | 254.95 s / 84,217 (=)                        |
| Tool-call failure rate               | 0.0 (`0/525` calls; `10/587` executions)              | 0.0 (`0/152` calls; `6/130` executions)      |
| Coordinator failures                 | 174 (+1: `CF-0173` `resume-checkpoint`)               | (shared harness ledger)                      |
| `main` CI                            | green (`21` success since `11:01Z`, `0` failed)       | green (no new runs)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`), `patch_to_verdict_latency_seconds`
(`0759`, `0829`), Coherence `target_shallow_wrapper_ratchet` (no script), HAC Stage 3 test rate on `2/3` window flows
(**0856**), sleep time of the flows that died (**0862**), and the cause of a `900 s` macOS shard cancel (**0829**).

**Done well vs could be better:**

- **Done well:** three PRs with first-iteration consensus and `0` findings, `main` green throughout, approval to merge
  median `11.7 min`. The quota step-down now sticks (`#705`), the resolver Markdown gate no longer reaches the npm
  registry (`#704`) and admission reads the ratchet file through its schema (`#706`). Resume adoption of unrecorded
  execution branches (bean `0736`) carried two flows through the sleep with no hand step.
- **Could be better:** a hand push to resume one flow (`0861`), a wasted executor run and re-cut on an id mismatch
  (`CF-0173`), a driver halted on a stale memory note (`0411`), `~20 s` hung-client exits (`0865`), an `8.0 min` macOS
  shard re-run (`0829`), and Stage 5 still over budget (`0383`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                     |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | -------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)  | —   | HAC: **0531** (1 SCC), **0685**.                                                             |
| 2   | Modularity & sizing           | 8.6 (=)          | 0.9 | **9.5** (=)  | —   | HAC: **0713** (253 wrappers by its own script), **0812**, **0746**, **0537**. COH: **0637**. |
| 3   | Complexity & control flow     | **9.5** (=)      | —   | **9.6** (=)  | —   | HAC: 22 `noqa` remain.                                                                       |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)      | 0.1 | HAC: **0533**, **0223**. COH: `11` `sys.exit`.                                               |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar.                                                                                 |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270**, **0794**.                                                                     |
| 7   | Verification & determinism    | 9.3 (=)          | 0.2 | **9.5** (=)  | —   | HAC: **0856** (in flight), **0759**, **0864**.                                               |
| 8   | Resilience & failure modes    | **9.5** (=)      | —   | **9.6** (=)  | —   | HAC: **0861**, **0862**, **0865**, **0396**, **0857** (v2 in flight).                        |
| 9   | Security & guardrails         | **9.6** (=)      | —   | **9.8** (=)  | —   | Process: **0411** (runner and auth policy in one checked-in place).                          |
| 10  | Observability & knowledge     | 8.7 (=)          | 0.8 | 8.0 (=)      | 1.5 | **0636** (`1,095` / `300` pending), **0412**, **0862**, **0829** (cancel cause).             |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.4 (=)      | 0.1 | HAC: **0844**, **0838**, **0791**. COH: **0847** (benchmark at floor).                       |
| 12  | Loop efficiency & economics   | 7.9 (+0.1)       | 1.6 | 8.6 (=)      | 0.9 | HAC: **0383**, **0829**, **0865**, **0861**, **0460**, **0856**. COH: **0859**, **0853**.    |
|     | **Mean (12 aspects)**         | **9.10** (+0.01) |     | **9.33** (=) |     | At or above 9.5: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9.                                    |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals. Reasons:

- HAC 8 (=): `#705` adds real resilience (a step-down sticks), and resume adoption carried two flows through the sleep;
  against it, one flow needed a hand push, one resume was wasted on an id mismatch and hung container clients fall back
  to the reaper on every exit that hangs.
- HAC 9 (=): `0` guardrail loosening and `0` `--skip-review`; the driver halt is a harness-policy gap, not a breach.
- HAC 10 (=): the engine records a sleep it survives; pending fragments still grow (`+9` files).
- HAC 11 (=): EV error `11.91 -> 11.84`; held-out pass@1 unchanged at `41/49`.
- HAC 12 (+0.1): `3/3` first-iteration consensus with `0` churn and approval to merge `11.7 min` median; the remaining
  losses are the sleep (`~4.9 h` idle per dead flow, counted last audit), Stage 5's post-sync CI wait (`9.5-9.6 min`), a
  macOS shard re-run (`8.0 min`) and the wasted `0857` executor run (`18.5 min`).
- Coherence: no commit and no flow in the window, so every score is unchanged.

HAC mean `109.2 / 12 = 9.100` (was `109.1 / 12 = 9.092`); COH `112.0 / 12 = 9.333`.

---

## 3. Per-step timing (`3` window HAC flows; seconds)

| Step                           | md-gate (`#704`)      | ratchets (`#706`)        | step-down (`#705`)       | Count / median / longest   |
| ------------------------------ | --------------------- | ------------------------ | ------------------------ | -------------------------- |
| Pre-flight                     | 2.4 (stopped) + rerun | 7.3 + 5.0 + 0.0 + auth   | 15.4                     | not complete in 2/3 logs   |
| S1 intent                      | 48.3                  | 41.7                     | 32.8                     | 3 / 41.7 / 48.3            |
| S2 plan (opus)                 | 171.4                 | 168.5                    | 215.7                    | 3 / 171.4 / 215.7          |
| S3 execute (active)            | 1,400.4               | 1,088.8 (resumed)        | 1,164.2 (resumed)        | 3 / 1,164.2 / 1,400.4      |
| Sleep idle (wall)              | 17,337 (survived)     | ~18,060 (died, resumed)  | ~17,890 (died, resumed)  | not recorded for dead runs |
| S4 review (stage)              | 588.9                 | 604.3                    | 1,464.2                  | 3 / 604.3 / 1,464.2        |
| S4 reviewer turns              | 7.6 min               | 7.0 min                  | 7.0 min                  | 3 / 7.0 min / 7.6 min      |
| S4 CI wait after reviewers     | 0                     | 0                        | 504.5 + 458.8 (re-run)   | 1 / 963.3 / 963.3          |
| S5 calibrate                   | 174.4                 | 640.2                    | 665.6                    | 3 / 640.2 / 665.6          |
| S5 final-head CI wait          | none (no sync)        | 572 (11:31:38-11:41:10Z) | 577 (11:45:33-11:55:10Z) | 2 / 574.5 / 577            |
| Approval to merge              | 271 (4.5 min)         | 701 (11.7 min)           | 737 (12.3 min)           | 3 / 701 / 737              |
| Hung `docker run` client exits | 2 x ~20               | 2 x ~20                  | 2 x ~20                  | 6 / ~20 / ~20              |

Wall time per flow in each stage splits as: working (agent turns), waiting on CI (S4 `963.3 s` on `#705`, S5 `572-577 s`
on two), waiting on another flow (`0`: admission found no overlap on every launch and resume), waiting on a human
(approval to merge above) and idle (the sleep). Not measured: the sleep time of the two dead runs (read only from the
gap between the last line and the `RESUME` header; `0862`), the cause of the `901 s` macOS cancel (`0829`).

## 4. Churn against the two gates (pipeline passes, consensus passes)

| PR     | Review iterations | Churn iterations | CI waits on PR heads (flow log)    | Churn CI                                            |
| ------ | ----------------- | ---------------- | ---------------------------------- | --------------------------------------------------- |
| `#704` | 1                 | 0                | 2 (exec head, final head)          | 0                                                   |
| `#706` | 1                 | 0                | 3 (exec head, sync head, final)    | 1 (sync of `main` with unchanged PR-own diff, 0383) |
| `#705` | 1                 | 0                | 4 (exec head, re-run, sync, final) | 2 (macOS cancel re-run 0829; sync 0383)             |

## 5. Remediation matrix

| Rank | Bean     | Kind     | Change                                                                                         | Expected gain                       |
| ---- | -------- | -------- | ---------------------------------------------------------------------------------------------- | ----------------------------------- |
| 1    | **0861** | extended | Local-only branch publish; one adoption line; name the superseded execution branch for pruning | No hand push; no stale branches     |
| 2    | **0411** | extended | One checked-in runner policy (agent, model, ladder, valid-until) read by `run_holon_flow.py`   | No driver halts on stale notes      |
| 3    | **0383** | extended | Stage 5 sync of `main` that leaves the PR-own diff unchanged should not cost a full CI wait    | `~9.5 min` on 2/3 flows             |
| 4    | **0829** | extended | Record why a macOS shard is cancelled after `900 s`; re-run only the cancelled shard           | `~8 min` per cancel                 |
| 5    | **0865** | **new**  | Fix the hung `docker run` client at role exit and the always-failing out-of-band removal       | `~20 s` per hang, `~1 min` per flow |
| 6    | **0862** | extended | Reuse the engine's own `host suspended` measurement for the dead-run record                    | Sleep time measured for every flow  |

## 6. Examined and Found in Order

- `#704`, `#705`, `#706`: `3/3` approved `0/0/0` at iteration 1; calibration in the PR diff; final-head CI green.
- `main` at `f1b8ee97f`: `21/21` runs green since `11:01Z`; `0` reverts in the `50`-commit window.
- `CF-0172` fix (`a6905f3`): no wrong-target refusal in the window's resumes. `CF-0173`'s rule (resume as is; re-cut
  with `-v2` if the engine refuses) was followed for `0857`.
- Stage 3 admission: `0` overlap refusals across `3` launches and `3` resumes.
- The resolver-step-down flow measured Stage 3 tests (rate `1.0`), the first measured HAC Stage 3 since `bc9eec7d`.

## 7. Held-Out pass@1 History (Latest Snapshots)

| Audit (UTC)          | Repo                |       pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | ------------------- | -----------: | -------------: | ---------------------- |
| 2026-12-08T22:10:34Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | holon-coherence     |        0.837 |          41/49 | `#################...` |
| 2026-12-08T22:10:34Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T03:41:32Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T03:41:32Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T03:41:32Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:01:04Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:01:04Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:01:04Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
| 2026-12-09T11:58:40Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:58:40Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:58:40Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
