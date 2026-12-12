# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T11-01-04Z)

**Trigger:** fifth-merge self-improvement audit. `6` merges since the `2026-12-09T03:53:42Z` entry
([ecosystem-audit-report-2026-12-09T03-41-32Z.md](ecosystem-audit-report-2026-12-09T03-41-32Z.md)): `HAC #698`
(`03:42:59Z`, Stage 5 first gate defers its CI wait), `HAC #696`, `#697`, `#699`, `#700`, `#703` (`05:08:58-05:09:51Z`;
CI noise re-run waits for its run, base CI capacity re-run, CI wait queue/run seconds, consensus posting transient
retry, Stage 3 admission dry run). Coherence: no merge (`95b68f27f` unchanged).\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` with `NPM_CONFIG_OFFLINE=true`, in
script-managed throwaway detached worktrees at `origin/main` (`HAC 9011e8961`, `COH 95b68f27f`, re-read with
`git ls-remote`; never `apps/*/main`). JSON snapshot `todo/ecosystem-audit-report-2026-12-09T11-01-04Z.json`, diffed
against `todo/ecosystem-audit-report-2026-12-09T03-41-32Z.json`. The script's Markdown was replaced by this hand-written
report at the same timestamp (`0830`). Flow timing comes from the `6` window logs
(`todo/flow-hac-{noise-rerun-after-run-ends,base-ci-capacity-rerun,s5-first-gate-defers-ci-wait,ci-wait-queue-run-seconds,posting-transient-retry,admission-check-dry-run}.log`)
and the logs of the five flows still running. Other sources: GitHub PR commits and runs since `03:41Z` (HAC `186` runs),
`.agents/ledger/batch-readiness.jsonl` and `coordinator-failures.jsonl` (`173` rows; `CF-0171`, `CF-0172` new). Target
`9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`main` is green on both repositories**: HAC `151` successful and `35` cancelled runs since `03:41Z`, `0` failures.
  `9011e8961`, which holds all six window PRs, passed every workflow.
- **The host slept from about `06:05Z` to `11:00Z`** (battery, lid closed). Every subagent died, and so did the four
  flows then in Stage 3. That is about `4.9 h` idle each (`~19.6` flow-hours), and the logs hold no exit record for the
  dead runs. Bean 0818's `caffeinate -i -s` hold covers AC power only. Sleep detection and resume on wake are new
  **0862**; the supervisor is **0396** (extended).
- **The first resume after the sleep failed**: the executor's commit on `hac-tests-npm-offline` never reached `origin`,
  and Stage 3 resume read `refs/remotes/origin/<branch>` (`fatal: invalid reference`). Logged as **0861** by another
  agent one minute before this audit's duplicate (`0863`, scrapped).
- **The batch readiness check took about `70 min` and finished `52 min` after the maintainer had merged all four PRs.**
  It ran the full HAC suite on the host. Its `not-ready` verdict ("adding PR #703 turns the combined suites red") was
  false: `main` with all four is green. The row names no failing test (new **0864**).
- **The new wrong-target check refused a valid resume** (`CF-0172`). Bean 0853's check took a new test file without a
  `(new)` marker as proof of the wrong repository. Fixed in harness commit `a6905f3` within the hour.
- **Planning on `claude-opus-5-5` is about 4x faster**: the four flows launched at `05:57Z` planned in `168.5-215.7 s`,
  against `651-1,073 s` on fable in the window (**0425**, extended). Resolver turns are now the longest agent step:
  `45-82 min`, median `52.5 min`, each ending in a `~18 min` full host suite (**0460**, extended).
- **HAC Stage 3 measured no tests on `6/6` window flows** (`900 s` timeout, **0856**, in flight). Coherence held-out
  pass@1 stays `0.897959 (44/49)` and sits on its open-task floor of `5` (**0847**).

---

## 1. Metrics (current vs `2026-12-09T03-41-32Z`)

| Metric                               | `holon-agentic-coder@9011e8961`                                  | `holon-coherence@95b68f27f`                  |
| ------------------------------------ | ---------------------------------------------------------------- | -------------------------------------------- |
| Non-test files / LOC                 | 502 / 74,318 (+5 / +565)                                         | 119 / 14,410 (=)                             |
| Test files / LOC / tests             | 559 / 154,372 / 7,046 (+6 / +2,287 / +114)                       | 110 / 28,925 / 1,489 (=)                     |
| Return-typed / typechecker           | 100.0% / mypy                                                    | 100.0% / mypy                                |
| Files >200 / >350 / >400 / >900      | 123 / 17 / 15 / 0 (=)                                            | 14 / 0 / 0 / 0 (=)                           |
| Max CC / max nesting / noqa          | 15 / 4 / 22 (=)                                                  | 14 / 4 / 4 (=)                               |
| Shallow wrappers (audit AST)         | 218 (4.7%; `217 -> 218`)                                         | 49 (5.7%, =)                                 |
| Shallow wrappers (target's script)   | 253 / 4,657 (5.43%; was 252 / 4,618, 5.46%)                      | `NOT_MEASURED` (no script in the repository) |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                    | 0 / 0 / 5 (=)                                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                  | 0 / 5 / 0 (=)                                |
| Docstrings / `# why:` / other prose  | 9 / 1,004 / 3 (+15 `# why:`)                                     | 0 / 43 / 0 (=)                               |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                      | 11 / 5 (=)                                   |
| Import SCCs / unimported             | 1 / 0 (=)                                                        | 0 / 0 (=)                                    |
| Unpinned Actions / Docker FROM       | 0 / 0                                                            | 0 / 0                                        |
| Pending fragments files/rows; chrono | 1,086 / 11,915 (+18f / +197r); 0                                 | 300 / 2,708 (=); 16                          |
| Reverts / guardrail touches (w=50)   | 0 / 3 (=)                                                        | 0 / 2 (=)                                    |
| Touch-set precision                  | 0.947 (=)                                                        | 0.991 (=)                                    |
| EV error median / bug drag           | 11.91 / 23 (`12.06 -> 11.91`)                                    | 0.56 / 0                                     |
| Diff lines median                    | 477.0 (`481.0 -> 477.0`)                                         | 319.0 (=)                                    |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                         | 0.897959 (44/49) / 5 (= floor `5`)           |
| Duration median / tokens median      | 979.3 s / 158,092 (`n=86/616`; was 962.8 s / 151,173)            | 254.95 s / 84,217 (=)                        |
| Tool-call failure rate               | 0.0 (`0/525` calls; `10/584` executions)                         | 0.0 (`0/152` calls; `6/130` executions)      |
| Coordinator failures / top repeats   | 173 (`intent-scope` 59, `brief` 35, `overlap-scheduling` 25)     | (shared harness ledger)                      |
| `main` CI                            | green (`151` success, `35` cancelled, `0` failed since `03:41Z`) | green (no new runs)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`), `patch_to_verdict_latency_seconds`
(`0759`, `0829`), Coherence `target_shallow_wrapper_ratchet` (no script), HAC Stage 3 test rate on `6/6` window flows
(**0856**), and host sleep time (no record in any log, **0862**).

**Done well vs could be better:**

- **Done well:** `6/6` window flows reached all five stages and merged with `0` reverts. `main` passed every workflow
  after the sweep. `#703` reached first-iteration approval of its code with `0` churn iterations. Planning on opus took
  `~3 min`. Approval to merge fell to a median of `34.2 min`. The wrong-target check regression was found and fixed
  within an hour (`CF-0172`, `a6905f3`). `0` overlap or admission refusals came from the engine.
- **Could be better:** `~19.6` flow-hours lost to an unrecorded host sleep (`0862`, `0396`); a failed resume of an
  unpushed execution branch (`0861`); a `70 min` batch check that landed after the merge with a false red (`0864`);
  resolver turns of `~52 min` (`0460`); `5` quota-failed iterations (`84.7 min`, `0857`, `0858`); Stage 3 tests
  unmeasured (`0856`); Stage 4 ran `156-175 min` on three flows against a `120 min` budget, and Stage 5 overran its
  `10 min` budget on `3/6` flows.

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                              |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | ----------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)  | —   | HAC: **0531** (1 SCC), **0685**.                                                                      |
| 2   | Modularity & sizing           | 8.6 (=)          | 0.9 | **9.5** (=)  | —   | HAC: **0713** (253 wrappers by its own script), **0812**, **0746**, **0537**. COH: **0637**.          |
| 3   | Complexity & control flow     | **9.5** (=)      | —   | **9.6** (=)  | —   | HAC: 22 `noqa` remain.                                                                                |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)      | 0.1 | HAC: **0533**, **0223**, **0846** (in flight). COH: `11` `sys.exit`.                                  |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar.                                                                                          |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270**, **0794**.                                                                              |
| 7   | Verification & determinism    | 9.3 (=)          | 0.2 | **9.5** (=)  | —   | HAC: **0856** (in flight), **0759**; batch false red **0864**.                                        |
| 8   | Resilience & failure modes    | **9.5** (-0.1)   | —   | **9.6** (=)  | —   | HAC: **0862**, **0861**, **0396**, **0857**, **0858**, **0855**.                                      |
| 9   | Security & guardrails         | **9.6** (=)      | —   | **9.8** (=)  | —   | Process: `CF-0172` (wrapper check replayed against every intent before commit).                       |
| 10  | Observability & knowledge     | 8.7 (=)          | 0.8 | 8.0 (=)      | 1.5 | **0636** (`1,086` / `300` pending), **0412**, **0862** (sleep record), **0864** (failing ids in row). |
| 11  | Self-improvement efficacy     | 9.4 (=)          | 0.1 | 9.4 (=)      | 0.1 | HAC: **0844**, **0838**, **0791**. COH: **0847** (benchmark at floor).                                |
| 12  | Loop efficiency & economics   | 7.8 (-0.1)       | 1.7 | 8.6 (=)      | 0.9 | HAC: **0862**, **0864**, **0460**, **0856**, **0857**, **0858**, **0425**. COH: **0859**, **0853**.   |
|     | **Mean (12 aspects)**         | **9.09** (-0.02) |     | **9.33** (=) |     | At or above 9.5: HAC 3, 5, 8, 9; COH 1, 2, 3, 5, 7, 8, 9.                                             |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals. Reasons for the
deltas:

- HAC 8 (-0.1): a host sleep killed four flows with no exit record and no automatic recovery, and the first resume
  failed on an unpushed execution branch. On the other side, `#696`, `#697` and `#700` add CI-noise and posting retries,
  real resilience that is not exercised yet.
- HAC 12 (-0.1): the losses are `~19.6` flow-hours to the sleep, a `70 min` batch check that came after the merge,
  resolver turns with a median of `52.5 min`, and run totals with a median of `13,312 s` (`3.7 h`). Partly offset by
  opus planning at `~3 min` and approval to merge at `34.2 min`.
- Coherence: no commit and no flow in the window, so every score is unchanged.

HAC mean `109.1 / 12 = 9.092` (was `109.3 / 12 = 9.108`); COH `112.0 / 12 = 9.333`.

---

## 3. Per-step timing (`6` window HAC flows)

Format: `count / median / longest`. Runner: `claude-agent / claude-fable-5-2`, then `claude-opus-5-5` after the
spend-limit step-down (`02:09-02:50Z`). `#703` executed on opus.

| Step                                | Window flows                                                                                | Class                     |
| ----------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------- |
| Pre-flight (launch)                 | 6 / 12.4 s / 15.1 s (base green every time)                                                 | working                   |
| Stage 1 intent                      | 6 / 19.4 s / 23.0 s                                                                         | working                   |
| Stage 2 plan (fable)                | 6 / 826.3 s / 1,072.6 s                                                                     | working (`0425`)          |
| Stage 2 plan (opus, `05:57Z` flows) | 4 / 185.0 s / 215.7 s                                                                       | working                   |
| Stage 3 admission                   | 6 passed / 0 s wait                                                                         | —                         |
| Stage 3 execute                     | 6 / 2,545.9 s / 2,763.1 s (each includes a `900 s` test task that timed out)                | working (`0856`)          |
| Stage 4 review (approved)           | 6 / 7,293.4 s / 10,519.5 s (three over the `120 min` budget: `156.2`, `159.0`, `175.3 min`) | working + CI + quota      |
| Review iterations to approval       | `3`, `3`, `2`, `2`, `3`, `2` (`5` were quota failures)                                      | —                         |
| Quota-failed iteration              | 5 / 15.5 min / 23.6 min (`9.3`, `15.5`, `15.5`, `20.8`, `23.6`; total `84.7 min`)           | idle (`0857`, `0858`)     |
| Resolver turn                       | 8 / 52.5 min / 81.8 min (each ends in a `~1,073 s` full host suite)                         | working (`0460`)          |
| Resolver pre-push test failure      | 1 (`#699`, `test_sync_points` x4): 52.3 min turn lost, 2 dirty-tree resumes, `6 min` idle   | lost (`0855`, `CF-0170`)  |
| Opus review turn (reviewers)        | 6 / 17.4 min / 18.0 min                                                                     | working                   |
| Stage 5 calibrate                   | 6 / 629.5 s / 814.3 s (`3/6` over the `10 min` budget)                                      | working + CI              |
| Stage 5 final-head CI wait          | 6 / 9.3 min / 12.5 min                                                                      | waiting on CI (`#698`)    |
| Wrapper `verify`                    | 6 / 4.2 s / 4.5 s                                                                           | working                   |
| `holon-run` total (success)         | 6 / 13,311.8 s / 14,361.6 s                                                                 | mixed                     |
| Approval -> merge                   | 6 / 34.2 min / 54.9 min (`10.2`, `15.5`, `34.1`, `34.2`, `42.7`, `54.9`)                    | waiting on a human        |
| Batch readiness (combined check)    | 1 / ~70 min; rows at `06:01Z`, `52 min` after the merges                                    | lost (`0864`)             |
| Host sleep (`05:57Z` flows)         | 4 / ~4.9 h / ~4.9 h (Stage 3 from `06:01-06:04Z` to the `11:00Z` resume)                    | idle, unrecorded (`0862`) |

Split of the longest run (`#700`, `14,362 s`): Stages 1-2 `823 s`; Stage 3 `2,424 s` (of which `900 s` was the timed-out
test task); Stage 4 `10,520 s` = `20.8 min` quota-failed iteration + `50.8` and `66.4 min` resolver turns

- `18.4` and `16.9 min` opus review turns + CI waits; Stage 5 `593 s`.

**Not measured in these logs (`0412`):** the parts of each resolver turn (edit time against pre-push test time), the
content of the `900 s` Stage 3 test task, the host sleep (no log line, `0862`) and the batch check's own start and end
(`0864`).

---

## 4. Churn against the two gates (pipeline passes, consensus passes)

| Flow / PR                             | Commits | Review iterations | Made necessary by churn                                               |
| ------------------------------------- | ------- | ----------------- | --------------------------------------------------------------------- |
| `noise-rerun-after-run-ends` `#696`   | 15      | 3                 | 1 quota iteration on fable after the step-down (`15.5 min`, `0858`)   |
| `base-ci-capacity-rerun` `#697`       | 16      | 3                 | 1 quota iteration (`15.5 min`)                                        |
| `s5-first-gate-defers-ci-wait` `#698` | 16      | 2                 | 1 quota iteration (`9.3 min`)                                         |
| `ci-wait-queue-run-seconds` `#699`    | 18      | 2                 | 1 quota iteration (`23.6 min`); 1 failed resolver turn and 2 resumes  |
| `posting-transient-retry` `#700`      | 18      | 3                 | 1 quota iteration (`20.8 min`); 1 real second-round finding (`R3-F1`) |
| `admission-check-dry-run` `#703`      | 16      | 2                 | none                                                                  |

Each PR has `9-11` bookkeeping commits (intent, plan, review ledger rows, sync, calibration) against `4-7` code commits.
The real findings were mostly nits (`1` important across the window), yet each took a `~52 min` resolver turn. That is
the largest remaining cost that a defect in the change actually made necessary (`0460`).

**Coordinator failures `CF-0171`-`CF-0172` and the facts given in the brief:**

| Item                      | Category / cost                                                                            | Rule held? / bean                                                           |
| ------------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| `CF-0171`                 | `overlap-scheduling` (25th row): false overlap from a stale refused-launch worktree, 1 min | wrapper fix **0860**                                                        |
| `CF-0172`                 | `verification`: wrong-target check refused the 0826 resume, about 10 min                   | fixed in `a6905f3`; replay rule recorded                                    |
| Host sleep `06:05-11:00Z` | no CF row; `~19.6` flow-hours, every subagent                                              | 0818's hold is AC-only; **0862**, **0396**                                  |
| Fortinet TLS              | images rebuilt over a tethered network                                                     | **0646** (in progress since `2026-12-01`, extended); **0856** for the tests |
| Batch readiness `70 min`  | verdict after the merges, false red                                                        | **0864** (new); **0838** records the row automatically but not faster       |

Repeats: `overlap-scheduling` is now `25` rows, but `CF-0171` has an engine bean (`0860`), so no new rule is needed.
`CF-0172` repeats the pattern of `CF-0168`/`CF-0169`: a harness change reached live flows without a replay against every
queued intent. Its rule is recorded. If it happens again, the replay should become a test in `tests/test_flow_target.py`
that loads every `todo/intent-*.json`.

---

## 5. Remediation matrix

| Bean     | Status            | Aspect / area          | Evidence in this window                                                                               |
| -------- | ----------------- | ---------------------- | ----------------------------------------------------------------------------------------------------- |
| **0862** | new               | 8, 10, 12 / host sleep | 4 flows dead `06:0xZ-11:00Z`, no exit record; `caffeinate -i -s` AC-only                              |
| **0864** | new               | 7, 10, 12 / readiness  | combined check `~70 min`, rows `06:01Z` after merges at `05:09Z`; false red, no failing ids           |
| **0861** | new (other agent) | 8 / Stage 3 resume     | `hac-tests-npm-offline`: `invalid reference refs/remotes/origin/...`; audit duplicate `0863` scrapped |
| **0396** | extended          | 8, 12 / supervisor     | every wrapper died with its subagent during the sleep                                                 |
| **0460** | extended          | 12 / resolver          | 8 resolver turns, median `52.5 min`, each with a `~1,073 s` full host suite                           |
| **0425** | extended          | 12 / model choice      | plan: opus `185.0 s` median against fable `826.3 s`                                                   |
| **0646** | extended          | 9, 12 / image build    | Fortinet TLS still re-signs `registry.npmjs.org`; images rebuilt over a tethered network              |
| **0856** | in flight         | 7, 12 / Stage 3 tests  | `6/6` window flows: `test task timed out after 900 seconds`                                           |
| **0857** | in flight         | 8, 12 / quota          | 5 quota-failed iterations, `84.7 min`                                                                 |
| **0858** | in flight         | 8, 12 / step-down      | `#696` back on fable at `03:26:51Z` after the `02:25:16Z` step-down                                   |
| **0855** | open              | 8 / wrapper            | `#699` resolver pre-push failure misread as quota, 2 dirty-tree resumes                               |

_(Merged in window: `#698` (`0383`), `#696` (`0843`), `#697` (`0842`), `#699` (`0829`), `#700` (`0424`), `#703`
(`0545`); post-merge bookkeeping by another agent. This audit edited no bean other than those listed above.)_

---

## 6. Examined and Found in Order

- `0` reverts, `0` `--skip-review`, `0` bare `except`, `0` unpinned Actions or Docker `FROM`, `100.0%` return-typed, `0`
  test files over `900` lines, `0` docstring growth, `0` new import cycles.
- `0` engine overlap or admission refusals in `6` window flows; `#703` adds a read-only admission dry run.
- Stage 5 re-verified CI on the final head and carried over approval by PR-own fingerprint on `6/6` flows. `main` never
  moved under a flow in Stage 5. The `9.3 min` final-head wait is the case `#698` (merged `03:42Z`) addresses for later
  flows.
- The spend-limit step-down held on `5/6` flows. The exception is the known `0858` case.
- The wrapper's pre-flight is `12.4 s` median and resumes take `5-6 s`.
- `a6905f3` fixed the false refusal of `CF-0172` before any further resume was lost.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total | Open tasks |
| ---------------------- | --------------------- | ----------- | -------- | -------------- | ---------- |
| `2026-12-08T22:10:34Z` | `holon-agentic-coder` | `bc9eec7d9` | 0.836735 | 41 / 49        | 8          |
| `2026-12-08T22:10:34Z` | `holon-coherence`     | `c58132cf8` | 0.836735 | 41 / 49        | 8          |
| `2026-12-09T03:41:32Z` | `holon-agentic-coder` | `bbf2d2213` | 0.836735 | 41 / 49        | 8          |
| `2026-12-09T03:41:32Z` | `holon-coherence`     | `95b68f27f` | 0.897959 | 44 / 49        | 5          |
| `2026-12-09T11:01:04Z` | `holon-agentic-coder` | `9011e8961` | 0.836735 | 41 / 49        | 8          |
| `2026-12-09T11:01:04Z` | `holon-coherence`     | `95b68f27f` | 0.897959 | 44 / 49        | 5          |

Full series: `uv run python .agents/skills/ecosystem_audit/scripts/held_out_history.py todo docs`.
