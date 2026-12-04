# Holon Ecosystem Architecture & Source-Code Audit (2026-12-04T02:53:39Z)

**Refreshed:** 2026-12-04T02:53:39Z (`holon-agentic-coder@693f817890`, +21 PRs `#542`, `#546`, `#547`, `#549`–`#565`,
`#567` since `063d0f67dc`; `holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-12-03T23-08-37Z.md](ecosystem-audit-report-2026-12-03T23-08-37Z.md)
(2026-12-03T23:08:37Z, `holon-agentic-coder@063d0f67dc`, `holon-coherence@28507d433`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**JSON snapshots:** `todo/ecosystem-audit-report-2026-12-04T02-43-59Z.json` (and pointer
`todo/ecosystem-audit-latest-hac.json`)  
**Remediation beans added or extended by this refresh:** `0693`, `0694`, `0695` (new); `0176`, `0384`, `0412`, `0443`,
`0537`, `0636`, `0687` (extended); `0565`, `0679`, `0686`, `0688`, `0689`, `0690`, `0691` (closed on merge); `0152`,
`0379` (progressed on merge, remain `in-progress`)

**Method note:** all metrics below were measured read-only inside throwaway detached `origin/main` worktrees via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` and `measure_agent_loop.py` at
`holon-agentic-coder@693f817890` (`693f8178909d68f8c57b3636e03b9350bcba3cfe`), scanning all non-test `.py` trees
(`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per aspect (advisory only; no
hard gate yet)**.

---

## 1. Metrics Summary (`holon-agentic-coder@693f817890` vs `063d0f67dc`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`693f817890` vs `063d0f67dc`)                                                                                 | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------- |
| Non-test Python files / LOC             | 462 / 65,888 (was 456 / 65,730; `+6` / `+158L`)                                                                                      | 83 / 13,140                            |
| Test files / LOC / `test_*`             | **488** / 128,526 / **5,868** (was 485 / 127,132 / 5,824; `+1,394L` / `+44`)                                                         | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,987 / **100.0%** (`3,987/3,987`; unchanged from `3,979/3,979`)                                                                     | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L / > 900L | 93 / **18** / **15** / **2** (was 91 / 19 / 16 / 3; `env_registry.py` `911 -> 32L` via `#567`)                                       | 16 / 10 / 7 / 0                        |
| Largest non-test / max CC / nesting     | `loop.py` 945L / **CC 19** (`_finalize_loop` & 3 others; was 23, **`0` functions `CC >= 20`**!) / `N=6`                              | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | **260** (6.5%; unchanged, **`-6` vs baseline `266`**)                                                                                | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), **5 stale** (`env_registry`, `agent_defaults`, `planner`, `flow/__init__`, `ci_timing_noise`) | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / **145** / **0** (was 0 / 146 / 2; `#550` closed final 2 silent catches!)                                                         | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | **287** / 746 / **43** (was 288 / 747 / 43; **`-119` docstrings vs base**)                                                           | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **1** (**`-32`** across `11` PRs, **`-183` vs base `184`**; `loopback_http.py` only) / **0** (was 2; largest `899L`)                 | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | **3 SCCs** (`executor`, `launcher`, `flow<->entrypoint<->review_*`) / 10 hubs / **0** unimported                                     | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                                                                           | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **690 / 8,335** (`+63` files / `+407` rows vs `063d0f67dc`; **`+267` vs baseline `423`**)                                            | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec./rec | 0/50 (0.0%) / **0.948** / **0.883** (was 0.945 / 0.877)                                                                              | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **13.415** (was 13.94) across **485** rows (`+21`) / 23                                                                              | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **933.45s** (`15.56m`, was `1019.2s`) / `NOT_MEASURED` (`null`; `diff_med` **582.5**, was 596.0)                                     | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `693f817890`)

- **Improved (11):** **`codebase.src.files_over_350` `21 -> 18`** (`-3.0`, via `#567`), **`codebase.src.max_cc`
  `222 -> 19`** (`-203.0`, via `#547` + `#552`), `codebase.src.shallow_wrappers` `266 -> 260` (`-6.0`),
  `codebase.src.return_typed_pct` `99.6% -> 100.0%` (`+0.4`, `3,987/3,987`), `codebase.src.broad_except` `148 -> 145`
  (`-3.0`), **`codebase.src.silent_except_pass` `9 -> 0`** (`-9.0`, via `#550`), `codebase.src.docstrings_total`
  `406 -> 287` (`-119.0`), `codebase.src.other_prose_comments` `114 -> 43` (`-71.0`),
  `codebase.architecture.import_cycle_count` `10 -> 3` (`-7.0`), **`codebase.tests.unittest_imports` `184 -> 1`**
  (`-183.0` across 11 PRs in this batch), and `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.948`
  (`+0.013`). Non-latched wins: **`tests.files_over_900` `2 -> 0`**, **`src.files_over_900` `3 -> 2`**, `files_over_400`
  `16 -> 15`, `ev_error_median` `13.94 -> 13.415`, `touch_set_recall_mean` `0.877 -> 0.883`, and
  `duration_seconds_median` `1019.2s -> 933.45s`.
- **Unchanged (4):** `bare_except` (`0`), `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits`
  (`0`).
- **Regressed (1):** `agent_loop.knowledge.pending_fragment_files` **`423 -> 690`** (`+267` vs baseline / `+63` vs
  `063d0f67dc`; `0636`).

---

## 2. 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                                                                                                                    |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |     **8.5 / 10 (0.0)**      |          8.7 / 10           | HAC: `3` SCCs (`executor`, `launcher`, `flow<->entrypoint<->review_*`, `0531`), `unimported=0`, `hubs=10`; `#559` moved logic out of `cli/commands` & `entrypoint/executor` `__init__.py` (`tests/test_no_init_logic.py`); `#567` split `env_registry` cleanly.                        |
|  2  | **Modularity, Cohesion & File Sizing**                      |     **8.2 / 10 (+0.3)**     |          8.0 / 10           | HAC: `files_over_350` **`19 -> 18`** (`-3` vs base), `files_over_400` **`16 -> 15`**, `files_over_900` **`3 -> 2`** (`env_registry` `911 -> 32L` via `#567`, leaving `loop.py` `945L` `0152` & `entrypoint/review_loop.py` `904L` `0684` S2); `stale` **`4 -> 5`** (`0537`).           |
|  3  | **Complexity & Control Flow**                               |     **9.2 / 10 (+0.4)**     |          8.0 / 10           | HAC: **`max_cc` `23 -> 19`** (`-203` vs base; **`0` functions `CC >= 20`**!) after `#547` (`ledger_sync.index_row`) & `#552` (`children._run_one_child` `CC=20 -> 3`), closing `0690`; `noqa=25`, `max_nesting=6`.                                                                     |
|  4  | **Clean Code & Idiomatic Python**                           |     **7.9 / 10 (0.0)**      |          8.1 / 10           | HAC: `return_typed_pct` **`100.0%`** (`3,987/3,987`), `env_reads=91` (`0223`), `sys_exit=74` (`0534`), **0** CI typechecker jobs (`0533`; `.mypy_cache` regex bug tracked in `0692`).                                                                                                  |
|  5  | **Intention-Revealing & Self-Doc Code**                     |     **9.4 / 10 (0.0)**      |          8.5 / 10           | HAC: `docstrings` **`288 -> 287`** (`-119` vs base), `other_prose=43`, `# why:` `746` (`0153`, `0608`).                                                                                                                                                                                |
|  6  | **Extensibility & Plug-in Seams**                           |     **8.3 / 10 (+0.1)**     |          8.1 / 10           | HAC: `#567` split `env_registry` into 4 domain-scoped data modules; `#556` gated `--effort` on `ModelCapability.effort_levels`; `#559` added AST `__init__.py` guard; `#565` threaded `worktree` into `validate_intent_questions`.                                                     |
|  7  | **Testability, Verification & Determinism**                 |     **9.7 / 10 (+0.3)**     |          8.6 / 10           | HAC: `unittest` **`33 -> 1`** (`-183` vs base; only dead `serve_on_loopback` in `loopback_http.py` + guard left in `0176`!), **`tests.files_over_900` `2 -> 0`** (`#553` & `#555` closed `0679`), `#551` stubbed Docker commit check (`0686` S1); `5,868` tests.                       |
|  8  | **Error Handling, Resilience & Failure Modes**              |     **9.6 / 10 (+0.2)**     |          8.4 / 10           | HAC: `bare_except=0`, `broad_except` **`146 -> 145`**, **`silent_except_pass` `2 -> 0`** (`#550`); `#558` fixed stale `FIND-CI` convergence (`0686`), `#556` fixed `argon` step-down (`0688`), `#546` fixed `walk_cancelled` (`0689`), `#565` Stage 1 dir check (`0565`).              |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |     **9.2 / 10 (+0.1)**     |          8.8 / 10           | HAC: `0` unpinned actions, `2` unpinned Dockerfiles (`0532`), `guardrail_commits=2`, `touch_precision=0.948`, `0/50` reverts; `#565` enforced files-only scope in Stage 1 (`0565`). Note: `#567` S4 approved CodeQL-only (`0694`) & harness `invariants.yml` stale on `0565` (`0695`). |
| 10  | **Observability, Provenance & Knowledge Retention**         |     **7.9 / 10 (0.0)**      |          7.9 / 10           | HAC: `pending` regressed **`627 -> 690`** (`8,335` rows, `+267` vs base; `0636`), `18/21` missing `todo/flow-*.log` (`0412`), `tokens` `null` (`0682`); offset by `touch_recall` **`0.877 -> 0.883`**, `chrono_bad=0`.                                                                 |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |     **8.9 / 10 (+0.1)**     |          8.5 / 10           | HAC: `0/50` reverts, `hot_files=0`, `ev_err_med` **`13.94 -> 13.415`** (`485` rows), **11/16** metrics beat baseline (only 1 regressed); `held_out_pass_at_1 = NOT_MEASURED` (`0683`).                                                                                                 |
| 12  | **Agent Loop Efficiency & Inference Economics**             |     **7.2 / 10 (+0.4)**     |          6.8 / 10           | HAC: `duration_seconds_median` **`1019.2s -> 933.45s`**, flow wall **`106.4m -> 45.4m`**, `20/21` (`95.2%`) zero code defects, cancelled **`11.9% -> 8.0%`**, `#554` gated `make.yml` macOS; **but** `5` PRs ran `11.7–29.0m` S5 CI via missing-run coalescing (`0693`/`0443`).        |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.7 / 10** (`8.8` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | Exact 12-aspect mean rose **`8.51 -> 8.67`** (`+0.16`, **`8.5 -> 8.7 / 10`**; `8.79` on Aspects 1–10) with Verification (`9.7`) and Resilience (`9.6`) now above the `9.5+` target bar.                                                                                                |

---

## 3. Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@693f817890`)

- **Done well:**
  - **Two aspects cleared the `9.5+` target bar (`Verification 9.7`, `Resilience 9.6`):** `11` PRs (`#542`, `#549`,
    `#551`, `#553`, `#555`, `#557`, `#560`–`#564`) slashed `tests.unittest_imports` **`33 -> 1`** (`-183` vs baseline),
    `#553` + `#555` eliminated all remaining `>900L` test files (`2 -> 0`, closing `0679`), and `#550` cleared the last
    two `silent_except_pass` sites (`2 -> 0`, `-9` vs baseline).
  - **Complexity milestone (`0` functions `CC >= 20`) & modularity:** `#547` (`ledger_sync.index_row`, `CC=23`) and
    `#552` (`children._run_one_child`, `CC=20 -> 3`) closed `0690` and lowered peak codebase complexity **`23 -> 19`**
    (`-203` vs baseline!). `#567` split `env_registry.py` (`911L -> 32L`) into four cohesive modules (`files_over_350`
    `19 -> 18`, `files_over_900` `3 -> 2`).
  - **Major efficiency & reliability improvements:** `#554` (`0691`) wired `macos-relevance-gate` into `make.yml`
    (`build (macos-latest)` skips in `~9–16s` on `#555`–`#559`/`#561`), `#546` (`0689`), `#551`+`#558` (`0686`), `#556`
    (`0688`), `#559` (`0379` S1), and `#565` (`0565`) all landed cleanly. Overall flow wall dropped
    **`106.42m -> 45.37m` median** (`20/21` PRs had zero code/test defects on first review).
- **Could be better:**
  - **GitHub coalesced missing-run `RULE_PREVIOUS_RUN_MISSING` (`0693` new) & `0443` Slice 2:** Because Stage 4
    `chore(review)` and Stage 5 `chore(calibration)` still double-push `28–32s` apart (`0443`), GitHub Actions created
    only `3` CodeQL runs (and `0` `test-unit`/`make`/`hygiene` runs) on `chore(review)` across `#560`, `#562`, `#563`,
    `#565`, `#567`. `ci_bookkeeping_chain.py:154` failed closed on `runs[0].head_sha != query.target_sha` and forced all
    5 PRs through **`84.42 min`** (`11.68–28.97m` each) of full `18/18` Stage 5 CI.
  - **CodeQL-only Stage 4 CI acceptance (`0694` new):** On `#567`, GitHub Actions lagged ~15m (`00:48Z–01:13Z`), so only
    `3` CodeQL checks existed during Stage 4 (`00:57:48Z`). `flow/github/ci.py:80` exited `_wait_for_ci_registration`
    and approved `all_passed=True` without `unit`/`hygiene`/`build` having run.
  - **Harness invariant-registry drift (`0695` new) & `90s` stall (`0384` extended):** Closing Bean `0565` left
    `.agents/invariants.yml` stale (`tests/test_invariant_registry.py` fails `2/25` because `staged_validation.py` skips
    `invariant_registry.py`). `PR #563` hit the `90s` Stage 3 stall timeout (`0384`) before manual `=600` resume.
  - **Pending fragments (`0636` extended) & stale budgets (`0537` extended):** `pending_fragment_files` reached **`690`
    files / `8,335` rows** (`+267` vs baseline — sole regression); `#567` pushed `stale_override_count` `4 -> 5`.
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@693f817890`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`0683` open to wire `PassAtOneReport` reader into `measure_agent_loop.py`).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across `485` `ACT-CAL` rows awaiting `0682`).
  - `tool_call_failure_rate`: `NOT_MEASURED` (`0680` AC 2 runner JSON + reader awaiting delivery).
  - `context_compaction_loss` & `test_flakiness_rate`: `NOT_MEASURED` (outside target git history / read-only audit).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn `18/21` unlogged,
    `execute->PR open` inner split, per-reviewer, container `ci_wait`): `NOT_MEASURED` (`18/21` missing
    `todo/flow-*.log`, `0412`).

---

## 4. Remediation Matrix Deltas (`063d0f67dc` -> `693f817890`)

| Area                                         | Priority | Status at `holon-agentic-coder@693f817890`                                                                                                 | Bean                       |
| -------------------------------------------- | :------: | ------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------- |
| Coalesced missing-run `ci_bookkeeping_chain` |  `high`  | New: walk past missing-run bookkeeping commits (`#560`/`#562`/`#563`/`#565`/`#567` `84.4m` S5 CI)                                          | **`0693`** (new)           |
| Stage 4 CodeQL-only CI registration guard    |  `high`  | New: require core PR workflows (`unit`/`hygiene`/`build`) before `all_passed=True` (`#567` S4 lag)                                         | **`0694`** (new)           |
| Harness `invariants.yml` + `staged_valid.`   |  `high`  | New: update `intent-scope-lists-files-only` (`0565` closed, `test_invariant_registry` red) + check on commit                               | **`0695`** (new)           |
| `unittest` removal (`33 -> 1`)               |  `high`  | `11` PRs cut `33 -> 1` (`-183` vs base); only dead `serve_on_loopback` in `loopback_http.py` + guard left                                  | `0176` (extended)          |
| `90s` stall timeout (`#563` Stage 3)         |  `high`  | Extended: `PR #563` hit `90s` stall timeout at `00:01:45Z`, forcing `=600` resume (`+1.05m` idle)                                          | `0384` (extended)          |
| Stale `module_budgets.json` (`4 -> 5`)       | `normal` | Extended: `env_registry` (`32/931`) joins `agent_defaults`, `planner`, `flow/__init__`, `ci_timing_noise`                                  | `0537` (extended)          |
| Pending fragments (`690 / 8,335`)            |  `high`  | Extended: `+63` files / `+407` rows (`+267` vs baseline — sole latch regression)                                                           | `0636` (extended)          |
| Stage 4 push-batching & `flow-*.log`         |  `high`  | Extended: `100/1,248` (`8.0%`) cancelled (`29` macOS); `18/21` missing `todo/flow-*.log` (`3/21` kept)                                     | `0443` / `0412` (extended) |
| Stage 4/5 `sync: merge target` (`6` PRs)     | `normal` | Extended: `#542` (2x), `#546`, `#547`, `#549`–`#551` synced `origin/main` (`7` syncs; `0` post-S5 merges)                                  | `0687` (extended)          |
| `files_over_350` / `files_over_900` (`3->2`) | `normal` | `#567` split `env_registry.py` (`911 -> 32L`); `loop.py` (`945L`) & `entrypoint/review_loop.py` (`904L`) left                              | `0152` / `0684` (in-prog)  |
| Closed in wave (`7` beans)                   |    —     | `#546` (`0689`), `#547`/`#552` (`0690`), `#551`/`#558` (`0686`), `#553`/`#555` (`0679`), `#554` (`0691`), `#556` (`0688`), `#565` (`0565`) | Completed                  |
