# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T07-21-49Z)

**Trigger:** fifth-merge self-improvement audit (`6` merges since `2026-12-07T02:41:35Z`,
[ecosystem-audit-report-2026-12-07T02-34-54Z.md](ecosystem-audit-report-2026-12-07T02-34-54Z.md)): `HAC #635`
(`42a0a752`, bean `0705`), `HAC #636` (`3f0f9ec6`, bean `0733`), `HAC #637` (`d3206da2`, bean `0704`), `HAC #638`
(`8cd3911d`, bean `0533`), `HAC #639` (`48ecba05`, bean `0747` s4), and `HAC #640` (`7984828a`, bean `0384` s1).
(`holon-coherence` remained at `#152` `20a311a7` with `0` new merges in window.)\
**Method:** `ecosystem_audit.py --ref origin/main --out-dir docs --json --history-dir todo` + baseline comparison vs
`todo/ecosystem-baseline-hac.json` in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T07-21-49Z.json`. Flow timing from all `6` `todo/flow-*.log` files active or
completed in this window (`HAC #635`–`#640`; halted `HAC 0767` from `01:34Z` and draft/on-hold `HAC #622`, `COH #148`,
`COH #149` remain untouched); commits, workflow runs, and PR times from GitHub; coordinator failure ledger rows
`CF-0001..CF-0149` (`150` rows total). Target `9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches remain 100% GREEN (`HAC` `7/7`, `COH` `6/6`):** `HAC main` (`7984828a`) landed `6` PRs
  (`#635`–`#640`), and `COH main` (`20a311a7`) stayed `6/6` green.
- **Complexity, determinism, resilience, and `pass@1` all moved forward:**
  - `HAC #635` (`0705`) shipped `ConsensusVerdict.PENDING_CI`, lifting HAC held-out `pass@1` **`0.816327 (40/49)` ->
    `0.836735 (41/49)`** and eliminating false `CHANGES_REQUESTED` prints while CI is pending (verified live on
    `#638`–`#640`).
  - `HAC #636` (`0733`) shipped bounded container-exit detach + out-of-band removal (verified live in `#640` Stage 3,
    detaching/removing a `removing` executor container in `19s`).
  - `HAC #637` (`0704`) converted `test_ledger_lock` wall-clock assertions to a fake clock.
  - `HAC #638` (`0533` s4) removed dead `sys.version_info >= (3, 12)` + `# noqa: UP036` and scoped
    `HOLON_AGENT_PROVIDER` env overrides (`direct_env_reads` `76 -> 75`, `noqa` `23 -> 22`).
  - `HAC #639` (`0747` s4) decomposed `measure_ci_head_durations.py` & `pre_commit_credentials.py`, dropping HAC
    `max_cc` **`18 -> 15`**.
  - `HAC #640` (`0384` s1) scaled default `HOLON_TURN_STALL_SECONDS` `90s -> 300s` for slow-thinking models and added
    thinking/tool-call/keep-alive stream liveness in `turns.py`.
- **Stage 4 push batching + `PENDING_CI` slashed CI churn (`0` cancellations across `150` runs):** Bookkeeping/sync
  commits dropped **`42.6% -> 34.8%`** (`24/69`), **`0`** workflow runs were cancelled across all `150` runs (`#638` and
  `#640` batched `fix(review)` + `chore(review)` onto one CI head each), `6/6` Stage 5 runs stayed under budget
  (`147s–195s`, median `2.9m`), and `6/6` PRs were certified in `batch-readiness.jsonl` BEFORE merge (`100%`).
- **Three new findings logged (`0798`, `0799`, `0800`) plus reopened `0747` AC1:**
  1. **`redaction.py` masks Docker `-v` container mount paths on keyword suffixes (`0798`, new high):** On `PR #636`
     `0dd7030c`, `unit (ubuntu-latest)` failed (`1/150` runs) on
     `test_container_launch_characterisation.py::test_pi_runner_with_local_llm` because `redaction.py:249` matched
     `holon-pi-agent-<ID>:/home/holon/.holon-pi-agent:rw` when `mkdtemp` produced a suffix ending in a secret keyword
     (`pwd`/`auth`/`_pat`), redacting the mount target to `:*******`.
  2. **`tool_call_failure_rate` remains `NOT_MEASURED` on `antigravity-agent` (`0799`, new normal):** Although `0680`
     closed, `turn_telemetry.py` only parses summary `tool_call_count` fields and does not tally per-turn stream-JSON
     tool-call/error events, so `0/8` recent `antigravity-agent` execution ledgers emitted `tool_call_count`.
  3. **`measure_agent_loop.py` `skip_review_commit_mentions` ignores `window=50` (`0800`, new normal):**
     `git log -n 50 --grep=--skip-review` applies `-n 50` after filtering, scanning full history and reporting `7` stale
     mentions (`#582`..`#74`) instead of `0/50`.
  4. **`scripts/` `max_nesting` remains `6` (`0747` AC1 reopened):** `tests/test_complexity_gate.py` only scans
     `apps/sandbox-executor/src`, leaving `4` scripts above nesting `4` (`scripts/macos_relevance_rules.py` `6`,
     `scripts/check_no_harness_references.py` `5`, `scripts/pre_commit_spelling.py` `5`,
     `scripts/self_explaining_diff.py` `5`).
  5. **Existing priorities unchanged:** Coherence `pass@1` remains saturated at **`1.0 (35/35)`** (**0790**), Stage 5
     calibration-only heads still wait **`81.7s–130.7s`** exclusively for `CodeQL` `Analyze (python)` (`93s–132s`;
     **0383**, **0403**), and `0796` / `0792` / `0793` / `0794` / `0795` / `0791` remain queued.

---

## 1. Metrics (current vs `2026-12-07T02-34-54Z`)

| Metric                               | `holon-agentic-coder@7984828a5`                          | `holon-coherence@20a311a78` (=)                 |
| ------------------------------------ | -------------------------------------------------------- | ----------------------------------------------- |
| Non-test files / LOC                 | 490 / 70,997 (= / +419)                                  | 115 / 14,200                                    |
| Test files / LOC / tests             | 529 / 141,044 / 6,503 (= / +1,006 / +45)                 | 108 / 28,223 / 1,454                            |
| Return-typed / typechecker           | 100.0% / mypy (4,436/4,436, +33)                         | 100.0% / mypy (847/847)                         |
| Files >200 / >350 / >400 / >900      | 112 / 17 / 15 / 0 (+1 / = / = / =)                       | 14 / 3 / 0 / 0                                  |
| Max CC / max nesting / noqa          | **15** / 6 / **22** (`max_cc` `18->15`, `noqa` `23->22`) | 14 / 4 / 5                                      |
| Shallow wrappers                     | 254 (5.7%, -0.1pp)                                       | 49 (5.8%)                                       |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable **10**, -1)                        | 0 / 0 / 5 (shrinkable 9)                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                          | 0 / 5 / 0                                       |
| Docstrings / `# why:` / other prose  | 9 / 960 / 3 (=)                                          | 0 / 40 / 0                                      |
| `sys.exit` / direct env reads        | 61 / **75** (-1 via `#638`)                              | 11 / 5                                          |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                                | 0 / 0                                           |
| Import SCCs / top hub / unimported   | 1 / `flow` 160 / 0 (=)                                   | 0 / `settings` 28 / 0                           |
| Unpinned Actions / Docker FROM       | 0 / 0                                                    | 0 / 0                                           |
| Pending fragments files/rows; chrono | 903 / 10,436 (+18f / +155r); 0                           | 261 / 2,510; 16                                 |
| Reverts / guardrail touches (w=50)   | 0 / **2** (`4 -> 2`)                                     | 0 / 6                                           |
| Touch-set precision / recall         | **0.944** / **0.902** (+0.001 / +0.002)                  | 0.992 / 0.992                                   |
| EV error median / bug drag           | **12.825** / 23 (`13.01 -> 12.825`)                      | 0.555 / 0                                       |
| Held-out pass@1                      | **0.836735 (41/49)** (`40/49 -> 41/49` via `#635`)       | **1.0 (35/35)** (=; saturated -> **0790**)      |
| Duration median / tokens             | 944.45 s / 132,132.0 (`n=27/557` = `4.8%`)               | 250.3 s / 88,117.0 (`n=10/110` = `9.1%`)        |
| `main` CI                            | **green** (7/7 workflows on `7984828a`; `#640`)          | **green** (6/6 workflows on `20a311a7`; `#152`) |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 903`, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1` skipped in latch diff). Explicit
`NOT_MEASURED` gaps across both targets: `tool_call_failure_rate` (`0799`), `context_compaction_loss`,
`test_flakiness_rate` (`0759`), and `patch_to_verdict_latency_seconds` (`0759`).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`7/7` HAC, `6/6` COH); `6/6` merged PRs certified in
  `batch-readiness.jsonl` before merge; `0` cancelled CI runs across `150` runs (`#631` push batching confirmed live on
  `#638`/`#640`); `6/6` new flows recorded `tokens` (`100%` recent coverage) with low EV error (`0.52..4.44`, median
  `12.825`); `#635` lifted HAC `pass@1` to `41/49` and resolved pending-CI review states cleanly; `#639` brought
  `max_cc` to `15`; `#640` shipped `300s` stall scaling + stream liveness.
- **Could be better:** Pre-`#640` `90s` stall budget hit `5/6` flows in window; `PR #636` `0dd7030c` flaked on
  `redaction.py` bind-mount masking (**0798**); `4` `scripts/*.py` files remain at `nesting=5..6` (**0747**);
  `tool_call_failure_rate` stays `NOT_MEASURED` on `antigravity-agent` (**0799**); `measure_agent_loop.py`
  `skip_review_commit_mentions` scans outside `window=50` (**0800**); Stage 5 still waits `81.7s–130.7s` on `CodeQL`
  `Analyze (python)` (**0383**, **0403**); Coherence `pass@1` stays `1.0 (35/35)` (**0790**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)  | gap | Bean that closes the gap                                                                                              |
| --- | ----------------------------- | ---------------- | --- | ------------ | --- | --------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (=)          | 0.6 | **9.6** (=)  | —   | HAC: **0531** (last SCC, 15 modules). COH at bar (`0` SCC, `0` unimported).                                           |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (=)      | 0.2 | HAC: **0746** (17 >350; `turns.py` `891L`), **0713** (254 wrappers), **0537**. COH: **0637** (5 stale overrides).     |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: `#639` `max_cc` `18->15`; `#638` `noqa` `23->22`. **0747** (4 scripts `nesting=5..6`, 22 `PLR` `noqa` + gate).   |
| 4   | Clean code & idiomatic Python | 8.9 (+0.1)       | 0.6 | 9.4 (=)      | 0.1 | HAC: `#638` scoped env (`env_reads` `76->75`); **0533** remaining, **0223** (`61` `sys.exit`). COH: `11` `sys.exit`.  |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)  | —   | Both at bar (`960` / `40` `# why:` in src).                                                                           |
| 6   | Extensibility & seams         | 8.9 (+0.1)       | 0.6 | 9.4 (=)      | 0.1 | HAC: `#635` `PENDING_CI`, `#636` container detach, `#640` model stall scaling, `#638` scoped env; **0270**.           |
| 7   | Verification & determinism    | 9.4 (=)          | 0.1 | **9.5** (=)  | —   | HAC: `7/7` green, `+45` tests, `#637` fake clock; **0798** (`1/150` flake), **0759** (`flakiness`/`latency`).         |
| 8   | Resilience & failure modes    | **9.7** (+0.1)   | —   | **9.5** (=)  | —   | Both at bar (`#636` bounded detach live in `#640`, `#640` `300s` stall + stream liveness); **0384** s2, **0793**.     |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (=)  | —   | Both at bar (`0` unpinned Actions/Docker; precision `0.944` / `0.992`); **0800** (`skip_review_mentions` window bug). |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (=)      | 1.7 | HAC: **0636** (903 pending), **0799** (`tool_call_failure_rate`), **0412**. COH: **0620** (261 pending, 16 chrono).   |
| 11  | Self-improvement efficacy     | 9.4 (+0.1)       | 0.1 | 9.1 (=)      | 0.4 | HAC: `pass@1` `40->41/49`, `ev_err` `13.01->12.825`, `6/6` batch-certified; **0796**. COH: **0790** (`1.0` sat).      |
| 12  | Loop efficiency & economics   | 8.1 (+0.4)       | 1.4 | 8.7 (=)      | 0.8 | HAC: `0` cancels, bookkeeping `42.6%->34.8%`, `6/6` S5 `<=3.3m`; **0383**, **0403**, **0796**, **0793**.              |
|     | **Mean (12 aspects)**         | **9.04** (+0.06) |     | **9.25** (=) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.          |

---

## 3. Per-step timing (`todo/flow-*.log`, all `6` window flows: `HAC #635`–`#640`)

Format: `count / median / longest`. (`0705` = `#635`, `0733` = `#636`, `0704` = `#637`, `0533` = `#638`, `0747` =
`#639`, `0384` = `#640`; halted `0767` from `01:34Z` remains parked.)

| Step                                                                   | Window flows (`6` logged flows)                                                                                          | Class              |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------------ |
| Pre-flight (initial launch; overlap + base-ci + wt)                    | 7 / 7.5s / 8.9s (`1` `0.0s` `intent-coverage` stop on `0733` `#636`; `0` stops on `#637`–`#640`)                         | working + churn    |
| Pre-flight (resume)                                                    | 4 / 1.3s / 1.7s (`#635`, `#636` x2, `#639`)                                                                              | working            |
| Stage 1 intent (success)                                               | 6 / 18.0s / 21.0s (pre-dispatch `5.5s` med / `6.0s` max)                                                                 | working + unlogged |
| Stage 2 plan (success)                                                 | 6 / 5.2m / 10.7m (`#636` `4.2m`, `#640` `10.7m`; `3` single `90s` stall-salvages `#637`/`#638`/`#640`)                   | working            |
| Stage 2 plan (failed on `90s` stall)                                   | 1 / 5.0m / 5.0m (`#639` hit `90.2s` + `90.1s` stalls -> aborted Stage 2; fixed by `#640`)                                | churn (`0384`)     |
| Stage 3 execute (success)                                              | 6 / 19.2m / 22.6m (`#637` `15.1m` – `#636` `22.6m`; `#640` detached/removed hung container in `19s` via `#636`)          | working            |
| Stage 3 execute (refused whole-tree ratchet on `#634`)                 | 2 / 36.5s / 42.0s (`#635` `42.0s`, `#636` `31.0s`; `01:54Z` pre-`0796` launch)                                           | churn (`0796`)     |
| Stage 4 review (approved run)                                          | 6 / 11.3m / 36.2m (`#636` resume `8.1m`, `#639` `9.7m`, `#637` `9.7m`, `#635` `12.9m`, `#638` `30.9m`, `#640` `36.2m`)   | working + CI       |
| Stage 4 review (failed on `90s` stall)                                 | 1 / 13.7m / 13.7m (`#636` iter 1 Reviewer 3 cut at `90.1s`; fixed by `#640`)                                             | churn (`0384`)     |
| Reviewer ensemble turn (Stage 4 inner)                                 | 9 / 9.1m / 13.1m (`#638` i2 `7.5m` – `#636` i1 `13.1m`)                                                                  | working            |
| Resolver turn (Stage 4 inner)                                          | 2 / 13.4m / 15.9m (`#638` `10.8m`, `#640` `15.9m`)                                                                       | working            |
| Stage 4 CI settle wait (incl. `PENDING_CI` wait)                       | 2 / 57.4s / 65.4s (`#637` `65.4s`, `#638` i2 `49.3s`; `#638` reg `2.7s`; others settled during/near review turn)         | waiting on CI      |
| Stage 5 calibrate (total; incl. CI waits)                              | 6 / 171.5s / 195.0s (`2.9m` med / `3.25m` max; **`0` budget overruns**, `0` merged-head CI waits)                        | work + CI          |
| Stage 5 final-head CI reg wait                                         | 5 / 19.3s / 19.4s                                                                                                        | waiting on CI      |
| Stage 5 final-head CI settle wait                                      | 6 / 106.4s / 130.7s (`#635` `81.7s` – `#639` `130.7s`, gated by `Analyze (python)` `93s–132s` vs `10s–16s` skipped jobs) | waiting on CI      |
| Wrapper `verify`                                                       | 6 / 3.7s / 3.8s                                                                                                          | working            |
| Idle gaps (`intent-coverage` relaunch; park/halt-to-resume)            | `intent-coverage`: `1 / 25.0s / 25.0s`; `90s` stall halt: `2 / 68.5s / 70.0s`; `#634` park: `2 / 34.7m / 34.8m`          | idle               |
| PR open -> maintainer merge (`6` merged PRs)                           | 6 / 96.9m / 160.3m (`#635`–`#637` `33.8m–38.3m`; `#638`–`#640` `155.5m–160.3m`, incl. ~`110.8m` post-batch wait)         | waiting on a human |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn, merge | `NOT_MEASURED` (`0412`)                                                                                                  | `NOT_MEASURED`     |

**Churn to reach both gates (`6` merged PRs: `HAC #635`–`#640`):**

- `69` commits total, **`24` (`34.8%`, down from `42.6%`)** bookkeeping/sync commits across **`15`** CI heads and
  **`150`** workflow runs (`149` passed, **`1` flaky fail** on `#636` `0dd7030c` -> **0798**, **`0` cancelled**).
- Stage 4 review iterations: `4/6` approved in `1` effective review pass (`#635`, `#637`, `#639`, plus `#636` after its
  `90s` stall resume); `2/6` (`#638`, `#640`) resolved real reviewer findings in `1` resolver turn and passed in
  iteration `2` with batched `fix(review)` + `chore(review)` CI heads (`0` cancellations).
- Superseded draft PRs `HAC #622`, `COH #148`, `COH #149` remain open as draft with stranded local worktrees (`0792`),
  and detached `hac-measure-s2` (`aac09d5f9`) remains in `apps/holon-agentic-coder` (`0791`).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0149`, 150 rows; repeat rate 92.7%)

- **New rows (`0`):** No new rows appended since `02:41:35Z` (`0` new coordinator failures during `#637`–`#640` launches
  and `#635`–`#640` sweeps).
- **Pre-`02:41Z` spillover observed in window:** `0705` (`#635`) and `0733` (`#636`) were launched at `01:54Z` (before
  bean `0796` was filed) and hit `overlap-scheduling` (`CF-0023`/`0796`) on `#634` (`34.7m` park), plus `1`
  `intent-coverage` stop (`CF-0049`/`0775`, `25s`). Post-`02:35Z` launches (`#637`–`#640`) had `0` preflight stops and
  `0` Stage 3 overlap refusals, and `6/6` PRs recorded `batch-readiness.jsonl` rows (`19`–`22`) before merge (`0`
  `readiness-check` repeats).

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                              |
| -------- | -------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **0798** | new      | 7, 9 / redaction    | `redaction.py:249` masks `-v` container path when `mkdtemp` suffix ends in secret keyword (`PR #636` `0dd7030c` CI flake)      |
| **0799** | new      | 10, 12 / telemetry  | Count per-turn stream-JSON tool-call/error events in `turns.py` / `turn_telemetry.py` so `tool_call_failure_rate` is live      |
| **0800** | new      | 9 / harness audit   | Restrict `measure_agent_loop.py:269` `skip_review_commit_mentions` `--grep` scan to last `window` commits (stops stale `7`)    |
| **0747** | extended | 3 / complexity gate | Reopened AC1: `max_cc` `18->15`, yet `4` `scripts/*.py` files remain `nesting=5..6` (`max_nesting=6`); `test_complexity_gate`  |
| **0384** | extended | 8, 12 / stall       | Pre-`#640` `90s` stall hit `5/6` window flows (`#636` S4 `13.7m`, `#639` S2 `5.0m` + 3 salvages); Slice 2 remains              |
| **0383** | extended | 12 / Stage 5        | `6/6` S5 runs `147s–195s` (`0` overruns), yet `81.7s–130.7s` waits on `Analyze (python)` (`93s–132s`) on cal-only heads        |
| **0403** | extended | 12 / pipeline       | Bookkeeping/sync `24/69` (`34.8%`, `0` cancels across `150` runs); `Analyze (python)` still dominates cal heads; COH gate open |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@20a311a78` still saturated at `pass_at_1 = 1.0 (35/35)` (recommend bump to `high`)                  |
| **0791** | extended | 11, 12 / harness    | `6/6` PRs certified in `batch-readiness.jsonl` rows `19`–`22` (`100%`); detached `hac-measure-s2` worktree remains             |
| **0796** | extended | 11, 12 / harness    | Confirmed `0705`/`0733` (`01:54Z` pre-`0796` launch) parked `34.7m` on `#634`; post-`02:35Z` launches had `0` overlap refusals |
| **0775** | extended | 12 / harness        | `1/6` initial launches (`#636` `01:54Z`) hit `intent-coverage` stop; `4/4` post-`02:35Z` launches clean                        |
| **0759** | extended | 7 / verification    | `PR #636` `0dd7030c` `1/150` flaky CI failure (`test_pi_runner_with_local_llm` -> **0798**); `flake_rate` still `NOT_MEASURED` |

_(Do-not-touch beans `0412`, `0629`, `0531`, `0721` observed read-only without editing `.beans/*.md`. Completed in
window: `0704`, `0705`, `0733`, `0736`, `0680`, `0782`, `0776` AC1, `0608` AC3.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@7984828a` (`7/7` workflows via `#640`) and
  `holon-coherence@20a311a7` (`6/6` workflows via `#152`).
- **`6/6` flows** kept UTC-stamped `todo/flow-*.log` (`100%`), **`6/6` PRs** were certified in `batch-readiness.jsonl`
  before merge (`100%`), **`6/6` Stage 5 runs** finished within budget (`2.5m–3.25m`, `0` overruns), and **`0` CI runs
  were cancelled** across `150` workflow runs (`#631` Stage 4 push batching + `#635` `PENDING_CI` both proven in live
  production).
- **`6/6` new calibrations** recorded `tokens` (`27/557` total) with low EV error (`0.52..4.44`, pulling whole-history
  median `13.01 -> 12.825`), and HAC held-out `pass@1` improved `40/49 -> 41/49` (`0.836735`).
- `0` reverts (`0/50`); `0` `--skip-review` invocations (`0` in last 50 commits); `0` bare `except` or silent `pass`;
  `0` unpinned Actions/Docker `FROM`; `100.0%` return-typed in both targets; `0` test files `>900L` in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1       | Passed / Total |
| ---------------------- | --------------------- | ----------- | ------------ | -------------- |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef28e3400` | 0.816327     | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | 1.0          | 35 / 35        |
| `2026-12-07T01:48:29Z` | `holon-agentic-coder` | `83ccf7d58` | 0.816327     | 40 / 49        |
| `2026-12-07T01:48:29Z` | `holon-coherence`     | `97201a6ed` | 1.0          | 35 / 35        |
| `2026-12-07T02:34:54Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327     | 40 / 49        |
| `2026-12-07T02:34:54Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T03:02:05Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327     | 40 / 49        |
| `2026-12-07T03:02:05Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
| `2026-12-07T07:21:49Z` | `holon-agentic-coder` | `7984828a5` | **0.836735** | **41 / 49**    |
| `2026-12-07T07:21:49Z` | `holon-coherence`     | `20a311a78` | 1.0          | 35 / 35        |
