# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T02-34-54Z)

**Trigger:** fifth-merge self-improvement audit (`5` merges since `2026-12-07T01:56:20Z`,
[ecosystem-audit-report-2026-12-07T01-48-29Z.md](ecosystem-audit-report-2026-12-07T01-48-29Z.md)): `COH #152`
(`20a311a7`, bean `0786` COH), `HAC #632` (`ef283ab1`, bean `0533`), `HAC #633` (`3fba28d8`, bean `0701`), `HAC #634`
(`5d7e1ec1`, bean `0747` s3), and `HAC #631` (`473d98b1`, bean `0443` v2).\
**Method:** `ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`
in script-managed throwaway detached worktrees (never `apps/*/main`). Snapshot JSON:
`todo/ecosystem-audit-report-2026-12-07T02-34-54Z.json`. Flow timing from all `7` `todo/flow-*.log` files active or
completed in this window (`5` merged PRs `COH #152`, `HAC #631`–`#634`; `2` active/resumed flows `HAC 0733`, `HAC 0705`,
plus halted `HAC 0767` from `01:34Z` and draft/on-hold `HAC #622`, `COH #148`, `COH #149`); commits, workflow runs, and
PR times from GitHub; coordinator failure ledger rows `CF-0001..CF-0149` (`150` rows total). Target `9.5+ / 10` per
aspect (advisory).

---

## 0. Headline

- **Both `main` branches remain GREEN (`HAC` `7/7`, `COH` `6/6`):** `HAC #631` (`473d98b1`) keeps `holon-agentic-coder`
  `7/7` green across `4` merges (`#632`, `#633`, `#634`, `#631`), and `COH #152` (`20a311a7`) keeps `holon-coherence`
  `6/6` green.
- **Complexity, seams, guardrails, and Stage 4 push batching landed:** `HAC #634` (`0747` s3) emptied
  `ORIGINAL_FROZEN_FUNCTION_LIMITS` in `tests/test_complexity_gate.py` (`3 -> 0` entries left in `sandbox_executor`) and
  dropped `src.noqa_comments` (`24 -> 23`); `HAC #632` (`0533`) aligned `HOLON_AGENT_EFFORT` metadata across
  `config_env_keys.py`, `env_registry_agent.py`, and `docs/environment_variables.md`; `HAC #633` (`0701`) wired
  comment-guard companion discovery into `intent_scope_check.py`; `HAC #631` (`0443` v2) shipped Stage 4 resolver push
  batching; and `COH #152` (`0786`) registered `holon-config/hygiene/whole_tree_ratchets.json` in Coherence.
- **Coherence held-out benchmark stays saturated at `1.0 (35/35)` (`0790`):** `COH #152` added hygiene wiring only; no
  new real open-defect tasks were added (`0790` stays `normal`, recommend bumping to `high`).
- **Two new findings logged (`0796`, `0797`) plus ongoing Stage 5 / batch-readiness / prune friction:**
  1. **`launch_readiness.py` ignores `whole_tree_ratchets.json` (`0796`, new high):** At `01:54:55Z`, `0733` and `0705`
     both passed `preflight:overlap` (`7.0s` / `7.7s`) while open `PR #634` (`01:49:05Z`) held
     `tests/test_complexity_gate.py`. Both burned Stage 1–2 (`322.0s` + `345.6s` = `11.1m`) and parked `34.7m` idle
     (`02:00Z–02:35Z`) before Stage 3 refused both on `PR #634`.
  2. **Stage 3 whole-tree ratchet refusal labels unrelated in-scope files as overlapping (`0797`, new normal):**
     `whole_tree_ratchets.py:_symmetric_overlap()` unions `own_guarded` with `other_ratchets`, so `0733` and `0705`
     refusals printed all `5` / `12` in-scope files as `overlaps pull request #634` even though `#634` touched none of
     them.
  3. **GitHub CodeQL `Analyze (python)` dictates Stage 5 final-head CI wait (`0383`, `0403`):** On `HAC #631`–`#634`
     calibration-only commits (`0` `.py` files), every repo test/build workflow skipped in `8s–12s` and `hygiene`
     finished in `57s–70s`, yet Stage 5 waited **`82.7s–131.5s`** exclusively for `Analyze (python)` (while `#631` also
     waited `464s` for merged-head CI, hitting `676.5s` / `11.3m > 10m` Stage 5 budget).
  4. **Batch-readiness & prune follow-through (`0791`, `0792`, `0775`):** `batch-readiness.jsonl` row 18 (`02:14:17Z`)
     certified `#632`–`#634` _after_ `#632` (`02:13:34Z`) and `#633` (`02:14:10Z`) merged, while `HAC #631`
     (`02:17:23Z`) and `COH #152` (`02:16:11Z`) merged with no row. `2/3` new launches (`0786` COH, `0733` HAC) still
     stopped at `0.0s` on `intent-coverage`. Superseded PRs `#622`, `#148`, `#149` were reverted to draft with on-hold
     comments (`02:18Z`) but remain open with stranded worktrees (`0792`), and detached `hac-measure-s2` (`aac09d5f9`)
     remains in `apps/holon-agentic-coder`.

---

## 1. Metrics (current vs `2026-12-07T01-48-29Z`)

| Metric                               | `holon-agentic-coder@473d98b1f`                      | `holon-coherence@20a311a78`                         |
| ------------------------------------ | ---------------------------------------------------- | --------------------------------------------------- |
| Non-test files / LOC                 | 490 / 70,578 (= / +214)                              | 115 / 14,200 (=)                                    |
| Test files / LOC / tests             | 529 / 140,038 / 6,458 (= / +539 / +23)               | 108 / 28,223 / 1,454 (+1 / +79 / +3 via `#152`)     |
| Return-typed / typechecker           | 100.0% / mypy (4,403/4,403, +22)                     | 100.0% / mypy (847/847)                             |
| Files >200 / >350 / >400 / >900      | 111 / 17 / 15 / 0 (=)                                | 14 / 3 / 0 / 0 (=)                                  |
| Max CC / max nesting / noqa          | 18 / 6 / **23** (`noqa` 24 -> 23 via `#634`)         | 14 / 4 / 5 (=)                                      |
| Shallow wrappers                     | 254 (=)                                              | 49 (5.8%) (=)                                       |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (shrinkable 11) (=)                        | 0 / 0 / 5 (shrinkable 9) (=)                        |
| Bare / broad / silent except         | 0 / 144 / 0 (=)                                      | 0 / 5 / 0 (=)                                       |
| Docstrings / `# why:` / other prose  | 9 / 960 / 3 (=)                                      | 0 / 40 / 0 (=)                                      |
| `sys.exit` / direct env reads        | 61 / 76 (=)                                          | 11 / 5 (=)                                          |
| `unittest` imports / tests >900L     | 0 / 0 (=)                                            | 0 / 0 (=)                                           |
| Import SCCs / top hub / unimported   | 1 / `flow` 160 / 0 (=)                               | 0 / `settings` 28 / 0 (=)                           |
| Unpinned Actions / Docker FROM       | 0 / 0                                                | 0 / 0                                               |
| Pending fragments files/rows; chrono | 885 / 10,281 (+12f / +112r); 0                       | 261 / 2,510 (+3f / +17r); 16                        |
| Reverts / guardrail touches (w=50)   | 0 / 4 (=)                                            | 0 / 6 (=)                                           |
| Touch-set precision / recall         | 0.943 / **0.900** (recall 0.899 -> 0.900)            | 0.992 / **0.992** (recall 0.991 -> 0.992)           |
| EV error median / bug drag           | **13.01** / 23 (was 13.05 / 23)                      | **0.555** / 0 (was 0.56 / 0)                        |
| Held-out pass@1                      | 0.816327 (40/49) (=)                                 | **1.0 (35/35)** (=; saturated -> **0790**)          |
| Duration median / tokens             | 934.6 s / 132,132.0 (`n=21/551` = `3.81%`; **0782**) | 250.3 s / 88,117.0 (`n=10/110` = `9.09%`; **0782**) |
| `main` CI                            | **green** (7/7 workflows on `473d98b1`; `#631`)      | **green** (6/6 workflows on `20a311a7`; `#152`)     |

_(Note: `ecosystem_audit.py` auto-discovery also scanned `apps/local-llm-eval@11b72c782`: unchanged — 3 src files /
784L, 0.0% return-typed, no typechecker, 8 unpinned actions, held-out `NOT_MEASURED`.)_

**Baseline latch (`todo/ecosystem-baseline-hac.json`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
`423 -> 885`, waiting on `HOLON_LEDGER_BOT_TOKEN`), 1 `NOT_MEASURED` (`pass_at_1`). Explicit `NOT_MEASURED` gaps across
both targets: `tool_call_failure_rate`, `context_compaction_loss`, `test_flakiness_rate`,
`patch_to_verdict_latency_seconds`, and partial `tokens_per_verified_merge` (`n=21/551` `3.81%` HAC, `n=10/110` `9.09%`
COH; **0782**).

**Done well vs could be better:**

- **Done well:** Both `main` branches green (`7/7` HAC, `6/6` COH), `5/5` merged PRs cleared Stage 4 with `0` failed CI
  runs (`#632`–`#634` and `#152` approved in `1` iteration at `14.7m–27.0m` open-to-merge), `HAC #634` cleared all
  remaining `sandbox_executor` complexity allowlist exemptions (`3 -> 0`), `HAC #631` landed Stage 4 resolver push
  batching, `COH #152` registered Coherence `whole_tree_ratchets.json`, and bookkeeping commit share dropped
  `70.0% -> 42.6%`.
- **Could be better:** `launch_readiness.py` ignored `whole_tree_ratchets.json` and launched `0733` + `0705` into `#634`
  (`11.1m` Stage 1–2 waste + `34.7m` park; **0796**), Stage 3 printed misleading all-file overlap lists (**0797**),
  `2/3` new launches still stopped at `0.0s` on `intent-coverage` (**0775**), Stage 5 waited `82.7s–131.5s` on
  `Analyze (python)` for calibration-only heads (`464s` merged-head CI on `#631`; **0383**, **0403**), `#631` and `#152`
  merged without `batch-readiness.jsonl` rows (**0791**), and Coherence `pass@1` stays `1.0 (35/35)` (**0790**).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and closing bean

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that closes the gap                                                                                       |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | -------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9 (=)          | 0.6 | **9.6** (=)      | —   | HAC: **0531** (last SCC, 15 modules). COH at bar (`0` SCC, `0` unimported).                                    |
| 2   | Modularity & sizing           | 8.4 (=)          | 1.1 | 9.3 (=)          | 0.2 | HAC: **0746** (17 >350), **0713** (254 wrappers), **0537**. COH: **0637** (5 stale overrides).                 |
| 3   | Complexity & control flow     | 9.4 (=)          | 0.1 | **9.5** (=)      | —   | HAC: `#634` (`0747` s3) emptied `ORIGINAL_FROZEN_FUNCTION_LIMITS` (`noqa` `24->23`); `scripts/` CC 18 (`0747`) |
| 4   | Clean code & idiomatic Python | 8.8 (=)          | 0.7 | 9.4 (=)          | 0.1 | HAC: **0223** (`61` `sys.exit`, `76` env reads). COH: `11` `sys.exit`, `5` env reads.                          |
| 5   | Self-documenting code         | **9.8** (=)      | —   | **9.6** (=)      | —   | Both at bar (`960` / `40` `# why:` in src).                                                                    |
| 6   | Extensibility & seams         | 8.8 (+0.1)       | 0.7 | 9.4 (=)          | 0.1 | HAC: `#632` `HOLON_AGENT_EFFORT` alignment, `#633` guard predicates, `#631` `SyncRequest(push=...)`; **0270**. |
| 7   | Verification & determinism    | 9.4 (+0.1)       | 0.1 | **9.5** (=)      | —   | HAC: `7/7` green, `+23` tests, `0` failed PR runs; **0759** (`flakiness`/`latency`). COH at bar (`+3` tests).  |
| 8   | Resilience & failure modes    | **9.6** (=)      | —   | **9.5** (=)      | —   | Both at bar (`#631` Stage 4 push-batch deferral); **0384**, **0793**.                                          |
| 9   | Security & guardrails         | **9.5** (=)      | —   | **9.6** (=)      | —   | Both at bar (`0` unpinned Actions/Docker; precision `0.943` / `0.992`).                                        |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (=)          | 1.7 | HAC: **0636** (885 pending), **0782** (`21/551`), **0412**. COH: **0620** (261 pending, 16 chrono), **0782**.  |
| 11  | Self-improvement efficacy     | 9.3 (=)          | 0.2 | 9.1 (+0.1)       | 0.4 | HAC: **0796**, **0791**, **0794**. COH: `#152` (`0786`), **0790** (`pass@1` `1.0` saturated), **0792**.        |
| 12  | Loop efficiency & economics   | 7.7 (+0.2)       | 1.8 | 8.7 (+0.2)       | 0.8 | HAC: `#631` landed, **0796**, **0793**, **0403**, **0383**. COH: `#152` `14.7m`, **0403**, **0383**, **0792**. |
|     | **Mean (12 aspects)**         | **8.98** (+0.04) |     | **9.25** (+0.03) |     | At or above 9.5: HAC Self-doc, Resilience, Security; COH Arch, Complexity, Self-doc, Verif, Resil, Security.   |

---

## 3. Per-step timing (`todo/flow-*.log`, all `7` active/completed flows in window)

Tracked `5` merged PRs (`COH #152`, `HAC #631`–`#634`) and `2` active/resumed flows (`HAC 0733`, `HAC 0705`; note halted
`HAC 0767` from `01:34Z` remains parked). Format: `count / median / longest`.

| Step                                                                   | Window flows (`7` logged flows)                                                                                              | Class              |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| Pre-flight (initial launch; overlap + base-ci + wt)                    | 7 / 4.1s / 8.9s (`2` `0.0s` `intent-coverage` stops on `COH #152` & `0733`; `0705` `8.9s` max)                               | working + churn    |
| Pre-flight (resume)                                                    | 2 / 1.6s / 1.7s (`0733` `1.7s`, `0705` `1.4s`; plus `limit-wait` auth-env `0.0s`)                                            | working            |
| Stage 1 intent (success)                                               | 7 / 17.1s / 20.9s (pre-dispatch `5.0s` med / `6.0s` max)                                                                     | working + unlogged |
| Stage 2 plan (success)                                                 | 7 / 4.0m / 6.0m (`COH #152` `2.7m`, `HAC #631` `6.0m`; `0` `90s` stall kills in window)                                      | working            |
| Stage 3 execute (success)                                              | 5 / 16.5m / 31.7m (`COH #152` `4.7m`; `HAC #632`–`#634` `16.3m–18.1m`; `#631` `31.7m`)                                       | working            |
| Stage 3 execute (refused whole-tree ratchet on `#634`)                 | 2 / 40.8s / 46.3s (`0733` `35.4s`, `0705` `46.3s`; `11.1m` S1–S2 + `34.7m` park; **0796**)                                   | churn (`0796`)     |
| Stage 4 review (approved run)                                          | 5 / 11.4m / 43.3m (`COH #152` `5.0m`, `HAC #632`–`#634` `10.2m–13.8m`, `#631` `43.3m`)                                       | working + CI       |
| Stage 4 review (quota abort)                                           | 1 / 5.2m / 5.2m (`HAC #631` iter 1 `429` abort `311.0s` -> `d3dfcd61`; **0793**)                                             | churn (`0793`)     |
| Reviewer ensemble turn (Stage 4 inner)                                 | 7 / 9.6m / 13.0m (`COH #152` `4.4m`; `HAC` `9.5m–13.0m`; `#631` i1 `429` `4.6m`)                                             | working            |
| Resolver turn (Stage 4 inner)                                          | 1 / 16.8m / 16.8m (`HAC #631` iter 2 resolver `1007.0s`)                                                                     | working            |
| Stage 4 CI reg / settle wait                                           | reg `2 / 2.0s / 2.0s`; settle `1 / 3.3m / 3.3m` (`HAC #634` `196.4s`; others pre-green)                                      | waiting on CI      |
| Stage 5 calibrate (total; incl. CI waits)                              | 5 / 3.4m / 11.3m (`COH #152` `2.0m`, `#632`–`#634` `2.6m–3.5m`, `#631` `11.3m > 10m` budget; **0383**)                       | work + CI          |
| Stage 5 merged-head CI wait                                            | 1 / 7.7m / 7.7m (`HAC #631` `464.0s` on `2efeaeb9` after `sync` `83ccf7d`; **0383**)                                         | waiting on CI      |
| Stage 5 final-head CI reg wait                                         | 5 / 18.0s / 19.0s                                                                                                            | waiting on CI      |
| Stage 5 final-head CI settle wait                                      | 5 / 98.3s / 131.5s (`COH #152` `65.6s`; `HAC #631`–`#634` `82.7s–131.5s`, gated by `Analyze (python)` vs `8s–12s` test jobs) | waiting on CI      |
| Wrapper `verify`                                                       | 5 / 3.9s / 4.3s                                                                                                              | working            |
| Auto `limit-wait` (`429` reset sleep)                                  | 1 / 16.5m / 16.5m (`HAC #631` `988.0s`)                                                                                      | waiting on quota   |
| Idle gaps (`intent-coverage` relaunch; park-to-resume)                 | `intent-coverage`: `2 / 28.0s / 31.0s`; park-to-resume: `2 / 34.7m / 34.8m` (`0733`, `0705`)                                 | idle               |
| PR open -> maintainer merge (`5` merged PRs)                           | 5 / 26.9m / 77.0m (`COH #152` `14.7m`, `HAC #632`–`#634` `26.7m–27.0m`, `#631` `77.0m`)                                      | waiting on a human |
| S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn, merge | `NOT_MEASURED`                                                                                                               | `NOT_MEASURED`     |

**Churn to reach both gates (`5` merged PRs: `COH #152`, `HAC #631`–`#634`):**

- `61` commits total, **`26` (`42.6%`, down from `70.0%`)** bookkeeping/sync commits across **`16`** CI heads and
  **`156`** workflow runs (`136` passed, `0` failed, **`20` cancelled**, all `20` on `HAC #631`).
- Halted/draft PRs remain open with stranded local worktrees (`HAC #622`, `COH #148`, `COH #149`, now marked draft with
  on-hold comments at `02:18Z`; `0792`).

---

## 4. Coordinator Failure Ledger (`CF-0001..CF-0149`, 150 rows; repeat rate 92.7%)

- **New rows (`0`):** No rows appended since `01:56:20Z`.
- **Unrecorded repeats observed in this window:**
  1. **`overlap-scheduling` (`CF-0023` / `CF-0026` / `CF-0133`) via `whole_tree_ratchets.json` blind spot (`0796`):**
     `0733` and `0705` both passed `launch_readiness.py` (`preflight:overlap`) and burned `11.1m` in Stage 1–2 before
     Stage 3 refused both on `PR #634` (`tests/test_complexity_gate.py`).
  2. **`intent-coverage` preflight stops (`CF-0049` / `0775`):** `2/3` new launches (`0786` COH `31s`, `0733` HAC `25s`)
     stopped at `0.0s` before fixing `intent-coverage-*.json`.
  3. **`batch-readiness.jsonl` timing/omissions (`CF-0003` / `0788` / `0791`):** Row 18 (`02:14:17Z`) recorded
     `#632`–`#634` after `#632` (`02:13:34Z`) and `#633` (`02:14:10Z`) already merged, and `HAC #631` (`02:17:23Z`) +
     `COH #152` (`02:16:11Z`) merged with no row.

---

## 5. Remediation Matrix (new or extended this audit)

| Bean     | Kind     | Aspect / area       | Change / Evidence                                                                                                    |
| -------- | -------- | ------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **0796** | new      | 11, 12 / harness    | `launch_readiness.py` reads `whole_tree_ratchets.json` before Stage 1 (`0733`/`0705` vs `PR #634`, `11.1m` wasted)   |
| **0797** | new      | 11, 12 / Stage 3    | Stage 3 whole-tree ratchet refusal labels ratchet path vs scan root instead of listing all in-scope files as overlap |
| **0383** | extended | 12 / Stage 5        | `HAC #631` `676.5s` (`11.3m > 10m` budget, `464s` merged-head CI); `Analyze (python)` `82.7s–131.5s` on cal heads    |
| **0403** | extended | 12 / pipeline       | `26/61` (`42.6%`) bookkeeping/sync across `156` runs; `Analyze (python)` `83s–132s` vs `8s–12s` skipped test jobs    |
| **0791** | extended | 11, 12 / harness    | Row 18 logged post-`#632`/`#633` merge; `#631` & `COH #152` uncertified; `hac-measure-s2` detached worktree remains  |
| **0790** | extended | 11 / coherence eval | Confirmed `holon-coherence@20a311a78` still saturated at `pass_at_1 = 1.0 (35/35)` after `COH #152`                  |
| **0782** | extended | 10, 12 / audit      | `HAC tokens_median` `132,132.0` (`n=21/551 = 3.81%`); `COH` `88,117.0` (`n=10/110 = 9.09%`), coverage still omitted  |
| **0775** | extended | 12 / harness        | `2/3` initial launches hit `0.0s` `intent-coverage` stops (`0786` COH, `0733` HAC); `0733`/`0705` hit `#634` ratchet |
| **0412** | extended | 10 / flow logs      | `7/7` logs kept; `s1:pre-dispatch` / `ci:reg-wait` / `ci:settle-wait` parsed; S3 split, pushes, per-reviewer missing |

_(Do-not-touch active/about-to-run beans observed read-only without editing `.beans/*.md`: `0733`, `0705`, `0795`,
`0704`, `0792`, `0793`, `0794`, `0767`; `0747` updated by `PR #634` post-merge; completed in window: `0533`, `0701`,
`0786`, `0443`.)_

---

## 6. Examined and Found in Order

- Both target `main` branches are **100% green**: `holon-agentic-coder@473d98b1` (`7/7` workflows via `#631`) and
  `holon-coherence@20a311a7` (`6/6` workflows via `#152`).
- `7/7` active/completed flows kept UTC-stamped `todo/flow-*.log` (`100%`), `5/5` merged PRs passed CI with `0` failed
  runs (`#632`, `#633`, `#634`, `#152` approved in `1` review cycle), and `HAC #634` emptied
  `ORIGINAL_FROZEN_FUNCTION_LIMITS` in `tests/test_complexity_gate.py`.
- Halted PRs `HAC #622`, `COH #148`, and `COH #149` have now been reverted to `isDraft: true` with on-hold comments; the
  `2` leaked `combined-check-*` temp worktrees in `apps/holon-agentic-coder` are now cleaned up.
- `0` reverts; `0` `--skip-review`; `0` bare `except` or silent `pass`; `0` unpinned Actions/Docker `FROM`; `100.0%`
  return-typed in both targets; `0` test files `>900L` in both targets.

---

## 7. Held-Out pass@1 History (Latest Snapshots)

| Generated at           | Repo                  | Commit      | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------- | -------------- |
| `2026-12-06T23:29:16Z` | `holon-agentic-coder` | `debd441fd` | 0.816327 | 40 / 49        |
| `2026-12-06T23:29:16Z` | `holon-coherence`     | `94e7b768d` | 0.857143 | 30 / 35        |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef28e3400` | 0.816327 | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | 1.0      | 35 / 35        |
| `2026-12-07T01:48:29Z` | `holon-agentic-coder` | `83ccf7d58` | 0.816327 | 40 / 49        |
| `2026-12-07T01:48:29Z` | `holon-coherence`     | `97201a6ed` | 1.0      | 35 / 35        |
| `2026-12-07T02:34:54Z` | `holon-agentic-coder` | `473d98b1f` | 0.816327 | 40 / 49        |
| `2026-12-07T02:34:54Z` | `holon-coherence`     | `20a311a78` | 1.0      | 35 / 35        |
