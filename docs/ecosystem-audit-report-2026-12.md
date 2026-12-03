# Holon Ecosystem Architecture & Source-Code Audit (2026-12)

**Refreshed:** 2026-12-03T07:24:40Z (`holon-agentic-coder@f009800b7`, +6 PRs `#490`–`#494`, `#497` since `0c4f9a68d`;
`holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-11.md](ecosystem-audit-report-2026-11.md) (2026-11-28,
`holon-agentic-coder@27b4197e77`, `holon-coherence@bcad21c86e`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**Remediation beans added or extended by this refresh:** `0675`, `0676` (new); `0176`, `0383`, `0412`, `0443`, `0533`,
`0546`, `0636` (extended)

**Method note:** all metrics below were re-measured read-only inside throwaway detached `origin/main` worktrees via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` (snapshot saved at
`todo/ecosystem-audit-latest-hac.json` for `holon-agentic-coder@f009800b7`, scanning all non-test `.py` trees:
`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per aspect (advisory only; no
hard gate yet)**.

---

## 0. Refresh 2026-12-03T07:24:40Z (fifth-merge audit — `holon-agentic-coder@f009800b7`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`f009800b7` vs `0c4f9a68d`)                                | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | --------------------------------------------------------------------------------- | -------------------------------------- |
| Non-test Python files / LOC             | 443 / 64,431 (was 440 / 63,660; `+3` / `+771L`)                                   | 83 / 13,140                            |
| Test files / LOC / `test_*`             | 468 / 122,504 / 5,675 (was 464 / 121,241 / 5,637)                                 | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,877 / 99.6% (was 3,821 / 99.6%)                                                 | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L          | 83 / 21 / 19 (was 81 / 21 / 18; `pipeline.py` crossed 401L)                       | 16 / 10 / 7                            |
| Largest non-test / max CC / nesting     | `loop.py` 944L (`max_cc=19`), `env_registry.py` 911L / **CC 51** (was 222) / N=10 | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | **276** (7.1%; was 274 / 7.2%; `+10` vs baseline `266`)                           | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), 2 stale, 12 shrinkable                     | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / **147** / **8** (was 0 / 148 / 9; `#492` narrowed `flow/pipeline.py`)         | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | 402 / 723 / **64** (was 402 / 723 / 114; `#494` cut `loop.py` `53 -> 3`)          | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **191** (`+1` via `#492` `test_git_error.py`, `+7` vs base) / 8 (max `985L`)      | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | 10 SCCs / 10 hubs / 1 (`decomposition_summary`, lazy-exported)                    | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                        | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **477 / 6,128** (`+18` files / `+155` rows vs `0c4f9a68d`; `+54` vs baseline)     | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec.     | 0/50 (0.0%) / **0.938** (was 0.937; recall `0.855`)                               | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **14.545** (was 14.625) across 409 rows / 23                                      | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **588.4s** (`9.81m`, 6 rows via `#485`) / `NOT_MEASURED` (`null` across 409 rows) | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `f009800b7`)

- **Improved (6):** `codebase.src.max_cc` **`222 -> 51`** (`-171.0` via `#494` decomposing `run_review_loop` into
  `loop_state.py`), `codebase.src.broad_except` `148 -> 147` (`-1.0` via `#492`), `codebase.src.silent_except_pass`
  `9 -> 8` (`-1.0` via `#492`), `codebase.src.docstrings_total` `406 -> 402` (`-4.0`),
  `codebase.src.other_prose_comments` **`114 -> 64`** (`-50.0` via `#494`), and
  `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.938` (`+0.003`). Non-latched wins:
  `duration_seconds_median` moved off `NOT_MEASURED` to `588.4s`, `ev_error_median` improved `14.735 -> 14.545`,
  `diff_lines_median` dropped `616.5 -> 599.0`, and `#488` `walk_cancelled` cut Stage 5 `chore(calibration)` CI wait
  across `6/6` PRs to `1.90–3.05 min` (`2.13m` med).
- **Unchanged (7):** `files_over_350` (`21`), `return_typed_pct` (`99.6%`), `bare_except` (`0`), `import_cycle_count`
  (`10`), `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits` (`0`).
- **Regressed (3):** `src.shallow_wrappers` `266 -> 276` (`+10` vs baseline / `+2` vs `0c4f9a68d`: `#491`
  `scripts/check_shallow_wrappers.py` `+2`, `#494` `loop_state.py` `+1`, `preflight_cooldown.py` `-1`; `0675`),
  `tests.unittest_imports` `184 -> 191` (`+7` vs baseline / `+1` vs `0c4f9a68d` from `#492` `test_git_error.py`;
  `0176`), and `agent_loop.knowledge.pending_fragment_files` `423 -> 477` (`+54` vs baseline / `+18` vs `0c4f9a68d`;
  `0636`).

### 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                       |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |          6.9 / 10           |          8.7 / 10           | HAC: 10 SCCs (`0531`; `PR #496` open for `flow/github -> launcher`).                                                                                                                      |
|  2  | **Modularity, Cohesion & File Sizing**                      |          7.3 / 10           |          8.0 / 10           | HAC: 21 >350L (`pipeline.py` 401L), `loop.py` 944L + `loop_state.py` 331L, `shallow_wrappers` `274 -> 276` (`0675`), 1 orphaned + 2 stale overrides (`0585`).                             |
|  3  | **Complexity & Control Flow**                               |       7.0 / 10 (+1.0)       |          8.0 / 10           | HAC: `#494` cut `max_cc` **`222 -> 51`** (`loop.py` `222 -> 19`, complexity `# noqa` `142 -> 139`); `planner.py:main` CC 51 (`0531`), `_run_review_stage_body` CC 49 / N=10 (`0192`).     |
|  4  | **Clean Code & Idiomatic Python**                           |          7.5 / 10           |          8.1 / 10           | HAC: 99.6% return-typed, 91 direct env reads (`0223`), 74 `sys.exit` (`+1`), and verified **0** static typecheckers in CI (`mypy` hit was `.mypy_cache` in `task clean`; `0533`).         |
|  5  | **Intention-Revealing & Self-Doc Code**                     |       9.0 / 10 (+0.2)       |          8.5 / 10           | HAC: `#494` cut `other_prose_comments` **`114 -> 64`** (`-50`); docstrings `402`, `# why:` `723` (`0153`).                                                                                |
|  6  | **Extensibility & Plug-in Seams**                           |       7.5 / 10 (+0.2)       |          8.1 / 10           | HAC: `#494` extracted pure `ReviewLoopState` & transition core (`loop_state.py`); `0192` Slice 2 (`review.py`/CLI delegation) & `PR #496` (`CommandRunner`) pending.                      |
|  7  | **Testability, Verification & Determinism**                 |          8.3 / 10           |          8.6 / 10           | HAC: `5,675` tests (`+38`), `0` >1,000L; offset by `unittest` `190 -> 191` (`0176`) & Stage 3 `test_ledger_lock` `10s` flake recurrence on `#494` (`0676`).                               |
|  8  | **Error Handling, Resilience & Failure Modes**              |          9.0 / 10           |          8.4 / 10           | HAC: `#492` added `GitCommandError` & cut `broad_except` `148->147`, `silent_pass` `9->8` (`0534`); `#497` raised `DEFAULT_PIDS_LIMIT=4096` (`CF-0097`); `0674` (`12g`) open (`CF-0098`). |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |       8.8 / 10 (+0.1)       |          8.8 / 10           | HAC: `#490`+`#497` landed `--pids-limit=4096`, `--cpus=2`, `--memory=4g`, `touch_precision` `0.938`, `0` unpinned actions; `2` unpinned Dockerfiles (`0532`) & `0674` open.               |
| 10  | **Observability, Provenance & Knowledge Retention**         |          8.1 / 10           |          7.9 / 10           | HAC: `#493` (`0629` Slice 1) added `TokenUsage` + `elapsed_seconds` on `TurnResult`; offset by `pending` `459 -> 477` (`0636`), `0/6` logs (`0412`), `tokens=null` (`0629` Slice 2).      |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |          8.0 / 10           |          8.5 / 10           | HAC: `0/50` reverts, `ev_err_med` `14.545`, `hot_files` `6 -> 4`; offset by `shallow_wrappers` `274 -> 276` (`0675`) & `held_out_pass_at_1 = NOT_MEASURED` (`0672`).                      |
| 12  | **Agent Loop Efficiency & Inference Economics**             |       6.8 / 10 (+0.4)       |          6.8 / 10           | HAC: `#488` cut Stage 5 `chore(calibration)` CI to `2.13m` med (`6/6`), `dur_med=588.4s`; `0443` Slice 2 (`33` canc `fix(review)`), `0383` (`35.25m` S5 carry), `tokens` `NOT_MEASURED`.  |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.0 / 10** (`8.0` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | HAC jumped `+1.0` on Complexity (`222 -> 51`), `+0.4` Efficiency (`#488` + `dur_med`), `+0.2` Self-Doc & Extensibility, `+0.1` Security (`+0.1` overall to `8.0`).                        |

### Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@f009800b7`)

- **Done well:**
  - `#494` (`0192` Slice 1) cut repo `max_cc` from `222` to `51` (`loop.py` `222 -> 19`), removed `50` non-`# why:`
    prose comments (`114 -> 64`), extracted pure `loop_state.py` (`331L`) with `9` fast subprocess-free tests, and
    tightened `test_complexity_gate.py` (`142 -> 139`).
  - `#488`'s `walk_cancelled` worked 100% live across `6/6` PRs (`#490`–`#494`, `#497`), cutting Stage 5
    `chore(calibration)` CI wait from `9.45–12.47 min` to **`1.90–3.05 min` (`2.13 min` med)** and lowering overall CI
    check cancellations from `18.9%` (`120/634`) to **`13.7%` (`66/483`)**.
  - `#492` introduced typed `GitCommandError(RuntimeError)` and narrowed `flow/pipeline.py` teardown catches
    (`broad_except` `148 -> 147`, `silent_except_pass` `9 -> 8`; plus CodeQL caught a high alert on `044631337` fixed in
    iter 1).
  - `#490` + `#497` added default container resource limits (`--pids-limit=4096`, `--cpus=2`, `--memory=4g`), `#493`
    landed `TokenUsage` + `elapsed_seconds` on `TurnResult`, `#485` populated `duration_seconds` (`588.4s` med) on all 6
    newly calibrated rows, and `touch_set_precision_mean` rose to `0.938` (`0` reverts).
- **Could be better:**
  - Three baseline latch metrics regressed: `shallow_wrappers` (`266 -> 276`; `scripts/check_shallow_wrappers.py` is
    un-wired in `task lint` and skips `scripts/`, `0675`), `unittest_imports` (`184 -> 191` via `#492`
    `test_git_error.py`, `0176`), and `pending_fragment_files` (`423 -> 477` files / `6,128` rows, `0636`).
  - `PR #494` (`03:32:59Z`) still hit `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` (`10s`
    `LedgerLock` contention timeout under concurrent Stage 3 containers even after `#489`, `0676`).
  - `PR #490`'s `--pids-limit=512` and `--memory=4g` caused `CF-0097` (fixed by `#497`) and `CF-0098` (4 GiB OOM on
    `0647` `PR #495`, `0674` `in-progress`), while `CF-0095`/`CF-0096` wasted 25 Stage 4 iterations each on un-flagged
    import-time callers and private helper dependencies (`0546`).
  - Stage 4 `fix(review)` -> `chore(review)` double pushes still cancelled `33` checks across `3/3` resolver passes
    (`0443` Slice 2), `3/6` sync flows incurred `35.25 min` Stage 5 carry-over CI (`0383`), `0/6` flows kept
    `todo/flow-*.log` (`0/18` across 3 batches, `0412`), and HAC CI still runs zero static typechecker (`0533`).
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@f009800b7`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`#484` `benchmark/pass_at_1.py` not yet wired to a held-out suite or
    `ecosystem_audit.py` reader; `0672`).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across all `409` `ACT-CAL` rows; `#493` landed
    `TurnResult` capture, awaiting `0629` Slice 2 `FlowContext`/ledger persistence). `duration_seconds_median` moved off
    `NOT_MEASURED` to `588.4s`.
  - `tool_call_failure_rate` & `context_compaction_loss`: `NOT_MEASURED` (per-turn tool/compaction telemetry not
    persisted in checked-in ledgers; `0629`).
  - `test_flakiness_rate`: `NOT_MEASURED` (read-only audit does not execute multi-seed suites; live `PR #494` Stage 3
    `test_ledger_lock` flake logged under `0676`).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn, `execute->PR` inner
    split, per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` in git ledgers / `0/6` missing
    `todo/flow-*.log` (`0412`).

---

## 0a. Prior Refresh 2026-12-03T02:52:52Z (fifth-merge audit)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`0c4f9a68d` vs `bb33b869c`)                   | `holon-coherence` (`28507d433` vs `3a23cfade`)                                  |
| --------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Non-test Python files / LOC             | 440 / 63,660 (was 438 / 63,408; `+2` / `+252L`)                      | 83 / 13,140 (was 82 / 13,113; `+1` / `+27L`)                                    |
| Test files / LOC / `test_*`             | 464 / 121,241 / 5,637 (was 459 / 120,496 / 5,593)                    | 77 / 23,942 / 1,238 (was 76 / 23,827 / 1,229)                                   |
| Functions / return-typed                | 3,821 / 99.6% (was 3,794 / 99.6%)                                    | 756 / 98.7% (was 696 / 98.7%)                                                   |
| Files > 200L / > 350L / > 400L          | 81 / 21 / 18 (was 80 / 21 / 18)                                      | 16 / 10 / 7 (unchanged)                                                         |
| Largest non-test / max CC / nesting     | `env_registry.py` & `loop.py` 911L / CC 222 / N=10                   | `ab_testing/evaluation.py` 642L / CC 24 / N=7                                   |
| Shallow wrappers                        | 274 (7.2%; was 266 / 7.0%, `+8` regressed)                           | 52 (6.9%; was 51 / 6.7%)                                                        |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), 2 stale, 12 shrinkable        | 0 over, 0 orphaned, 3 stale (`docker_ops.py` 172/221 etc.), 4 shrinkable        |
| Bare / broad `except` / silent `pass`   | 0 / 148 / 9 (unchanged; 2 `except Exception: pass` + 7 typed/script) | 0 / 26 / 5 (`ImportError`/`OSError` in `ca.py`, `host_local.py`, `registry.py`) |
| Docstrings / `# why:` / other prose     | 402 / 723 / 114 (was 403 / 716 / 114)                                | 0 / 0 / 0                                                                       |
| `unittest` imports / test files > 900L  | 190 (`+3` vs prior, `+6` vs base) / 8 (`#486` cut max to 964L)       | 27 / 3 (`test_mitm_addon_sse.py` 1,316L)                                        |
| Import cycles (SCCs) / hubs / unimp.    | 10 SCCs / 10 hubs / 1 (`decomposition_summary`, lazy-exported)       | 1 SCC (`commands.*` re-export; `#104` locked 0 package cycles) / 10 hubs / 2    |
| Unpinned GitHub Actions / Dockerfiles   | 0 (`-36` via `#487`!) / 2 (`Dockerfile` uv & python:3.13-slim)       | 27 / 0                                                                          |
| Pending ledger fragments (files/rows)   | 459 / 5,973 (`+21` files / `+221` rows vs prior; `+36` vs baseline)  | 132 / 1,389 (`16` historical `executions.jsonl` chrono violations)              |
| Reverts (`window=50`) / touch prec.     | 0/50 (0.0%) / 0.937 (was 0.936; recall 0.852)                        | 0/50 (0.0%) / 0.987 (was 0.990; recall 0.985)                                   |
| Calibration `ev_error_med` / `bug_drag` | 14.625 (was 14.69) across 403 rows / 23                              | 0.56 (was 0.555) across 67 rows / 0                                             |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `0c4f9a68d`)

- **Improved (2):** `codebase.src.docstrings_total` `406 -> 402` (`-4`) and
  `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.937` (`+0.002`). Non-latched wins:
  `unpinned_github_actions_count` `36 -> 0` (`#487`), `# why:` comments `710 -> 723` (`+13`), `ev_error_median`
  `14.735 -> 14.625`, `diff_lines_median` `616.5 -> 604.0`, and `test_review_loop.py` (`2,577L`) split `<900L` (`#486`,
  `0` test files `>1,000L` remain).
- **Unchanged (11):** `files_over_350` (`21`), `max_cc` (`222`), `return_typed_pct` (`99.6%`), `bare_except` (`0`),
  `broad_except` (`148`), `silent_except_pass` (`9`), `other_prose_comments` (`114`), `import_cycle_count` (`10`),
  `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits` (`0`).
- **Regressed (3):** `src.shallow_wrappers` `266 -> 274` (`+8`, from `#484` `benchmark/pass_at_1.py` `+4`, `#485`
  `calibration/actual_evidence.py` `+3`, `#483` `fixed_run_failures.py` `+1`; tracked in `0666`),
  `tests.unittest_imports` `184 -> 190` (`+6` vs baseline / `+3` vs prior, from `#486` splitting `test_review_loop.py`
  into 3 files keeping `unittest.mock`; `0176`), and `agent_loop.knowledge.pending_fragment_files` `423 -> 459` (`+36`
  vs baseline / `+21` vs prior; `0636`).

### 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |      `holon-coherence`      | Signals, Deltas & Remediation Links                                                                                                                                        |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |          6.9 / 10           |       8.7 / 10 (+0.4)       | HAC: 10 SCCs (`0531`). Coherence: `COH #104` broke `hybrid_cache<->proxy` & locked `BASELINE_CYCLE_EDGES={}` (`0` package cycles; `commands.*` `__init__` SCC remains).    |
|  2  | **Modularity, Cohesion & File Sizing**                      |       7.3 / 10 (-0.1)       |          8.0 / 10           | HAC: 21 >350L, `shallow_wrappers` regressed `266 -> 274` (`0666`), 1 orphaned + 2 stale overrides (`0585`). Coherence: 10 >350L, 3 stale overrides (`0637`).               |
|  3  | **Complexity & Control Flow**                               |          6.0 / 10           |          8.0 / 10           | HAC: `run_review_loop` CC 222 (`0192`), `planner.py:main` CC 51, `_run_review_stage_body` CC 49 / nesting 10, 29 `# noqa`. Coherence: max CC 24, max nesting 7.            |
|  4  | **Clean Code & Idiomatic Python**                           |          7.5 / 10           |          8.1 / 10           | HAC: 99.6% return-typed, mypy gate, 91 direct env reads (`0223`), 73 `sys.exit` (`0534`). Coherence: 98.7% return-typed, mypy gate, 5 env reads, 37 `sys.exit`.            |
|  5  | **Intention-Revealing & Self-Doc Code**                     |          8.8 / 10           |          8.5 / 10           | HAC: docstrings `403 -> 402` and `# why:` `716 -> 723` (`0153`). Coherence stays `0 / 0 / 0` across 83 source files.                                                       |
|  6  | **Extensibility & Plug-in Seams**                           |          7.3 / 10           |          8.1 / 10           | Unchanged (`RunnerSpec` & `Cleaner` protocols in place; qualitative review loop object decomposition `0192` and Coherence `ProviderFormat` seam `0527` still pending).     |
|  7  | **Testability, Verification & Determinism**                 |       8.3 / 10 (+0.1)       |          8.6 / 10           | HAC: `#486` split `test_review_loop.py` (`2,577L`, `0` >1,000L left) & `#489` fixed `test_ledger_lock`/`test_process_reaper` load flakes; offset by `unittest` `187->190`. |
|  8  | **Error Handling, Resilience & Failure Modes**              |       9.0 / 10 (+0.1)       |       8.4 / 10 (+0.1)       | HAC `#483` capped fixed-head CI wait (`180s`) & `#489` hardened `LedgerLock` backoff (`0667`). Coherence `main` (`28507d433`) returned 100% green (`0668` open for gate).  |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |       8.7 / 10 (+0.3)       |          8.8 / 10           | HAC: `#487` pinned all `36` GitHub Actions (`0` unpinned!), `touch_precision` `0.937`; `2` unpinned Dockerfiles (`0532`). Coherence: `27` unpinned actions (`0669`).       |
| 10  | **Observability, Provenance & Knowledge Retention**         |          8.1 / 10           |          7.9 / 10           | HAC: `#485` wired Stage 5 `ACT-CAL` telemetry readers, offset by pending fragments `438 -> 459` (`0636`) & `0/7` logs (`0412`). Coherence: `132` fragments (`0620`).       |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |       8.0 / 10 (+0.2)       |          8.5 / 10           | HAC: `#484` added `benchmark/pass_at_1.py` (`0672` to wire into `ecosystem_audit.py`), `ev_err_med` `14.625`, `0/50` reverts. Coherence: `0.56` `ev_err_med`, `0` drag.    |
| 12  | **Agent Loop Efficiency & Inference Economics**             |       6.4 / 10 (+0.2)       |          6.8 / 10           | HAC: `#488` landed `walk_cancelled` (`0443`/`0383`), Neon `med 30.95m` vs Opus `59.59m`; `71.2%` bookkeeping CI heads, `duration`/`tokens` `NOT_MEASURED` (`0665`).        |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **7.9 / 10** (`7.8` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | HAC gained across resilience, security/pinning, verification & evals (`+0.2`); Coherence gained on 0-cycle lock (`#104`) and green `main` (`+0.1`).                        |

### Done Well, Could Be Better & `NOT_MEASURED` Gaps

- **Done well:**
  - `holon-agentic-coder`: `#487` eliminated all `36` unpinned GitHub Actions across `13` workflows
    (`unpinned_github_actions_count = 0`); `#486` split `test_review_loop.py` (`2,577L`) leaving `0` test files
    `>1,000L` (max `964L`); `#489` resolved Stage 3 load flakes in `test_ledger_lock.py`/`test_process_reaper.py`;
    `#483`, `#484`, `#485`, `#488` all merged cleanly with `0` reverts and `touch_set_precision_mean = 0.937`.
    `gemini-4-neon` runs (`#488`, `#489`) finished in `23.14–38.75 min` (`med 30.95m`) vs Opus `med 59.59m`.
  - `holon-coherence`: `#104` (`28507d433`) broke the final `hybrid_cache <-> proxy` cycle, locked
    `test_import_cycle_ratchet.py` at `0` package cycles, and returned `main` to 100% green across all `5` workflows
    while keeping `0 / 0 / 0` docstrings/comments.
- **Could be better:**
  - `holon-agentic-coder`: Three baseline latch metrics regressed (`shallow_wrappers` `266 -> 274` under `0666`,
    `unittest_imports` `187 -> 190` via `#486` under `0176`, `pending_fragment_files` `438 -> 459` under `0636`); `0/7`
    flows kept `todo/flow-*.log` (`0412`, `0/12` across two consecutive batches); `4/4` non-sync flows still hit the
    `+24–31 s` Stage 4->5 double push (before `#488` landed at `02:40:54Z`) and `3/7` hit `7.05–26.28 min` Stage 5
    carry-over CI waits (`0383`); and `CF-0094` spent 12 Wave 1/2 flows on Opus instead of `gemini-4-neon` (`0671`).
  - `holon-coherence`: `make.yml` and `test-unit.yml` still run `bookkeeping-gate` inside `macos-latest` (`0668`); `27`
    unpinned actions (`0669`); `test_mitm_addon_sse.py` at `1,316L` (`0670`); `132` pending fragments + `16` chrono
    violations (`0620`); `3` stale budget overrides (`0637`).
- **Explicit `NOT_MEASURED` Instrumentation Gaps (both repos unless noted):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`#484` added `benchmark/pass_at_1.py`, but no held-out task suite or
    `ecosystem_audit.py` reader is wired yet; `0672` new).
  - `tokens_per_verified_merge` & `duration_seconds_median`: `NOT_MEASURED` (`#485` wired Stage 5 `ACT-CAL` readers for
    `elapsed_seconds`/`tokens`/`tool_call_failures`, but merged after `#488`/`#489` calibrated and Stage 3/4 still omit
    `tokens`/`tool_call_failures` on `executions.jsonl`; `0665` in-progress, `0629` todo).
  - `tool_call_failure_rate` & `context_compaction_loss`: `NOT_MEASURED` (per-turn tool/compaction telemetry not
    persisted in checked-in ledgers; `0665`).
  - `test_flakiness_rate`: `NOT_MEASURED` (read-only audit does not run multi-seed suites; `#489` fixed the Stage 3
    `test_ledger_lock`/`test_process_reaper` load flakes seen on `3/5` Opus flows).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, `execute->PR create` inner split,
    per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` in git ledgers / `0/7` missing
    `todo/flow-*.log` (`0412`).

---

## 0b. Prior Refresh 2026-12-03T01:13:27Z (fifth-merge audit)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`bb33b869c` vs `c176d4a3a`)                   | `holon-coherence` (`3a23cfade`)                                                 |
| --------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Non-test Python files / LOC             | 438 / 63,408 (was 436 / 63,349; `+2` / `+59L`)                       | 82 / 13,113                                                                     |
| Test files / LOC / `test_*`             | 459 / 120,496 / 5,593 (was 456 / 119,914 / 5,556)                    | 76 / 23,827 / 1,229                                                             |
| Functions / return-typed                | 3,794 / 99.6% (was 3,785 / 99.6%)                                    | 696 / 98.7%                                                                     |
| Files > 200L / > 350L / > 400L          | 80 / 21 / 18 (unchanged)                                             | 16 / 10 / 7                                                                     |
| Largest non-test / max CC / nesting     | `env_registry.py` & `loop.py` 911L / CC 222 / N=10                   | `ab_testing/evaluation.py` 642L / CC 24 / N=7                                   |
| Shallow wrappers                        | 266 (7.0%; unchanged)                                                | 51 (6.7%)                                                                       |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), 2 stale                       | 0 over, 0 orphaned, 3 stale (`docker_ops.py` 172/221 etc.)                      |
| Bare / broad `except` / silent `pass`   | 0 / 148 / 9 (unchanged; 2 `except Exception: pass` + 7 typed/script) | 0 / 26 / 5 (`ImportError`/`OSError` in `ca.py`, `host_local.py`, `registry.py`) |
| Docstrings / `# why:` / other prose     | 403 / 716 / 114 (was 406 / 710 / 114)                                | 0 / 0 / 0                                                                       |
| `unittest` imports / test files > 900L  | 187 (`+3` regressed) / 8 (was 9; `#477` split `test_local_llm.py`)   | 27 / 3 (`test_mitm_addon_sse.py` 1,316L)                                        |
| Import cycles (SCCs) / hubs / unimp.    | 10 SCCs / 10 hubs / 1 (`decomposition_summary`, lazy-exported)       | 1 SCC (`commands.*`) / 10 hubs / 2 (`normalise`, `translation` pkg `__init__`)  |
| Unpinned GitHub Actions / Dockerfiles   | 36 (`+2`) / 2 (`Dockerfile` uv & python:3.13-slim)                   | 27 / 0                                                                          |
| Pending ledger fragments (files/rows)   | 438 / 5,752 (`+15` files / `+128` rows regressed)                    | 129 / 1,372 (`19` historical `executions.jsonl` chrono order)                   |
| Reverts (`window=50`) / touch prec.     | 0/50 (0.0%) / 0.936 (was 0.935; recall 0.849)                        | 0/50 (0.0%) / 0.990 (recall 0.985)                                              |
| Calibration `ev_error_med` / `bug_drag` | 14.69 (was 14.735) across 396 rows / 23                              | 0.555 across 66 rows / 0                                                        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `bb33b869c`)

- **Improved (2):** `codebase.src.docstrings_total` `406 -> 403` (`-3`; `#479`, `#480`) and
  `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.936` (`+0.001`). Non-latched wins: `# why:` comments
  `710 -> 716` (`+6`), `ev_error_median` `14.735 -> 14.69`, `diff_lines_median` `616.5 -> 611.0`, and
  `test_local_llm.py` (`1,289L`) split into `<700L` modules (`#477`).
- **Unchanged (12):** `files_over_350` (`21`), `max_cc` (`222`), `shallow_wrappers` (`266`), `return_typed_pct`
  (`99.6%`), `bare_except` (`0`), `broad_except` (`148`), `silent_except_pass` (`9`), `other_prose_comments` (`114`),
  `import_cycle_count` (`10`), `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits` (`0`).
- **Regressed (2):** `tests.unittest_imports` `184 -> 187` (`+3`, from `#477` splitting `test_local_llm.py` into 3 new
  files still importing `unittest`; `0176`) and `agent_loop.knowledge.pending_fragment_files` `423 -> 438` (`+15`;
  `0636`). `unpinned_github_actions_count` also moved `34 -> 36` (`+2` from `#478` `make.yml`; `0662`).

### 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |      `holon-coherence`      | Signals, Deltas & Remediation Links                                                                                                                                            |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
|  1  | **Clean Architecture & Layer Boundaries**                   |          6.9 / 10           |          8.3 / 10           | HAC: 10 SCCs (`loop<->calibrate`, `runners`, `launcher`, `executor`). Coherence: 1 SCC (`commands.*`; `COH #104` open for `hybrid_cache<->proxy`). (`0531`, `0527`)            |
|  2  | **Modularity, Cohesion & File Sizing**                      |          7.4 / 10           |          8.0 / 10           | HAC: 21 files >350L, 266 shallow wrappers (7.0%), 1 orphaned + 2 stale budget overrides (`0585`, `0666`). Coherence: 10 >350L, 3 stale overrides (`0637`).                     |
|  3  | **Complexity & Control Flow**                               |          6.0 / 10           |          8.0 / 10           | HAC: `run_review_loop` CC 222 (`0192`), `planner.py:main` CC 51, `_run_review_stage_body` CC 49 / nesting 10, 29 `# noqa`. Coherence: max CC 24, max nesting 7.                |
|  4  | **Clean Code & Idiomatic Python**                           |          7.5 / 10           |          8.1 / 10           | HAC: 99.6% return-typed, mypy gate, 91 direct env reads (`0223`), 73 `sys.exit` (`0534`). Coherence: 98.7% return-typed, mypy gate, 5 env reads, 37 `sys.exit`.                |
|  5  | **Intention-Revealing & Self-Doc Code**                     |          8.8 / 10           |          8.5 / 10           | HAC: `#479` & `#480` cut docstrings `406 -> 403` and grew `# why:` `710 -> 716` (`0153`). Coherence stays `0 / 0 / 0` across 82 source files.                                  |
|  6  | **Extensibility & Plug-in Seams**                           |          7.3 / 10           |          8.1 / 10           | Unchanged (`RunnerSpec` & `Cleaner` protocols in place; qualitative review loop object decomposition `0192` still pending).                                                    |
|  7  | **Testability, Verification & Determinism**                 |          8.2 / 10           |          8.6 / 10           | HAC: `#477` split `test_local_llm.py` (`1,289L`), `test_*` `5,593`; offset by `unittest` `184->187` (`0176`) & `5/5` flows hitting `test_ledger_lock` flake (`0667`).          |
|  8  | **Error Handling, Resilience & Failure Modes**              |       8.9 / 10 (+0.1)       |          8.3 / 10           | HAC `#475` scoped spend-limit cooldowns to `(provider, model)` (`0659`) & `#480` stopped `--skip-post` pending-CI halts (`0660`). Coherence `Run Make` red on `main` (`0668`). |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |          8.4 / 10           |          8.8 / 10           | HAC: `touch_precision` `0.936`, 36 unpinned actions (`0662`), 2 unpinned `Dockerfile` bases (`0532`). Coherence: 0.990 precision, 27 unpinned actions (`0669`).                |
| 10  | **Observability, Provenance & Knowledge Retention**         |          8.1 / 10           |          7.9 / 10           | HAC: pending fragments `423 -> 438` (`0636`), `0/5` flows logged (`0412`). Coherence: `129` fragments & `19` historical chrono violations in `executions.jsonl` (`0620`).      |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |          7.8 / 10           |          8.5 / 10           | HAC: `0/50` reverts, `ev_err_med 14.69`, `23` bug-drag rows, `held_out_pass_at_1 = NOT_MEASURED` (`0664`). Coherence: `0/50` reverts, `ev_err_med 0.555`, `0` drag.            |
| 12  | **Agent Loop Efficiency & Inference Economics**             |          6.2 / 10           |          6.8 / 10           | HAC: `14/21` (66.7%) CI heads bookkeeping, `5/5` Stage 4->5 double push (`0443`/`0383`), `11.43m` unlogged exec->PR gap (`0412`), `duration`/`tokens` `NOT_MEASURED` (`0665`). |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **7.7 / 10** (`7.9` 10-asp) | **8.2 / 10** (`8.4` 10-asp) | HAC resilience gained (`+0.1` Aspect 8) while efficiency (`6.2`) reflects Stage 4->5 double push, load-flaky `test_ledger_lock`, and missing logs/tokens.                      |

### Done Well, Could Be Better & `NOT_MEASURED` Gaps

- **Done well:**
  - `holon-agentic-coder`: `#478` (`0403`) proved the `ubuntu-latest` `macOS gate` `runs-on` redirect without breaking
    required status checks (`2.37 m` on `1209f0d3e` once parent CI succeeded); `#475` (`0659`), `#477` (`0663`), `#479`
    (`0608`), and `#480` (`0660`) all landed cleanly with `bb33b869c` `main` 100% green (`Test - Unit` passed at
    `01:06:51Z`), `0` reverts, `0` bare `except:`, and improved touch-set precision (`0.936`).
  - `holon-coherence`: maintains `0 / 0 / 0` docstrings/comments across 82 source files, max CC `24`, `ev_error_median`
    `0.555`, `0` bug-drag rows, and `0.990` touch precision.
- **Could be better:**
  - `holon-agentic-coder`: `5/5` flows hit `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave`
    (`15+` Stage 3 test failures, `0667`); `5/5` flows still hit the `27–37 s` Stage 4->5 double push forcing
    `43.67 min` of Stage 5 macOS tests on `4/5` PRs (`0443`/`0383`); `0/5` flows wrote `todo/flow-*.log`, leaving a
    `7.07–11.67 m` (`11.43 m` med) `execute -> PR created` bottleneck unattributable (`0412`).
  - `holon-coherence`: `main` (`3a23cfade`) `Run Make` failed (`make (macos-latest)` cancelled after `17m28s` queueing)
    and lacks the `ubuntu-latest` `macOS gate` (`0668`); `27` unpinned actions (`0669`); `test_mitm_addon_sse.py` at
    `1,316L` (`0670`); `129` pending fragments + `19` historical chrono violations (`0620`).
- **Explicit `NOT_MEASURED` Instrumentation Gaps (both repos unless noted):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (no held-out eval runner wired into `ecosystem-audit` yet; `0664` in-progress).
  - `tokens_per_verified_merge` & `duration_seconds_median`: `NOT_MEASURED` (`tokens: null` and `duration_seconds: null`
    in all `396` HAC / `66` Coherence `ACT-CAL` rows; `0665` in-progress, `0629` todo).
  - `tool_call_failure_rate` & `context_compaction_loss`: `NOT_MEASURED` (per-turn tool/compaction telemetry not
    persisted in checked-in ledgers; `0665`).
  - `test_flakiness_rate`: `NOT_MEASURED` (read-only audit does not run multi-seed suites; live `5/5` Stage 3 load
    flakes logged under `0667`).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, `execute->PR create` inner split,
    per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` in git ledgers / `0/5` missing
    `todo/flow-*.log` (`0412`).

---

## 0c. Prior Refresh 2026-12-02T23:01:41Z (fifth-merge audit)

| Metric (`src/` & repo)                 | `holon-agentic-coder` (`c176d4a3a`)                  | `holon-coherence` (`3a23cfa`)                   |
| -------------------------------------- | ---------------------------------------------------- | ----------------------------------------------- |
| Source files / LOC (`src/`)            | 397 / 56,187 (was 395 / 55,559 at `1ecfcee68`)       | 70 / 11,274 (unchanged from `3ef4677`)          |
| Test files / LOC / `test_*`            | 451 / 119,057 / 5,556 (was 437 / 115,822 / 5,369)    | 75 / 23,426 / 1,229 (was 70 / 21,953 / 1,137)   |
| Functions / return-typed (`src/`)      | 3,345 / 99.6% (was 3,282 / 99.5%)                    | 614 / 98.7% (unchanged)                         |
| Files > 200L / > 350L / > 400L         | 67 / 19 / 16 (was 64 / 19 / 16)                      | 16 / 10 / 7 (unchanged)                         |
| Largest module / max CC                | `flow/review/loop.py` 950L / CC 222 (was 950L / 215) | `ab_testing/evaluation.py` 642L / CC 24         |
| Module budget overrides                | 1 missing (`calibration.py`), 2 stale, 16 shrinkable | 3 stale (`docker_ops.py` 172/221 etc.), 12 shr. |
| Bare / broad `except` / silent `pass`  | 0 / 141 / 2 (broad was 140)                          | 0 / 26 / 0 (unchanged)                          |
| Docstrings / `# why:` / other prose    | 92 / 700 / 84 (was 94 / 676 / 80)                    | 0 / 0 / 0 (unchanged)                           |
| Live import-cycle directed edges (AST) | 29 (32 in `BASELINE_CYCLE_EDGE_COUNTS`; 3 stale)     | 2 (`hybrid_cache <-> proxy`; #104 open for 0)   |
| Pending ledger fragments (files/rows)  | 423 / 5,624 (was 413 files)                          | 129 / 1,372 (was 131 files)                     |

|  #  | Aspect                                     | `holon-agentic-coder` | `holon-coherence` | What moved since `1ecfcee68` / `3ef4677`                                                                                                                                     |
| :-: | ------------------------------------------ | :-------------------: | :---------------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | Clean Architecture & Layer Boundaries      |       6.9 / 10        |     8.3 / 10      | HAC: 29 live cyclic edges (`3` stale baseline entries). Coherence: 2 live cyclic edges (`hybrid_cache <-> proxy`); PR `#104` open for 0.                                     |
|  2  | Modularity, Cohesion & File Sizing         |       7.4 / 10        |     8.0 / 10      | Unchanged (`loop.py` 950/950L, `0585`; Coherence `3` stale overrides `0637`).                                                                                                |
|  3  | Complexity & Control Flow                  |       6.0 / 10        |     8.0 / 10      | `run_review_loop` 950L / CC 222 (`0192`); `planner.py:main` CC 51; `_run_review_stage_body` CC 49.                                                                           |
|  4  | Clean Code & Idiomatic Python              |       7.5 / 10        |     8.1 / 10      | HAC return typing 99.6%; Coherence 98.7%.                                                                                                                                    |
|  5  | Intention-Revealing & Self-Doc Code        |    8.8 / 10 (+0.1)    |     8.5 / 10      | HAC `#470` restored 15 reason comments (`# why:` 676->700); `#473` trimmed 2 docstrings (`94->92`). Coherence stays 0/0/0.                                                   |
|  6  | Extensibility & Plug-in Seams              |       7.3 / 10        |     8.1 / 10      | Unchanged.                                                                                                                                                                   |
|  7  | Testability & Verification Quality         |    8.2 / 10 (+0.1)    |     8.6 / 10      | HAC `test_*` grew to 5,556; `#471` fixed `executions/E-*.md` Prettier hygiene gate; `Test - Stress` flaked once on `ff77b3bf`, green on `c176d4a3a`.                         |
|  8  | Error Handling, Resilience & Failure Modes |    8.8 / 10 (+0.2)    |     8.3 / 10      | HAC `#472` (Stage 5 fail-closed), `#473` (`CANCELLED`/`STALE` + noise rerun + log tails), `#474` (Stages 2–4 model step-down). `0660`, `0661`, `0659` remain.                |
|  9  | Security, Isolation & Secret Hygiene       |       8.4 / 10        |  8.8 / 10 (+0.1)  | Coherence `#105` enforces admin `User` actor + intent `module_budget_change` check on `module_budgets.json` bypasses.                                                        |
| 10  | Observability, Provenance & Config         |       8.1 / 10        |     7.9 / 10      | HAC `#473` captures `failing_test_ids` & `log_tail`; offset by `423` pending fragments (`0636`), `129` Coherence (`0620`), unlogged steps (`0412`).                          |
|     | **Overall**                                |     **7.8 / 10**      |   **8.4 / 10**    | HAC gains in self-doc, verification & quota resilience (held at 7.8 by `loop.py` CC 222, `0403`/`0660`/`0661`, `0636`); Coherence steady at 8.4 (`#104` ready for 0 cycles). |

- **Operational & CI findings (2026-12-01–2026-12-02):**
  - Hosted `macos-latest` runner starvation queued macOS legs `10 min–33.1 h` across `#105`, `#470`–`#474`, and `main`
    run `46750522745` (`25.1 h` on `shard 2`), while in-job `bookkeeping-gate` still requested `macos-latest` runners on
    bookkeeping commits (`0403` extended to move `bookkeeping-gate` to an `ubuntu-latest` gate job) and Stage 4->5
    `24–38 s` double pushes cancelled `chore(review)` and forced full macOS unit runs on `chore(calibration)` across
    `7/7` flows (`0443` / `0383`).
  - `--skip-post` reviewer container CI wait + `verdict.py:69` halted `#470` for `92.4 min` (`0660`), and Stage 4
    fixed-head settle wait blocked `#471`/`#473` resolver pushes `21.4–29.55 min` on queued `macos-latest` legs
    (`0661`).

---

## 0d. Prior Refresh 2026-12-01T07:36:03Z (session start)

> **2026-12-01T12:48:01Z session-start check:** `0` target commits landed since `07:36:03Z` (`holon-agentic-coder`
> remains at `1ecfcee68`, `holon-coherence` at `3ef4677`), so all `src/` metrics and aspect scores below (`7.8 / 10`
> HAC, `8.4 / 10` Coherence) are unchanged. Operational/runtime inspection added remediation bean **`0659`** (high:
> `preflight_cooldown.py` provider-only key locks out `claude-opus-5-5` after a `claude-fable-5-2` model spend limit)
> and confirmed root-cause details on `0647` (`runners/antigravity.py` hardcoded `gemini-3.8-flash*` vs `agy models`),
> `0658`, and `0416`.

Re-measured with the same AST and tokenizer script at `holon-agentic-coder@1ecfcee68` (+5 PRs `#465–#469`) and
`holon-coherence@3ef4677` (+4 PRs `#96`, `#101–#103`).

| Metric (`src/`)                     | `holon-agentic-coder`                        | `holon-coherence`             |
| ----------------------------------- | -------------------------------------------- | ----------------------------- |
| Source files / LOC                  | 395 / 55,559 (was 391 / 55,125)              | 70 / 11,274 (was 68 / 11,243) |
| Functions / return-typed            | 3,282 / 99.5%                                | 614 / 98.7%                   |
| Files > 200L / > 350L / > 400L      | 64 / 19 / 16 (was 64 / 20 / 16)              | 16 / 10 / 7 (unchanged)       |
| Largest module / max CC             | `flow/review/loop.py` 950L / 215 (unchanged) | `evaluation.py` 642L / 24     |
| Bare / broad `except`               | 0 / 140 (unchanged)                          | 0 / 26 (unchanged)            |
| Docstrings / `# why:` / other prose | 94 / 676 / 80 (`# why:` was 645)             | 0 / 0 / 0                     |
| Pending ledger fragments (files)    | 413 (was 393)                                | 131 (was 114)                 |

| Aspect                        | HAC            | Coherence      | What moved                                                                                                                                    |
| ----------------------------- | -------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 4 Clean code                  | 7.5            | 8.1 (+0.1)     | Coherence `#103` removed the last direct env reads.                                                                                           |
| 5 Self-doc code               | 8.7 (+0.1)     | 8.5            | HAC `#466` restored 22 reason comments (`# why:` 645→676).                                                                                    |
| 7 Testability                 | 8.1            | 8.6 (+0.2)     | Coherence `#102` adds a pinned mypy gate over `src`; `#96` a fail-closed bookkeeping CI gate.                                                 |
| 8 Error handling & resilience | 8.6 (+0.1)     | 8.3            | HAC `#465` quota stop record, `#469` resolver push waits for the whole CI run.                                                                |
| 10 Observability & provenance | 8.1 (+0.1)     | 7.9 (+0.1)     | HAC `#468` names the evaluating agent in ACT-CAL rows; Coherence `#101` bounds wire logs.                                                     |
| **Overall**                   | **7.8 (+0.1)** | **8.4 (+0.1)** | Other aspects unchanged. Open gaps: `run_review_loop` (`0192`), fragments (`0636`, `0620`), flow artifacts failing Prettier (`0650`, `0656`). |

---

## 1. Scorecard

| Metric (`src/`)                        |                                                               `holon-agentic-coder` |                             `holon-coherence` |
| -------------------------------------- | ----------------------------------------------------------------------------------: | --------------------------------------------: |
| Source files / LOC                     |                                               391 `.py` / 55,125 (was 388 / 54,039) |           68 `.py` / 11,243 (was 68 / 11,183) |
| Test files / LOC / `test_*`            |                                   437 / 115,822 / 5,369 (was 432 / 112,592 / 5,226) | 70 / 21,953 / 1,137 (was 69 / 21,195 / 1,097) |
| Functions / return-typed               |                                                                       3,217 / 99.5% |                                   603 / 98.7% |
| Files > 200L / > 350L / > 400L         |                                                     64 / 20 / 16 (was 61 / 20 / 17) |                 16 / 10 / 7 (was 16 / 10 / 7) |
| Largest module                         |                                            `flow/review/loop.py` 950L (budget 950L) |               `ab_testing/evaluation.py` 645L |
| Max cyclomatic complexity              | 215 (`run_review_loop`), then 49 (`planner.py:main`), 47 (`_run_review_stage_body`) |            24 (`normalize_anthropic_request`) |
| Bare `except:` / broad / silent pass   |                                                                         0 / 140 / 2 |                                    0 / 26 / 0 |
| Docstrings (function / module / class) |                                                             73 / 17 / 6 (unchanged) |                                     0 / 0 / 0 |
| Comments: `# why:` / other prose       |                                                             645 / 80 (was 608 / 82) |                                         0 / 0 |
| Pending ledger fragments (files/rows)  |                                                       393 / 5,310 (was 372 / 4,985) |                   114 / 1,042 (was 105 / 881) |

|  #  | Aspect                                     | `holon-agentic-coder` |  `holon-coherence`  | What moved                                                                                                                                                                             |
| :-: | ------------------------------------------ | :-------------------: | :-----------------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | Clean Architecture & Layer Boundaries      |    6.9 / 10 (+0.1)    |   8.3 / 10 (+0.2)   | HAC `#459` removed the `preflight↔preflight_cooldown` cycle that broke `main`. Coherence `#95` extended the cycle ratchet to root modules and `#97` put the cleaner behind a protocol. |
|  2  | Modularity, Cohesion & File Sizing         |       7.4 / 10        |      8.0 / 10       | No movement: HAC still has 20 modules over 350L and `loop.py` sits at its 950L cap (`0585`, `0192`); Coherence has 10 over 350L (`0637`).                                              |
|  3  | Complexity & Control Flow                  |       6.0 / 10        |      8.0 / 10       | `run_review_loop` stays at CC 215; every Stage 4 fix this week (`#462`, `#463`) had to work around it (`0192`, `0531`).                                                                |
|  4  | Clean Code & Idiomatic Python              |       7.5 / 10        |   8.0 / 10 (+0.1)   | Coherence `#98` routed the remaining command, container and host env reads through settings (`0634`).                                                                                  |
|  5  | Intention-Revealing & Self-Doc Code        |    8.6 / 10 (+0.1)    |      8.5 / 10       | HAC `#457` and `#458` restored reason comments (`# why:` 608→645); 96 docstrings and 80 non-why comments remain in `src/` (`0608`).                                                    |
|  6  | Extensibility & Plug-in Seams              |    7.3 / 10 (+0.2)    |   8.1 / 10 (+0.1)   | HAC `#460` made `RunnerSpec` the single source for mounts, defaults and model discovery (`0535` completed). Coherence `#97` added the cleaner protocol (`0527`).                       |
|  7  | Testability & Verification Quality         |    8.1 / 10 (+0.2)    |      8.4 / 10       | HAC `main` is green again after `#459` (`0639`); `test_*` 5,226→5,369. `test_review_loop.py` is 2578L.                                                                                 |
|  8  | Error Handling, Resilience & Failure Modes |    8.5 / 10 (+0.1)    |      8.3 / 10       | `#462` (main-baseline guard) and `#463` (Stage 5 fails closed) landed; a Docker engine restart still ends every live stage (`0424`, `0630`).                                           |
|  9  | Security, Isolation & Secret Hygiene       |       8.4 / 10        |      8.7 / 10       | No movement (`0532`, `0633`).                                                                                                                                                          |
| 10  | Observability, Provenance & Config         |    8.0 / 10 (-0.1)    |   7.8 / 10 (+0.1)   | HAC: images carry no source commit, so merged fixes ran undeployed unseen (`0652`); pending fragments grew (`0636`); 6 of 11 flows kept no log (`0412`).                               |
|     | **Overall**                                |  **7.7 / 10 (+0.1)**  | **8.3 / 10 (+0.1)** | Both repositories improve by 0.1; the largest open risk is operational, not structural: the role images are three days behind `main` (`0646`, `0652`).                                 |

---

## 2. Done Well and Could Be Better

### `holon-agentic-coder`

- **Done well:** `main` returned to green (`#459`); two fail-closed guards landed in Stage 4 and Stage 5 (`#462`,
  `#463`); `RunnerSpec` became single-source (`#460`); plan and calibration fences are formatted at write time (`#461`);
  reason comments restored (`#457`, `#458`); no new docstrings and no new bare catches.
- **Could be better:** `run_review_loop` (CC 215, 950L, at its budget) is where every Stage 4 change collides (`0192`);
  role images are not stamped with a commit and are three days stale (`0652`, `0646`); the engine writes flow artifacts
  that fail its own target gates (`0650`); 393 pending ledger fragments (`0636`); six of eleven flows kept no log
  (`0412`).

### `holon-coherence`

- **Done well:** three small single-purpose PRs (`#95`, `#97`, `#98`), zero docstrings and zero prose comments across
  138 Python files, return typing at 98.7%, no silent catches.
- **Could be better:** PR `#96` has run 11 review iterations without consensus (`0588`, `0650`); the mypy gate is parked
  on a false scope assumption (`0530`, `0648`); 10 modules over 350L (`0637`); 114 pending fragments (`0620`).

---

## 3. Remediation Matrix (changes since 2026-11-28)

| Area                               | Priority | Status at `4f46380e5` / `5e24c3b`                                                                    | Bean                      |
| ---------------------------------- | :------: | ---------------------------------------------------------------------------------------------------- | ------------------------- |
| Burst-merge `main` breakage        |  `high`  | Closed by `#459`; speculative recheck before burst merges still open.                                | ~~`0639`~~, `0458`        |
| Runner registration                | `normal` | Closed by `#460`.                                                                                    | ~~`0535`~~                |
| Stage 4/5 baseline and fail-closed |  `high`  | `#462` closed `0619`; `#463` landed the first slice of `0617`.                                       | ~~`0619`~~, `0617`        |
| Flow artifacts fail target gates   |  `high`  | `#461` closed the plan-fence case; executions Prettier case open.                                    | ~~`0645`~~, `0650`        |
| Deployed image provenance          |  `high`  | New: images carry no source commit; `agent-claude` predates `#459`–`#463`.                           | **`0652`** (new), `0646`  |
| Post-merge rebuild                 | `normal` | New: one rebuild per merge, run concurrently, each failing the same way.                             | **`0653`** (new), `0595`  |
| Flow state and next recommendation |  `high`  | New: four state files disagree with GitHub; stale resume recommendations.                            | **`0654`** (new)          |
| Resume preflight                   |  `high`  | New: ledger repeats `CF-0061`/`CF-0086` and `CF-0084`/`CF-0085`/`CF-0088` need a script, not a rule. | **`0655`** (new)          |
| Engine restart resilience          |  `high`  | Two Docker engine restarts ended seven stage runs (71.6 min of planner and executor work discarded). | `0424` (extended), `0630` |
| Timing and logs                    | `normal` | Six of eleven flows unlogged; resolver, push and CI waits inside Stage 4 not logged as steps.        | `0412` (extended), `0629` |
| Intent drafting                    |  `high`  | Intent files grew from about 7 KB to 17–24 KB; size check added to the scope-check bean.             | `0648` (extended)         |
| Review loop decomposition          |  `high`  | Unchanged: CC 215, 950L.                                                                             | `0192`, `0531`            |
| Pending ledger fragments           |  `high`  | HAC 393 files / 5,310 rows; Coherence 114 / 1,042; bot token still not configured.                   | `0636`, `0620`            |

All other rows of the 2026-11 matrix are unchanged.
