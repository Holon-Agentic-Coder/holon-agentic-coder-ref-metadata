# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T14-37-43Z)

**Trigger:** fifth-merge self-improvement audit, run by the maintainer through the ecosystem-audit skill. `5` merges
since the `2026-12-09T12:42:32Z` report
([ecosystem-audit-report-2026-12-09T12-42-32Z.md](ecosystem-audit-report-2026-12-09T12-42-32Z.md)): HAC `#712`
(`13:04:46Z`, PR title names the slice, `0603`), `#714` (`13:05:04Z`, first push survives a prune, `0861`), `#717`
(`13:51:11Z`, timing-gate rerun judges PR-own paths, `0428`), `#715` (`14:01:38Z`, one adoption line on a Stage 3
resume, `0861`), `#713` (`14:01:56Z`, resolver skips tests on docs-only turns, `0460`). Coherence: no merge (`95b68f27f`
unchanged).\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` with `NPM_CONFIG_OFFLINE=true`, in
script-managed throwaway detached worktrees at `origin/main` (`HAC e66753a8b`, `COH 95b68f27f`, re-read with
`git ls-remote`; never `apps/*/main`). JSON snapshot `todo/ecosystem-audit-report-2026-12-09T14-37-43Z.json`, diffed
against `todo/ecosystem-audit-report-2026-12-09T12-42-32Z.json`. This hand-written report replaces the script's Markdown
at the same timestamp (`0830`). Flow timing comes from the five window logs
(`todo/flow-hac-{pr-title-names-the-slice,first-push-survives-prune,resolver-docs-skip-tests,resume-one-adoption-line,timing-rerun-pr-own-paths}.log`),
the logs of the later launches, GitHub check runs and run attempts on every PR head and `main` push, the PR timelines
(merge-queue events), the `main` rulesets, and `coordinator-failures.jsonl` (`CF-0175`, `CF-0176` reviewed). Target
`9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **`main` is green at `e66753a8b`, but only after two hand reruns.** `build (macos-latest)` of `Run Make` was cancelled
  after 15 min with no runner and `0` steps three times in 32 min (`852bee08` once, `e66753a8` twice). The `852bee08`
  run stays red. `#716`'s macOS shard was cancelled the same way after 22 min (new **0872**).
- **`#713` was merged before its Stage 5 finished.** Stage 4 printed `The PR is ready for the maintainer to merge` at
  `13:48:53Z`; the PR was queued at `14:01:47Z` and the merge queue (no required checks) merged it 9 s later, `81 s`
  before Stage 5 recorded `final head CI: success`. PRs are opened non-draft, so a PR in Stage 5 looks finished (new
  **0871**; `0866` extended).
- **`preflight:runner-image` works (`0696` delivered).** One rebuild in the window (`55.7 s`, on `0449`'s resume at
  `14:31:35Z` after `#713`/`#715`), then `6` launches matched in `0.1-0.4 s`. `0` stale-image refusals since it landed
  (three in the previous window).
- **`CF-0175` cost what it predicted.** `0449` was launched before the drafter's full suite on its prototype: Stage 3
  failed after `2,897 s` on an out-of-touch-set edit, re-planned, then Stage 4 halted after `40.5 min` on a resolver
  edit outside the scope. The rule is in the ledger but nothing enforces it (`0775` extended).
- **`CF-0176`: the launch brief kept preconditions the wrapper now handles** (`main` green, a hard-coded base sha, stop
  on image mismatch); two drivers stopped, `~30 min` of slot time (`0580` extended).
- **Stage 5 failed closed on a capacity cancel** (`#716`): it re-triggered a cancelled run while another job was still
  running, GitHub refused, and the flow stopped for `13.4 min` until a hand resume (`0843` extended to the Stage 5
  path).
- **3/5 PRs reached `0/0/0` at iteration 1** (was 4/5). `#713` took 4 iterations (`79 min` of Stage 4), one of them
  partly for a timing-gate red sent to the resolver as a finding (`0439` extended).

---

## 1. Metrics (current vs `2026-12-09T12-42-32Z`)

| Metric                               | `holon-agentic-coder@e66753a8b`                          | `holon-coherence@95b68f27f`                  |
| ------------------------------------ | -------------------------------------------------------- | -------------------------------------------- |
| Non-test files / LOC                 | 506 / 74,709 (+1 / +186)                                 | 119 / 14,410 (=)                             |
| Test files / LOC / tests             | 569 / 155,892 / 7,120 (+3 / +451 / +29)                  | 110 / 28,925 / 1,489 (=)                     |
| Return-typed / typechecker           | 100.0% / mypy                                            | 100.0% / mypy                                |
| Files >200 / >350 / >400 / >900      | 123 / 17 / 15 / 0 (=)                                    | 14 / 0 / 0 / 0 (=)                           |
| Max CC / max nesting / noqa          | 15 / 4 / 22 (=)                                          | 14 / 4 / 4 (=)                               |
| Shallow wrappers (audit AST)         | 221 (4.8%; +1)                                           | 49 (5.7%, =)                                 |
| Shallow wrappers (target's script)   | 256 / 4,688 (5.46%; was 255 / 4,672; ceiling 310)        | `NOT_MEASURED` (no script in the repository) |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                            | 0 / 0 / 5 (=)                                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                          | 0 / 5 / 0 (=)                                |
| Docstrings / `# why:` / other prose  | 9 / 1,011 / 3 (+5 `# why:`)                              | 0 / 43 / 0 (=)                               |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                              | 11 / 5 (=)                                   |
| Import SCCs / unimported             | 1 / 0 (=)                                                | 0 / 0 (=)                                    |
| Unpinned Actions / Docker FROM       | 0 / 0                                                    | 0 / 0                                        |
| Required status checks on `main`     | **none**; merge queue active, waits on no check          | **none**; merge queue active                 |
| Pending fragments files/rows; chrono | 1,125 / 12,169 (+15f / +118r); 0                         | 300 / 2,708 (=); 16                          |
| Reverts / guardrail touches (w=50)   | 0 / 3 (=)                                                | 0 / 2 (=)                                    |
| Touch-set precision                  | 0.948 (=)                                                | 0.991 (=)                                    |
| EV error median / bug drag           | 11.72 / 23 (`11.77 -> 11.72`)                            | 0.56 / 0                                     |
| Diff lines median                    | 454.0 (`465.0 -> 454.0`)                                 | 319.0 (=)                                    |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                 | 0.897959 (44/49) / 5 (= floor `5`)           |
| Duration median / tokens median      | 982.35 s / 182,310 (`n=99/629`; was 990.9 s / 170,879)   | 254.95 s / 84,217 (=)                        |
| Tool-call failure rate               | 0.0 (`0/525` calls; `10/597` executions)                 | 0.0 (`0/152` calls; `6/130` executions)      |
| Coordinator failures                 | 177 (+2: `CF-0175` readiness-check, `CF-0176` brief)     | (shared harness ledger)                      |
| `main` CI                            | green at `e66753a8b` after 2 hand reruns; `852bee08` red | green (no new runs)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`; two timing-gate reds of
`Workspace survival` in the window are the nearest evidence), `patch_to_verdict_latency_seconds` (`0759`), Coherence
`target_shallow_wrapper_ratchet` (no script), per-reviewer turn time (`0867`, flow in flight), and macOS runner queue
time on `main` pushes (read by hand from run attempts here; **0872**).

**Done well vs could be better:**

- **Done well:** five merges with `0` reverts; the stale-image refusal is gone (`0696`); two resilience fixes merged
  (`#714` first push survives a prune, `#715` resume adoption); the engine run lock refused a duplicate resume of a live
  flow; Stage 5 on flows with no `main` sync took `170-203 s`; concurrent review iterations were `5.1-13.2 min` (was
  `~17.5 min`).
- **Could be better:** a PR can be merged mid-Stage 5 (`0871`, `0866`); `main` red from macOS capacity needs hand reruns
  (`0872`); a capacity cancel ends Stage 5 (`0843`); a ledger rule broken the same day it was written (`CF-0175`,
  `0775`); briefs drift behind the wrapper (`CF-0176`, `0580`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                                  |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | --------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)  | —   | HAC: **0531** (1 SCC), **0685**.                                                                          |
| 2   | Modularity & sizing           | 8.6 (=)          | 0.9 | **9.5** (=)  | —   | HAC: **0713** (256 wrappers by its own script, ceiling 310), **0812**, **0746**, **0537**. COH: **0637**. |
| 3   | Complexity & control flow     | **9.5** (=)      | —   | **9.6** (=)  | —   | HAC: 22 `noqa` remain.                                                                                    |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)      | 0.1 | HAC: **0533**, **0223**. COH: `11` `sys.exit`.                                                            |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar.                                                                                              |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)      | 0.1 | HAC: **0270**, **0794**.                                                                                  |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: **0759**, **0439**, **0864**.                                                                        |
| 8   | Resilience & failure modes    | **9.6** (=)      | —   | **9.6** (=)  | —   | HAC: **0843** (Stage 5 path), **0872**, **0865**, **0390**.                                               |
| 9   | Security & guardrails         | 9.4 (=)          | 0.1 | **9.6** (=)  | —   | Both: **0866**/**0869**/**0870** (required checks on the queue), **0871** (draft until Stage 5 ends).     |
| 10  | Observability & knowledge     | 8.7 (=)          | 0.8 | 8.0 (=)      | 1.5 | **0636** (`1,125` / `300` pending), **0412**, **0867**.                                                   |
| 11  | Self-improvement efficacy     | 9.4 (+0.1)       | 0.1 | 9.4 (=)      | 0.1 | HAC: **0775** (CF-0175 check), **0580** (CF-0176), **0844**, **0838**. COH: **0847**.                     |
| 12  | Loop efficiency & economics   | 7.8 (=)          | 1.7 | 8.6 (=)      | 0.9 | HAC: **0383**, **0843**, **0872**, **0829**, **0439**, **0775**. COH: **0859**, **0853**.                 |
|     | **Mean (12 aspects)**         | **9.09** (+0.01) |     | **9.32** (=) |     | At or above 9.5: HAC 3, 5, 8; COH 1, 2, 3, 5, 7, 8, 9.                                                    |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals. Reasons:

- HAC 6 (=): the new code is small private modules behind existing entry points (`entrypoint/resolver_doc_only.py`,
  `flow/github/ci_final_head_rerun.py` changes); no new registry and no new duplication.
- HAC 7 (=): Stage 3 measured tests on every window flow (`14,619` passed on `#713`). The `Workspace survival` timing
  gate went red twice on runner load (`506 s` against a `334 s` median); one was rerun as noise (`#715`), the other went
  to the resolver (`#713`). Flakiness is still `NOT_MEASURED` (`0759`).
- HAC 8 (=): gains (`#714`, `#715`, the run lock refusing a duplicate resume, `0696`'s rebuild-or-wait) balance a new
  failure: Stage 5 failed closed on a capacity cancel that a wait-then-rerun would have absorbed (`0843`), and `main`
  needed hand reruns (`0872`).
- HAC/COH 9 (=): `0` guardrail loosening and `0` `--skip-review`. Both repositories now merge through a queue, but the
  queue waits on no check, and `#713` was merged `81 s` before its final-head CI verdict (`0866`, `0871`). The gap was
  scored last time.
- HAC 10 (=): pending fragments `+15` files. The new `runner-image` lines record the image source commit and the host
  engine commit on every launch, which is good provenance; the review container log is still buffered (`0867` in
  flight).
- HAC 11 (+0.1): the three-audit-old recommendation (`0696`) landed and removed its failure (`0` refusals since). EV
  error `11.77 -> 11.72`. Against: `CF-0175` was broken by the coordinator in the same hour it was written, and
  `CF-0176` shows briefs lagging the wrapper. Both need checks, not more rule text.
- HAC 12 (=): Stage 5 median `828.5 -> 655.3 s` and review iterations `17.1 -> 8.5 min` median. Against: Stage 4 median
  `1,090 -> 1,195 s`, first-iteration consensus `4/5 -> 3/5`, `0449` lost `48.3 min` of Stage 3 and `40.5 min` of Stage
  4 to `CF-0175`, `#716` lost `~35 min` to the Stage 5 capacity cancel, and `main` lost `32 min` to macOS capacity.
- Coherence: no commit; the flow `coh-workflows-run-on-merge-queue` (`0870`) is in flight. No score moves.

HAC mean `109.1 / 12 = 9.092` (was `109.0 / 12 = 9.083`). COH `111.8 / 12 = 9.317` (=).

---

## 3. Per-step timing (`5` window HAC flows; seconds)

| Step                           | pr-title (`#712`) | first-push (`#714`) | resolver-docs (`#713`) | resume-adoption (`#715`)   | timing-rerun (`#717`)           | Count / median / longest |
| ------------------------------ | ----------------- | ------------------- | ---------------------- | -------------------------- | ------------------------------- | ------------------------ |
| Pre-flight                     | 15.6              | 16.5                | 16.0                   | 12.6 (+13.2 refused)       | 12.8 (+218.8 refused, +7.1 dup) | 5 / 15.6 / 16.5          |
| S1 intent                      | 16.4              | 22.4                | 17.0                   | 17.1                       | 18.0                            | 5 / 17.1 / 22.4          |
| S2 plan (opus)                 | 121.8             | 165.7               | 164.6                  | 108.7                      | 158.5                           | 5 / 158.5 / 165.7        |
| S3 execute                     | 635.7             | 677.7               | 673.7                  | 958.5                      | 1,081.1                         | 5 / 677.7 / 1,081.1      |
| S4 review (stage)              | 522.0             | 615.0               | 4,736.2                | 2,494.3                    | 1,195.1                         | 5 / 1,195.1 / 4,736.2    |
| S4 review iterations (min)     | 5.2               | 5.1                 | 6.2, 12.6, 13.2, 5.3   | 8.6, 11.2                  | 8.5                             | 9 / 8.5 / 13.2           |
| S4 resolver turns (min)        | —                 | —                   | 13.0, 13.3, 11.4       | 13.0                       | —                               | 4 / 13.0 / 13.3          |
| S4 CI wait after reviewers     | 178.8             | 277.2               | 180.2 (iter 4)         | 82.1 + 394.0 (noise rerun) | 441.8 + 180.1 (macOS rerun)     | 5 / 277.2 / 621.9        |
| S5 calibrate (stage)           | 202.6             | 169.7               | 870.8                  | 655.3                      | 1,046.3                         | 5 / 655.3 / 1,046.3      |
| S5 final-head CI wait          | 131.7             | 97.7                | 812                    | 596.7                      | 960.6                           | 5 / 596.7 / 960.6        |
| S4 approval to merge (min)     | 27.4              | 24.7                | 13.1                   | 20.1                       | 28.5                            | 5 / 24.7 / 28.5          |
| Flow end to merge (min)        | 24.0              | 21.8                | -1.5 (merged first)    | 9.1                        | 11.1                            | 5 / 11.1 / 24.0          |
| Hung `docker run` client exits | 1                 | 1                   | 5                      | 3                          | 2                               | 5 / 2 / 5                |

Wall time per flow in each stage, split by cause:

- Working (agent turns): S1-S3, the review iterations and the four resolver turns (`11.4-13.3 min` each).
- Waiting on CI: Stage 4 `82-622 s` after the reviewers; Stage 5 `98-961 s`. Flows with no `main` sync since approval
  (`#712`, `#714`) waited `98-132 s`; the three that synced waited `597-961 s` on a head whose PR-own diff the
  fingerprint carried over (`0383`).
- Waiting on another flow: `0`. Admission found no overlap on all window launches.
- Waiting on a human: approval to merge, median `24.7 min`.
- Idle: `#716` (outside the window, open) sat stopped `13.4 min` after its Stage 5 capacity failure (`0843`).

Launch overhead: two launches were still refused at `12:38:20Z` on the stale image (counted by the last audit); a
duplicate wrapper RESUME of the live `0428` flow at `13:02:30Z` was refused by the engine lock after `7.1 s` (`0390`).
After `preflight:runner-image` landed: one rebuild (`55.7 s`) and `6` matches (`0.1-0.4 s`), `0` refusals.

## 4. Churn against the two gates (pipeline passes, consensus passes)

| PR     | Review iterations | Churn iterations                            | Heads with CI | Churn CI                                                         |
| ------ | ----------------- | ------------------------------------------- | ------------- | ---------------------------------------------------------------- |
| `#712` | 1                 | 0                                           | 2             | 0 (final head ahead only by ledger commits)                      |
| `#714` | 1                 | 0                                           | 2             | 0                                                                |
| `#713` | 4                 | 0.5 (iteration 3 also carried a timing red) | 6             | 2 (one superseded head cancelled; final head after sync, `0383`) |
| `#715` | 2                 | 0                                           | 4             | 3 (superseded head; timing-gate noise rerun; final after sync)   |
| `#717` | 1                 | 0                                           | 3             | 3 (superseded head; macOS rerun; final after sync)               |

## 5. Pipeline and coordination review (brief items)

- **`CF-0175` (launch before a prototype full suite):** confirmed costly. `0449`: Stage 3 `failed` at `13:39:29Z` after
  `2,897 s` (`loop_iteration.py` outside the touch set), re-plan `180.9 s`, Stage 4 halted at `14:31:08Z` after
  `40.5 min` on `tests/test_review_dispatch.py` outside the scope, resumed at `14:31:35Z`. `0865` (`#716`) did not hit
  its predicted `lazy_exports` change; its stop was the capacity cancel. Check proposed on `0775`.
- **`CF-0176` (brief preconditions stale after `preflight:runner-image`):** the wrapper now rebuilds or waits on the
  image and waits on base CI, so the brief should carry neither. Proposed on `0580`: derive brief preconditions from the
  wrapper and resolve the base sha at launch.
- **Runner-image step:** did any launch rebuild or wait? Yes, once: `0449`'s resume found the image built from
  `9378c53d` against host engine `e66753a8`, took the rebuild lock at once, rebuilt in `55.2 s` and re-checked; the five
  launches after it matched. No launch waited on another's rebuild in the window.
- **Required checks:** both rulesets have `merge_queue` (`ALLGREEN`, `min_entries_to_merge_wait_minutes: 5`, but every
  window PR left the queue in `9-18 s`) and no `required_status_checks`; no workflow on either `main` runs on
  `merge_group`. `0869`/`0870` flows are in flight; `0866` holds the ruleset change.
- **`#713` merged before its Stage 5 finished:** see headline; new **0871**.
- **macOS build cancelled before a runner on `main`:** three cancels (`852bee08` attempt 1; `e66753a8` attempts 1 and 2,
  the second a hand rerun), each exactly 15 min with `runner_name` empty and `0` steps; attempt 3 passed in 15 s. New
  **0872**.

## 6. Remediation matrix

| Rank | Bean     | Kind     | Change                                                                                             | Expected gain                                    |
| ---- | -------- | -------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| 1    | **0871** | **new**  | Flow PR is a draft until Stage 5 records a green final head and pushes the calibration             | No merge mid-Stage 5                             |
| 2    | **0866** | extended | Required checks on the merge queue (after `0869`/`0870`)                                           | Queue waits on CI                                |
| 3    | **0775** | extended | `launch_readiness` refuses an intent with no full-suite result on its prototype at the current sha | `~90 min` lost on `0449`                         |
| 4    | **0843** | extended | Wait for the run to complete before re-triggering a cancelled job, in Stage 4 and Stage 5          | `~35 min` on `#716`; no hand resume              |
| 5    | **0872** | **new**  | Auto-rerun a main-push job cancelled with no runner; capacity red is not a failed `main`           | `~32 min` red `main`, two hand reruns            |
| 6    | **0580** | extended | Brief preconditions derived from the wrapper; base sha resolved at launch                          | `~30 min` of slot time (`CF-0176`)               |
| 7    | **0383** | extended | No full CI wait on a Stage 5 head whose PR-own diff is unchanged                                   | `8-14 min` on `3/5` flows                        |
| 8    | **0439** | extended | A timing-gate-only red is noise whatever the verdict; it never reaches the resolver                | Part of one resolver turn and iteration (`#713`) |
| 9    | **0390** | extended | Wrapper reads the run lock before preflight and exits with one line                                | Clean logs; `~7 s` per duplicate                 |

## 7. Examined and Found in Order

- `#712`-`#717`: `3/3` approved `0/0/0` on the final iteration; calibration in every PR diff; final-head CI green on all
  five (`#713` green `81 s` after its merge).
- `0696` delivered: `preflight:runner-image` records the image and engine commits and rebuilt once under a lock.
- The engine run lock refused a second runner on a live checkpoint (`0428`, `13:02:37Z`).
- Review iterations under concurrency were `5.1-13.2 min` against `16.8-18.1 min` in the last window.
- The shallow-wrapper count rose by `1` (`255 -> 256`), within the target's ceiling of `310` (`0713`).
- PR titles now name the slice (`#712`, `0603` slice 1); the PR-body slice is in flight.

## 8. Held-Out pass@1 History (latest snapshots)

| Audit (UTC)          | Repo                | pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | ------------------- | -----: | -------------: | ---------------------- |
| 2026-12-09T11:58:40Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T11:58:40Z | holon-coherence     |  0.898 |          44/49 | `##################..` |
| 2026-12-09T12:42:32Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T12:42:32Z | holon-coherence     |  0.898 |          44/49 | `##################..` |
| 2026-12-09T14:37:43Z | holon-agentic-coder |  0.837 |          41/49 | `#################...` |
| 2026-12-09T14:37:43Z | holon-coherence     |  0.898 |          44/49 | `##################..` |

The full series is in the JSON snapshots (`todo/ecosystem-audit-report-*.json`).
