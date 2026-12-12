# Holon Ecosystem Architecture & Source-Code Audit (2026-12-03T23:08:37Z)

**Refreshed:** 2026-12-03T23:08:37Z (`holon-agentic-coder@063d0f67dc`, +12 PRs `#518`, `#520`, `#535`, `#537`–`#541`,
`#543`–`#545`, `#548` since `37380da37f`; `holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-12-03T21-57-34Z.md](ecosystem-audit-report-2026-12-03T21-57-34Z.md)
(2026-12-03T21:57:34Z, `holon-agentic-coder@37380da37f`, `holon-coherence@28507d433`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**JSON snapshots:** `todo/ecosystem-audit-report-2026-12-03T23-08-37Z.json` (and pointer
`todo/ecosystem-audit-latest-hac.json`)  
**Remediation beans added or extended by this refresh:** `0691`, `0692` (new); `0412`, `0443`, `0537`, `0636`, `0685`,
`0687` (extended); `0176`, `0531`, `0679`, `0684`, `0690` (progressed on merge, remain `in-progress`)

**Method note:** all metrics below were measured read-only inside throwaway detached `origin/main` worktrees via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` and `measure_agent_loop.py` at
`holon-agentic-coder@063d0f67dc` (`063d0f67dca877d5588ebf1766a39824c7f1c814`), scanning all non-test `.py` trees
(`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per aspect (advisory only; no
hard gate yet)**.

---

## 1. Metrics Summary (`holon-agentic-coder@063d0f67dc` vs `37380da37f`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`063d0f67dc` vs `37380da37f`)                                                                          | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| Non-test Python files / LOC             | 456 / 65,730 (was 451 / 65,431; `+5` / `+299L`)                                                                               | 83 / 13,140                            |
| Test files / LOC / `test_*`             | **485** / 127,132 / **5,824** (was 482 / 126,884 / 5,797; `+248L` / `+27`)                                                    | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,979 / **100.0%** (`3,979/3,979`; unchanged from `3,962/3,962`)                                                              | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L / > 900L | 91 / **19** / **16** / 3 (was 90 / 21 / 17 / 3; `agent_defaults` `294L` via `#518`, `planner.py` `181L` `#545`)               | 16 / 10 / 7 / 0                        |
| Largest non-test / max CC / nesting     | `loop.py` 944L / **CC 23** (`ledger_sync.py:index_row`, was 51!) / `N=6` (**`2`** functions `CC >= 20`)                       | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | **260** (6.5%; unchanged, **`-6` vs baseline `266`**)                                                                         | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), **4 stale** (`agent_defaults`, `planner`, `flow/__init__`, `ci_timing_noise`), 12 shr. | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / 146 / **2** (was 0 / 145 / 2; `+1` broad)                                                                                 | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | **288** / 747 / **43** (was 290 / 747 / 43; **`-118` docstrings vs base**)                                                    | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **33** (**`-56`** across 9 PRs, **`-151` vs baseline `184`**!) / **2** (was 3; `test_turns` 966L, `test_planner` 940L)        | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | **3 SCCs** (`-1` via `#518` `agent_id.py`) / 10 hubs / **0** unimported                                                       | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                                                                    | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **627 / 7,928** (`+36` files / `+287` rows vs `37380da37f`; **`+204` vs baseline `423`**)                                     | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec./rec | 0/50 (0.0%) / **0.945** / **0.877** (was 0.943 / 0.872)                                                                       | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **13.94** (was 14.22) across **464** rows (`+13`) / 23                                                                        | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **1019.2s** (`16.99m`) / `NOT_MEASURED` (`null`; `diff_med` 596.0, was 591.0)                                                 | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `063d0f67dc`)

- **Improved (11, up from 10):** **`codebase.src.files_over_350` `21 -> 19`** (`-2.0`, newly beating baseline via
  `#518` + `#545`!), **`codebase.src.max_cc` `222 -> 23`** (`-199.0` via `#545`!), `codebase.src.shallow_wrappers`
  `266 -> 260` (`-6.0`), `codebase.src.return_typed_pct` `99.6% -> 100.0%` (`+0.4`, `3,979/3,979`),
  `codebase.src.broad_except` `148 -> 146` (`-2.0`), `codebase.src.silent_except_pass` `9 -> 2` (`-7.0`),
  `codebase.src.docstrings_total` `406 -> 288` (`-118.0`), `codebase.src.other_prose_comments` `114 -> 43` (`-71.0`),
  **`codebase.architecture.import_cycle_count` `10 -> 3`** (`-7.0` via `#518`!), **`codebase.tests.unittest_imports`
  `184 -> 33`** (`-151.0` across 9 migration PRs), and `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.945`
  (`+0.010`). Non-latched wins: `tests.files_over_900` `3 -> 2`, `files_over_400` `17 -> 16`, `noqa_comments`
  `27 -> 25`, `hot_files` `1 -> 0`, `ev_error_median` `14.22 -> 13.94`, and `touch_set_recall_mean` `0.872 -> 0.877`.
- **Unchanged (4):** `bare_except` (`0`), `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits`
  (`0`).
- **Regressed (1):** `agent_loop.knowledge.pending_fragment_files` **`423 -> 627`** (`+204` vs baseline / `+36` vs
  `37380da37f`; `0636`).

---

## 2. 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                                                                                                    |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |     **8.5 / 10 (+0.3)**     |          8.7 / 10           | HAC: SCCs **`4 -> 3`** (`#518` extracted `agent_id.py`, breaking `{agent_defaults, runners, local_llm, claude_credential}`), `unimported=0`, `hubs=10`; `0531` continues on remaining 3 SCCs (`executor`, `launcher`, `flow<->entrypoint<->review_*`).                 |
|  2  | **Modularity, Cohesion & File Sizing**                      |     **7.9 / 10 (+0.3)**     |          8.0 / 10           | HAC: `files_over_350` **`21 -> 19`** (`-2` vs base), `files_over_400` **`17 -> 16`**, `shallow_wrappers=260` (`6.5%`); `files_over_900=3` (`0684` S2); `stale` **`2 -> 4`** (`agent_defaults`, `planner`, `flow/__init__`, `ci_timing_noise`, `0537`), `orphaned=1`.   |
|  3  | **Complexity & Control Flow**                               |     **8.8 / 10 (+0.7)**     |          8.0 / 10           | HAC: **`max_cc` `51 -> 23`** (`#545` decomposed `planner.py:main`, `#548` decomposed `_relation_check`), `noqa` **`27 -> 25`**; only `2` functions `CC >= 20` left (`ledger_sync.index_row` `23` in PR `#547`, `children._run_one_child` `20` under `0690`).           |
|  4  | **Clean Code & Idiomatic Python**                           |     **7.9 / 10 (0.0)**      |          8.1 / 10           | HAC: `return_typed_pct` **`100.0%`** (`3,979/3,979`), `env_reads=91` (`0223`), `sys_exit=74` (`0534`), **0** CI typechecker jobs (`0533`; `[mypy]` hit is false `.mypy_cache` match in `measure_codebase.py`, **`0692`** new).                                         |
|  5  | **Intention-Revealing & Self-Doc Code**                     |     **9.4 / 10 (0.0)**      |          8.5 / 10           | HAC: `docstrings` **`290 -> 288`** (`-118` vs base), `other_prose=43`, `# why:` `747` (`0153`, `0608`).                                                                                                                                                                |
|  6  | **Extensibility & Plug-in Seams**                           |     **8.2 / 10 (+0.1)**     |          8.1 / 10           | HAC: `#518` extracted zero-dep `agent_id.py` + `agent_capabilities.py`; `#545` split `planner.py` into `planner_helpers.py` + `planner_run.py`; `#548` extracted `ci_merge_push_relations.py`.                                                                         |
|  7  | **Testability, Verification & Determinism**                 |     **9.4 / 10 (+0.3)**     |          8.6 / 10           | HAC: `unittest` **`89 -> 33`** (**`-56`** across 9 PRs, `-151` vs base; `0176`, `#542`/`#549` open), `tests.files_over_900` **`3 -> 2`** (`test_turn_supervisor.py` split in `#544`, leaving `test_turns` `966L` & `test_planner` `940L` under `0679`); `5,824` tests. |
|  8  | **Error Handling, Resilience & Failure Modes**              |     **9.4 / 10 (0.0)**      |          8.4 / 10           | HAC: `bare_except=0`, `broad_except=146` (`+1`), `silent_except_pass=2` (`PR #550` open under `0534`); `0686` (`PR #551` open) & `0688` open.                                                                                                                          |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |     **9.1 / 10 (0.0)**      |          8.8 / 10           | HAC: `0` unpinned actions, `2` unpinned Dockerfiles (`0532`), `guardrail_commits=2`, `touch_precision=0.945`, `0/50` reverts; `CF-0104` slug `>32` chars & companion-test grep gap (`0685` extended).                                                                  |
| 10  | **Observability, Provenance & Knowledge Retention**         |     **7.9 / 10 (-0.1)**     |          7.9 / 10           | HAC: `pending` regressed **`591 -> 627`** (`7,928` rows, `+204` vs base; `0636`), `0/12` `todo/flow-*.log` (`0412`), `tokens` `null` (`0682`); `touch_recall` **`0.872 -> 0.877`**, `chrono_bad=0`.                                                                    |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |     **8.8 / 10 (+0.2)**     |          8.5 / 10           | HAC: `0/50` reverts, `hot_files` **`1 -> 0`**, `ev_err_med` **`14.22 -> 13.94`** (`464` rows), **11/16** metrics beat baseline (only 1 regressed); `held_out_pass_at_1 = NOT_MEASURED` (`0683`).                                                                       |
| 12  | **Agent Loop Efficiency & Inference Economics**             |     **6.8 / 10 (-0.1)**     |          6.8 / 10           | HAC: `12/12` approved on first review (`0/935` CI fails), **but** `111/935` (`11.9%`, up from `7.5%`) cancelled, `build (macos-latest)` queued **`106–254m`** on `#518`,`#520`,`#535` (`make.yml` lacks `macos-relevance-gate`, **`0691`** new), `0443` triple pushes. |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.5 / 10** (`8.7` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | Exact 12-aspect mean rose **`8.37 -> 8.51`** (`+0.14`, **`8.4 -> 8.5 / 10`**; `8.65` on Aspects 1–10) led by Complexity (`+0.7`), Architecture (`+0.3`), Modularity (`+0.3`), and Verification (`+0.3`).                                                               |

---

## 3. Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@063d0f67dc`)

- **Done well:**
  - **Complexity & Architecture breakthrough:** `#545` decomposed `entrypoint/planner.py:main` (`CC=51`, `593L -> 181L`,
    removing 2 `# noqa` suppressions) and `#548` decomposed `scripts/ci_merge_push_gate.py:_relation_check` (`CC=20`),
    cutting peak codebase complexity **`51 -> 23`** (Aspect 3 **`+0.7`**). `#518` extracted zero-dependency
    `agent_id.py`
    - `agent_capabilities.py`, shrinking `agent_defaults.py` (`352 -> 294L`), cutting `files_over_350` **`21 -> 19`**
      (now beating latched baseline!), and breaking the 4-module `agent_defaults <-> local_llm` SCC (`cycles 4 -> 3`,
      Aspect 1 **`+0.3`**).
  - **Near-complete `pytest` migration:** `9` PRs (`#520`, `#535`, `#537`–`#541`, `#543`, `#544`) slashed
    `tests.unittest_imports` **`89 -> 33`** (`-56`, **`-151` vs baseline `184`**) and `#544` split
    `test_turn_supervisor.py` (`917L -> 640L`), cutting `tests.files_over_900` **`3 -> 2`** (Aspect 7 **`+0.3`**).
  - **First-pass review quality & stability:** All `12/12` PRs won `3/3 APPROVED` on their first review pass (`10/12`
    with zero `fix(review)` defects), `0/935` CI check failures, `hot_files` dropped `1 -> 0`, and `ev_error_median`
    improved **`14.22 -> 13.94`**.
- **Could be better:**
  - **`make.yml` `build (macos-latest)` lacks `macos-relevance-gate` (`0691` new):** Unlike `test-unit.yml`,
    `.github/workflows/make.yml`'s `macOS gate` only checks `bookkeeping-gate` even though `make.yml` only runs
    `uname -m`, `make help`, and `make` (`.DEFAULT_GOAL := help`). Consequently, `build (macos-latest)` queued
    **`243.20m`** on `#518`, **`253.73m`** on `#520`, and **`106m`** on `#535` Stage 5 `chore(calibration)` (even while
    `test-unit.yml`'s `unit (macos-latest)` skipped in `13s` on `ubuntu-latest`!).
  - **Stage 4 double/triple pushes (`0443` Slice 2 extended):** Cancelled checks jumped `7.5% -> 11.9%` (`111/935`, `41`
    macOS): `#537`, `#539`, `#540`, `#541` triple-pushed `chore(review) (iteration 2)` $\rightarrow$ `+10s`
    `sync: merge target` $\rightarrow$ `+4s` `chore(review) (stage 5 carry-over)`, forcing `12.6m–48.3m` full CI runs;
    `#538`, `#545`, `#548` double-pushed `chore(review) -> +28-31s chore(calibration)` (leaving `#538` `36.9m` and
    `#545` `18.4m` running full `unit` in Stage 5).
  - **Pending fragments (`0636` extended) & stale budget overrides (`0537` extended):** `pending_fragment_files` reached
    **`627` files / `7,928` rows** (`+204` vs baseline — sole regression); `#518` and `#545` pushed
    `stale_override_count` `2 -> 4`.
  - **Harness typechecker regex bug (`0692` new) & `CF-0104` (`0685` extended):** `measure_codebase.py:19` matches
    `.mypy_cache` in `pyproject.toml:28`, falsely reporting `static_typecheckers_configured: ["mypy"]`; `CF-0104`
    aborted `0689` Stage 2 (`3.7m`) on an un-grepped companion test and a `40`-char slug (`>32`).
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@063d0f67dc`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`0683` open to wire `PassAtOneReport` reader into `measure_agent_loop.py`).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across `464` `ACT-CAL` rows awaiting `0682`).
  - `tool_call_failure_rate`: `NOT_MEASURED` (`0680` AC 2 runner JSON + reader awaiting delivery).
  - `context_compaction_loss` & `test_flakiness_rate`: `NOT_MEASURED` (outside target git history / read-only audit).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn, `execute->PR open`
    inner split, per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` (`0/12` `todo/flow-*.log`,
    `0412`).

---

## 4. Remediation Matrix Deltas (`37380da37f` -> `063d0f67dc`)

| Area                                      | Priority | Status at `holon-agentic-coder@063d0f67dc`                                                                 | Bean                       |
| ----------------------------------------- | :------: | ---------------------------------------------------------------------------------------------------------- | -------------------------- |
| `make.yml` `build (macos-latest)` gate    |  `high`  | New: add `macos-relevance-gate` to `.github/workflows/make.yml` (`106–254m` waits on `#518`/`#520`/`#535`) | **`0691`** (new)           |
| `measure_codebase.py` `.mypy_cache`       | `normal` | New: tighten `_MYPY_TOOL_RE` so `pyproject.toml` `.mypy_cache` clean glob stops false `mypy` hit           | **`0692`** (new)           |
| `unittest` removal (`89 -> 33`)           |  `high`  | `9` PRs cut `unittest_imports` by `56` (`-151` vs base); `#542` & `#549` open for next 11 files            | `0176` (in-prog)           |
| `max_cc` (`51 -> 23`) & `CC >= 20`        | `normal` | `#545` (`planner.py:main` `51`) & `#548` (`_relation_check` `20`) landed; `#547` open (`index_row`)        | `0531` / `0690` (in-prog)  |
| `files_over_350` (`21 -> 19`)             | `normal` | `#518` split `agent_defaults.py` (`352 -> 294L`); `entrypoint/review_loop.py` (`904L`) in S2               | `0684` (in-prog)           |
| `>900L` test splits (`3 -> 2`)            | `normal` | `#544` split `test_turn_supervisor.py` (`917 -> 640L`); `test_turns` (`966L`) & `test_planner` (`940L`)    | `0679` (in-prog)           |
| Stale `module_budgets.json` (`2 -> 4`)    | `normal` | Extended: `agent_defaults` (`294/494`) & `planner` (`181/655`) join `flow/__init__` & `ci_timing_noise`    | `0537` (extended)          |
| Flow pre-flight (`CF-0104`)               |  `high`  | Extended: enforce `len(slug) <= 32` and companion-test grep alongside bean IDs / `<40L` headroom           | `0685` (extended)          |
| Pending fragments (`627 / 7,928`)         |  `high`  | Extended: `+36` files / `+287` rows (`+204` vs baseline — sole latch regression)                           | `0636` (extended)          |
| Stage 4 push-batching & `flow-*.log`      |  `high`  | Extended: `111/935` (`11.9%`) cancelled checks (`41` macOS); `0/12` `todo/flow-*.log` (`0/68`)             | `0443` / `0412` (extended) |
| Post-Stage-5 `Merge main` (`#518`/`#520`) | `normal` | Extended: `#518` (`243.2m`) & `#520` (`253.7m`) queued on `Merge origin/main`; `5` S4/5 `sync`s            | `0687` (extended)          |
