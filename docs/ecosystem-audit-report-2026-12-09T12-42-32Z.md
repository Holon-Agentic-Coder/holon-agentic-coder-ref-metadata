# Holon Ecosystem Architecture & Source-Code Audit (2026-12-09T12-42-32Z)

**Trigger:** fifth-merge self-improvement audit. `5` merges since the `2026-12-09T11:58:40Z` entry
([ecosystem-audit-report-2026-12-09T11-58-40Z.md](ecosystem-audit-report-2026-12-09T11-58-40Z.md)): HAC `#709`
(`12:25:21Z`, a role container that exits `125` is retried in place), `#707` (`12:25:39Z`, hermetic tests run with
`NPM_CONFIG_OFFLINE`), `#708` (`12:25:57Z`, Stage 5 budget leaves out external CI waits), `#710` (`12:26:15Z`, Stage 5
CI wait lines name the slowest check), `#711` (`12:26:33Z`, a review iteration ends at once when every reviewer stops on
quota). Coherence: no merge (`95b68f27f` unchanged).\
**Method:** one run of `ecosystem_audit.py --out-dir docs --snapshot-dir todo` with `NPM_CONFIG_OFFLINE=true`, in
script-managed throwaway detached worktrees at `origin/main` (`HAC fb5e8073b`, `COH 95b68f27f`, re-read with
`git ls-remote`; never `apps/*/main`). JSON snapshot `todo/ecosystem-audit-report-2026-12-09T12-42-32Z.json`, diffed
against `todo/ecosystem-audit-report-2026-12-09T11-58-40Z.json`. This hand-written report replaces the script's Markdown
at the same timestamp (`0830`). Flow timing comes from the five window logs
(`todo/flow-hac-{tests-npm-offline,s5-budget-excludes-ci-wait,role-exit125-retry-in-place,s5-ci-wait-slowest-check,quota-ensemble-ends-early-v2}.log`),
the logs of the six later launches, GitHub check runs on every approved and final head, the `main` rulesets of both
repositories, and `coordinator-failures.jsonl` (`175` rows; `CF-0174` reviewed). Target `9.5+ / 10` per aspect
(advisory).

---

## 0. Headline

- **`main` is green**: `fb5e8073b` passed all `7` workflows (`12:26:34-12:37:56Z`). `0` reverts in the `50`-commit
  window.
- **4/5 PRs reached 3/3 approval at iteration 1 with `0/0/0` findings.** `#707` took two: one Testing nit at iteration 1
  (a test that should skip, not fail, when no Prettier resolves), fixed by the resolver in `18.8 min`, of which
  `~11 min` was the full `uv run task test` run for a one-test change (`0460`).
- **Stage 3 measured tests on 5/5 window flows** (rate `1.0`, `14,584-14,594` tests) and on the `3` later flows: the
  `0856` gap is closed.
- **Stage 5 overran its 10 min budget on 5/5** (median `13.7 min`, longest `21.3 min`). Each overrun was one deferred CI
  wait on the final head (`10.3-20.3 min`) after a sync of `main` that left the PR-own diff unchanged. Stage 5's own
  work took `30-60 s`. `#708` now leaves that wait out of the budget, but the wait is still there (`0383`, extended).
  Two of the waits were set by a macOS shard that queued `~12 min` (`0829`, extended).
- **Review iterations were 2.3x slower with five flows in Stage 4 at once**: `16.8-18.1 min` against `7.4 min` for the
  one iteration that ran alone. A `3`-line scoped review took as long as a full one. The review container prints its
  whole log at exit under one timestamp, so the cause cannot be read (new **0867**).
- **`#707` was merged at `12:25:39Z` while `unit (macos-latest, shard 1 of 2)` on its head was still running** (finished
  green at `12:26:09Z`). Neither repository has a `required_status_checks` rule on `main`, and no batch-ready verdict
  was recorded for the sweep (new **0866**; `0864` extended).
- **Three launches were refused at pre-flight at `12:38:20Z`** (`0865`, `0861`, `0428`). The image was built from
  `f1b8ee97f` and the host engine was at `fb5e8073b`. `0428` first spent `209.4 s` in `preflight:base-ci`. `CF-0174`
  repeats `CF-0143`/`CF-0144` (2026-12-05): the rule written in the ledger did not prevent it. `0696` is extended, and
  the audit recommends making it high priority.

---

## 1. Metrics (current vs `2026-12-09T11-58-40Z`)

| Metric                               | `holon-agentic-coder@fb5e8073b`                                                   | `holon-coherence@95b68f27f`                  |
| ------------------------------------ | --------------------------------------------------------------------------------- | -------------------------------------------- |
| Non-test files / LOC                 | 505 / 74,523 (+2 / +156)                                                          | 119 / 14,410 (=)                             |
| Test files / LOC / tests             | 566 / 155,441 / 7,091 (+5 / +679 / +30)                                           | 110 / 28,925 / 1,489 (=)                     |
| Return-typed / typechecker           | 100.0% / mypy                                                                     | 100.0% / mypy                                |
| Files >200 / >350 / >400 / >900      | 123 / 17 / 15 / 0 (=)                                                             | 14 / 0 / 0 / 0 (=)                           |
| Max CC / max nesting / noqa          | 15 / 4 / 22 (=)                                                                   | 14 / 4 / 4 (=)                               |
| Shallow wrappers (audit AST)         | 220 (4.8%; +2: `dispatch.dispatch`, `stage5_ci_budget._excluded_ci_wait_seconds`) | 49 (5.7%, =)                                 |
| Shallow wrappers (target's script)   | 255 / 4,672 (5.46%; was 253 / 4,660; ceiling 310)                                 | `NOT_MEASURED` (no script in the repository) |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                                                                     | 0 / 0 / 5 (=)                                |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                                                   | 0 / 5 / 0 (=)                                |
| Docstrings / `# why:` / other prose  | 9 / 1,006 / 3 (+3 `# why:`)                                                       | 0 / 43 / 0 (=)                               |
| `sys.exit` / direct env reads        | 61 / 75 (=)                                                                       | 11 / 5 (=)                                   |
| Import SCCs / unimported             | 1 / 0 (=)                                                                         | 0 / 0 (=)                                    |
| Unpinned Actions / Docker FROM       | 0 / 0                                                                             | 0 / 0                                        |
| Required status checks on `main`     | **none** (ruleset has no `required_status_checks`)                                | **none**                                     |
| Pending fragments files/rows; chrono | 1,110 / 12,051 (+15f / +87r); 0                                                   | 300 / 2,708 (=); 16                          |
| Reverts / guardrail touches (w=50)   | 0 / 3 (=)                                                                         | 0 / 2 (=)                                    |
| Touch-set precision / recall         | 0.948 / 0.914 (`0.913 -> 0.914`)                                                  | 0.991 (=)                                    |
| EV error median / bug drag           | 11.77 / 23 (`11.84 -> 11.77`)                                                     | 0.56 / 0                                     |
| Diff lines median                    | 465.0 (`471.0 -> 465.0`)                                                          | 319.0 (=)                                    |
| Held-out pass@1 / open tasks         | 0.836735 (41/49) / 8 (=)                                                          | 0.897959 (44/49) / 5 (= floor `5`)           |
| Duration median / tokens median      | 990.9 s / 170,879 (`n=94/624`; was 984.2 s / 162,056)                             | 254.95 s / 84,217 (=)                        |
| Tool-call failure rate               | 0.0 (`0/525` calls; `10/592` executions)                                          | 0.0 (`0/152` calls; `6/130` executions)      |
| Coordinator failures                 | 175 (+1: `CF-0174` `readiness-check`, a repeat)                                   | (shared harness ledger)                      |
| `main` CI                            | green (`fb5e8073b` `7/7` success)                                                 | green (no new runs)                          |

_(The script's auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged, out of scope for beans.)_

Explicit `NOT_MEASURED`: `context_compaction_loss`, `test_flakiness_rate` (`0759`), `patch_to_verdict_latency_seconds`
(`0759`), Coherence `target_shallow_wrapper_ratchet` (no script), per-reviewer turn time and the cause of slow
concurrent review iterations (**0867**, `0412`), and the sleep time of flows that died (`0862`).

**Done well vs could be better:**

- **Done well:** four PRs with first-iteration consensus and `0` findings, one real nit fixed in one round, `main`
  green, Stage 3 test measurement on every flow, and two resilience fixes merged (`#709` exit-`125` retry in place,
  `#711` quota ensemble ends early). Stage 3 admission refused `0` of `8` launches.
- **Could be better:** Stage 5 still runs one full CI on a head with an unchanged PR-own diff (`0383`). Concurrent
  reviews are slow and cannot be diagnosed (`0867`). `main` has no required checks (`0866`). A refusal already in the
  ledger happened again on a stale image (`0696`). Every flow had `4` hung client exits (`0865`).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                  |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | --------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 9.0 (=)          | 0.5 | **9.6** (=)      | —   | HAC: **0531** (1 SCC), **0685**.                                                                          |
| 2   | Modularity & sizing           | 8.6 (=)          | 0.9 | **9.5** (=)      | —   | HAC: **0713** (255 wrappers by its own script, ceiling 310), **0812**, **0746**, **0537**. COH: **0637**. |
| 3   | Complexity & control flow     | **9.5** (=)      | —   | **9.6** (=)      | —   | HAC: 22 `noqa` remain.                                                                                    |
| 4   | Clean code & idiomatic Python | 8.9 (=)          | 0.6 | 9.4 (=)          | 0.1 | HAC: **0533**, **0223**. COH: `11` `sys.exit`.                                                            |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar.                                                                                              |
| 6   | Extensibility & seams         | 9.0 (=)          | 0.5 | 9.4 (=)          | 0.1 | HAC: **0270**, **0794**.                                                                                  |
| 7   | Verification & determinism    | 9.4 (+0.1)       | 0.1 | **9.5** (=)      | —   | HAC: **0759**, **0864**.                                                                                  |
| 8   | Resilience & failure modes    | **9.6** (+0.1)   | —   | **9.6** (=)      | —   | HAC: **0861**, **0862**, **0865**, **0396**.                                                              |
| 9   | Security & guardrails         | 9.4 (-0.2)       | 0.1 | **9.6** (-0.2)   | —   | Both: **0866** (required status checks on `main`). Process: **0411**.                                     |
| 10  | Observability & knowledge     | 8.7 (=)          | 0.8 | 8.0 (=)          | 1.5 | **0636** (`1,110` / `300` pending), **0412**, **0867**, **0862**.                                         |
| 11  | Self-improvement efficacy     | 9.3 (-0.1)       | 0.2 | 9.4 (=)          | 0.1 | HAC: **0696** (repeat of a ledger rule), **0844**, **0838**, **0791**. COH: **0847**.                     |
| 12  | Loop efficiency & economics   | 7.8 (-0.1)       | 1.7 | 8.6 (=)          | 0.9 | HAC: **0383**, **0867**, **0829**, **0865**, **0696**, **0460**. COH: **0859**, **0853**.                 |
|     | **Mean (12 aspects)**         | **9.08** (-0.02) |     | **9.32** (-0.02) |     | At or above 9.5: HAC 3, 5, 8; COH 1, 2, 3, 5, 7, 8, 9.                                                    |

Scores for aspects 6, 8, 9, 10, 11 and 12 are the auditor's qualitative reading of the measured signals. Reasons:

- HAC 6 (=): the two new seams are small private modules (`flow/dispatch_retry.py`, `flow/stage5_ci_budget.py`) wired
  through existing entry points. No new registry, and no new duplication.
- HAC 7 (+0.1): the Stage 3 test rate was measured on `8/8` flows since `#707` (`0856` delivered). Flakiness and
  patch-to-verdict latency are still `NOT_MEASURED` (`0759`).
- HAC 8 (+0.1): `#709` retries a role container that failed to start (exit `125`) in place without spending a review
  iteration. `#711` ends an iteration at once when every reviewer stopped on quota. Hung clients still fall back to the
  reaper on every exit that hangs (`0865`).
- HAC/COH 9 (-0.2 each): `0` guardrail loosening and `0` `--skip-review`, but `main` in both repositories accepts a
  merge with a check pending or red. `#707` was merged that way (`0866`). The gap was there before; this audit is the
  first to measure it.
- HAC 10 (=): pending fragments `+15` files. The review container's log is buffered (`0867`), and `CF-0174` records one
  row for three refusals.
- HAC 11 (-0.1): EV error `11.84 -> 11.77` and held-out `41/49` are unchanged. But a failure whose rule was written four
  days ago (`CF-0143`/`CF-0144`) recurred three times. The engine fix (`0696`) has been recommended for high priority in
  three audits and is still `todo`.
- HAC 12 (-0.1): Stage 5 median went from `640.2 s` to `828.5 s`, and `5/5` overran (was `2/3`). Review iterations took
  `~17.5 min` under concurrency (was `7.0-7.6 min`). Three refused launches cost `~4 min` of wrapper time. In favour:
  `4/5` first-iteration consensus, and the merge came `~7 min` (median) after each flow ended.
- Coherence: no commit and no flow in the window. Only aspect 9 moves (`0866`).

HAC mean `109.0 / 12 = 9.083` (was `109.2 / 12 = 9.100`). COH `111.8 / 12 = 9.317` (was `9.333`).

---

## 3. Per-step timing (`5` window HAC flows; seconds)

| Step                           | npm-offline (`#707`)      | s5-budget (`#708`) | exit125 (`#709`) | slowest-check (`#710`) | quota-v2 (`#711`) | Count / median / longest |
| ------------------------------ | ------------------------- | ------------------ | ---------------- | ---------------------- | ----------------- | ------------------------ |
| Pre-flight                     | 16.8 (+ 6.1, 5.8 resumes) | 15.1               | 14.5             | 13.0                   | 14.7              | 5 / 14.7 / 16.8          |
| S1 intent                      | 36.4                      | 38.1               | 38.5             | 37.7                   | 43.9              | 5 / 38.1 / 43.9          |
| S2 plan (opus)                 | 198.6                     | 170.9              | 185.2            | 184.8                  | 159.9             | 5 / 184.8 / 198.6        |
| S3 execute                     | 1,089.2 (+ 56.3 failed)   | 1,281.4            | 1,385.6          | 1,352.5                | 1,282.9           | 5 / 1,282.9 / 1,385.6    |
| S4 review (stage)              | 2,634.1                   | 1,143.2            | 1,090.2          | 1,072.1                | 1,080.5           | 5 / 1,090.2 / 2,634.1    |
| S4 review iterations           | 7.4 + 16.8 min            | 18.1 min           | 17.6 min         | 17.1 min               | 17.1 min          | 6 / 17.1 min / 18.1 min  |
| S4 resolver (1 nit)            | 1,125 (tests `~656`)      | —                  | —                | —                      | —                 | 1 / 1,125 / 1,125        |
| S5 calibrate (stage)           | 1,283.7                   | 692.1              | 1,129.3          | 828.5                  | 802.3             | 5 / 828.5 / 1,283.7      |
| S5 final-head CI wait          | 1,216                     | 616                | 1,055            | 761                    | 721               | 5 / 761 / 1,216          |
| S4 approval to merge           | 1,234                     | 1,282              | 1,185            | 1,258                  | 1,223             | 5 / 1,234 / 1,282        |
| Flow end to merge              | -52 (merged first)        | 588                | 54               | 427                    | 419               | 5 / 419 / 588            |
| Hung `docker run` client exits | 4 x ~20                   | 4 x ~20            | 4 x ~20          | 4 x ~20                | 4 x ~20           | 20 / ~20 / ~20           |

Wall time per flow in each stage, split by cause:

- Working (agent turns): S1-S3 and the review iterations.
- Waiting on CI: S5 `616-1,216 s` on each flow, of which macOS shard queueing was `~12 min` on `#707` and `#709`.
- Waiting on another flow: `0`. Admission found no overlap on all `8` launches.
- Waiting on a human: the approval-to-merge row. Merges came `0.9-9.8 min` after each flow ended, and one came before.
- Idle: none in the window. `#707`'s `~5 h` sleep gap was counted by the last audit.

Not measured: the per-reviewer turn and the cause of the `17 min` concurrent iterations (**0867**).

Refused launches after the merges (`12:38:20Z`, stale image; `0696`):

| Launch                   | Bean   | `preflight:base-ci` before the refusal | Relaunched |
| ------------------------ | ------ | -------------------------------------- | ---------- |
| detached-removal         | `0865` | 4.5 s                                  | 12:41:33Z  |
| resume-one-adoption-line | `0861` | 4.6 s                                  | 12:41:36Z  |
| timing-rerun-pr-own      | `0428` | 209.4 s                                | 12:41:30Z  |

## 4. Churn against the two gates (pipeline passes, consensus passes)

| PR     | Review iterations | Churn iterations | CI runs on PR heads       | Churn CI                                         |
| ------ | ----------------- | ---------------- | ------------------------- | ------------------------------------------------ |
| `#707` | 2                 | 0 (one real nit) | 3 (exec, resolver, final) | 1 (final head after sync, PR-own unchanged 0383) |
| `#708` | 1                 | 0                | 2 (exec, final)           | 1 (0383)                                         |
| `#709` | 1                 | 0                | 2 (exec, final)           | 1 (0383)                                         |
| `#710` | 1                 | 0                | 2 (exec, final)           | 1 (0383)                                         |
| `#711` | 1                 | 0                | 2 (exec, final)           | 1 (0383)                                         |

## 5. Remediation matrix

| Rank | Bean     | Kind     | Change                                                                                                                       | Expected gain                                |
| ---- | -------- | -------- | ---------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| 1    | **0866** | **new**  | `required_status_checks` on `main` in both repositories, plus a harness check that the rule exists                           | No merge on a pending or red check           |
| 2    | **0696** | extended | Wrapper compares the image source commit with the host engine before `base-ci`; rebuild once or wait (repeat; raise to high) | No refused launches after merges; `~3.5 min` |
| 3    | **0383** | extended | No full CI wait on a Stage 5 head whose PR-own diff is unchanged                                                             | `10-20 min` per flow (`5/5` flows)           |
| 4    | **0867** | **new**  | Stream review-container output with per-reviewer timing; cap concurrent ensembles if contention is confirmed                 | `~10 min` per concurrent review iteration    |
| 5    | **0864** | extended | Batch readiness that finishes before the maintainer merges (on GitHub, not the host)                                         | A batch verdict on every sweep               |
| 6    | **0829** | extended | macOS shard queueing under concurrent flows (`~12 min` on two final heads)                                                   | Up to `12 min` per affected flow             |
| 7    | **0865** | extended | Hung client exits: `4` per flow, removal fails every time                                                                    | `~80 s` per flow                             |

## 6. Examined and Found in Order

- `#707`-`#711`: `3/3` approved with `0/0/0` on the final iteration. Calibration is in every PR diff, final-head CI is
  green, and `main` `fb5e8073b` is green on `7/7` workflows.
- `0856` delivered: Stage 3 measured tests on every flow since (`8/8`, rate `1.0`).
- `CF-0173`'s re-cut (`hac-quota-ensemble-ends-early-v2`) ran clean end to end and merged as `#711`.
- The approved-head CI was complete before each Stage 4 verdict (checked on all five heads), so the `PENDING_CI` lines
  are a stale snapshot, not a false green.
- The shallow-wrapper count rose by `2` (`253 -> 255`), within the target's own ceiling of `310`. `0713` tracks the
  reduction.
- PR titles still carry truncated intent text (`feat(hac): Since main 0f83e58a ...`); `0603` is in flight as `#712`.

## 7. Held-Out pass@1 History (Latest Snapshots)

| Audit (UTC)          | Repo                |       pass@1 | Passed / Total | Plot (0 to 1)          |
| -------------------- | ------------------- | -----------: | -------------: | ---------------------- |
| 2026-12-09T11:01:04Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:01:04Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T11:58:40Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T11:58:40Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T12:42:32Z | holon-agentic-coder |        0.837 |          41/49 | `#################...` |
| 2026-12-09T12:42:32Z | holon-coherence     |        0.898 |          44/49 | `##################..` |
| 2026-12-09T12:42:32Z | local-llm-eval      | NOT_MEASURED |              - | NOT_MEASURED           |
