# Holon Ecosystem Architecture & Source-Code Audit (2026-12-03T21:57:34Z)

**Refreshed:** 2026-12-03T21:57:34Z (`holon-agentic-coder@37380da37f`, +24 PRs `#504`, `#510`, `#512`–`#517`, `#519`,
`#521`–`#534`, `#536` since `ca57b27f07`; `holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-12-03T13-29-15Z.md](ecosystem-audit-report-2026-12-03T13-29-15Z.md)
(2026-12-03T13:29:15Z, `holon-agentic-coder@ca57b27f07`, `holon-coherence@28507d433`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**JSON snapshots:** `todo/ecosystem-audit-report-2026-12-03T21-57-34Z.json` (and pointer
`todo/ecosystem-audit-latest-hac.json`)  
**Remediation beans added or extended by this refresh:** `0689`, `0690` (new); `0412`, `0443`, `0534`, `0537`, `0636`,
`0679`, `0685`, `0687` (extended); `0675`, `0677`, `0678` (closed on merge); `0176`, `0531`, `0680` (updated on merge,
remain `in-progress`)

**Method note:** all metrics below were measured read-only inside throwaway detached `origin/main` worktrees via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` and `measure_agent_loop.py` at
`holon-agentic-coder@37380da37f` (`37380da37f6f26cf9a971ee4e8712f7029150d89`), scanning all non-test `.py` trees
(`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per aspect (advisory only; no
hard gate yet)**.

---

## 1. Metrics Summary (`holon-agentic-coder@37380da37f` vs `ca57b27f07`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`37380da37f` vs `ca57b27f07`)                                                            | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| Non-test Python files / LOC             | 451 / 65,431 (was 447 / 65,126; `+4` / `+305L`)                                                                 | 83 / 13,140                            |
| Test files / LOC / `test_*`             | **482** / 126,884 / **5,797** (was 469 / 123,942 / 5,731; `+2,942L` / `+66`)                                    | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,962 / **100.0%** (`3,962/3,962`; was 3,940 / 99.9%; `#529` closed `0678`)                                     | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L / > 900L | 90 / **21** / **17** / 3 (was 85 / 22 / 19 / 3; `ci_timing_noise.py` `312L` via `#522`, `review_report` `615L`) | 16 / 10 / 7 / 0                        |
| Largest non-test / max CC / nesting     | `loop.py` 944L / CC 51 (`planner.py:main`) / `N=6` (`4` functions `CC >= 20` vs `7` prior)                      | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | **260** (6.6%; `-18` from `278`; **`-6` vs baseline `266`** via `#516` + `#521`)                                | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), **2 stale** (`flow/__init__.py`, `ci_timing_noise.py`), 14 shr.          | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / **145** / **2** (was 0 / 147 / 8; `-2` broad, **`-6` silent `pass`** via `#515`+`#530`)                     | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | **290** / 747 / **43** (was 400 / 732 / 52; **`-110` docstrings**, `-9` other prose)                            | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **89** (`-84` across 10 PRs, **`-95` vs baseline `184`**!) / **3** (was 9; `test_turns.py` 966L)                | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | **4 SCCs** (`-3` via `#512`,`#519`,`#524`) / 10 hubs / **0** unimported (`-1` via `#524`)                       | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                                                      | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **591 / 7,641** (`+72` files / `+750` rows vs `ca57b27f07`; **`+168` vs baseline `423`**)                       | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec./rec | 0/50 (0.0%) / **0.943** / **0.872** (was 0.939 / 0.861)                                                         | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **14.22** (was 14.325) across **451** rows (`+28`) / 23                                                         | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **1006.85s** (`16.78m`) / `NOT_MEASURED` (`null`; `diff_med` 591.0, was 588.5)                                  | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `37380da37f`)

- **Improved (10, up from 9):** `codebase.src.max_cc` `222 -> 51` (`-171.0`), **`codebase.src.shallow_wrappers`
  `266 -> 260`** (`-6.0`, clearing prior regression via `#516`+`#521`), **`codebase.src.return_typed_pct`
  `99.6% -> 100.0%`** (`+0.4` via `#529`), `codebase.src.broad_except` `148 -> 145` (`-3.0`),
  **`codebase.src.silent_except_pass` `9 -> 2`** (`-7.0` via `#515`+`#530`), **`codebase.src.docstrings_total`
  `406 -> 290`** (`-116.0` via `#522`+wave), `codebase.src.other_prose_comments` `114 -> 43` (`-71.0`),
  **`codebase.architecture.import_cycle_count` `10 -> 4`** (`-6.0` via `#512`+`#519`+`#524`),
  **`codebase.tests.unittest_imports` `184 -> 89`** (`-95.0` across 10 migration PRs), and
  `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.943` (`+0.008`). Non-latched wins:
  `unimported_module_count` `1 -> 0`, `tests.files_over_900` `9 -> 3`, `files_over_400` `19 -> 17`, `hot_files`
  `7 -> 1`, `ev_error_median` `14.325 -> 14.22`, and `touch_set_recall_mean` `0.861 -> 0.872`.
- **Unchanged (5, up from 4):** `src.files_over_350` (`21`, clearing prior regression `22`), `bare_except` (`0`),
  `over_budget_count` (`0`), `orphaned_override_count` (`1`), `revert_commits` (`0`).
- **Regressed (1, down from 3):** `agent_loop.knowledge.pending_fragment_files` **`423 -> 591`** (`+168` vs baseline /
  `+72` vs `ca57b27f07`; `0636`).

---

## 2. 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                                                                                                    |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |     **8.2 / 10 (+0.8)**     |          8.7 / 10           | HAC: SCCs **`7 -> 4`** (`#512` calibration, `#519` config_env/preflight, `#524` both `flow/stages` SCCs); `unimported` **`1 -> 0`** (`#524`); `0531` continues on remaining 4 SCCs; `0684` S1 (`#518`) open.                                                           |
|  2  | **Modularity, Cohesion & File Sizing**                      |     **7.6 / 10 (+0.4)**     |          8.0 / 10           | HAC: `files_over_350` **`22 -> 21`** (`ci_timing_noise.py` `312L` via `#522`), `files_over_400` **`19 -> 17`** (`review_report.py` `803->615L`), `shallow_wrappers` **`278 -> 260`** (`-6` vs base); `files_over_900=3` (`0684` S2); `stale=2`, `orphaned=1` (`0537`). |
|  3  | **Complexity & Control Flow**                               |     **8.1 / 10 (+0.5)**     |          8.0 / 10           | HAC: `#514` decomposed all 4 Stage 4 hotspots (`CC 23-27 -> <=15`, `0677` closed); only 4 functions `>= 20` remain (`planner.py:main` `51` under `0531`, plus `index_row`, `_run_one_child`, `_relation_check` under **`0690`**).                                      |
|  4  | **Clean Code & Idiomatic Python**                           |     **7.9 / 10 (+0.2)**     |          8.1 / 10           | HAC: `return_typed_pct` **`99.9% -> 100.0%`** (`3,962/3,962` via `#529`, `0678` closed); `91` env reads (`0223`), `74` `sys.exit` (`0534`), **0** CI typechecker jobs (`0533`).                                                                                        |
|  5  | **Intention-Revealing & Self-Doc Code**                     |     **9.4 / 10 (+0.3)**     |          8.5 / 10           | HAC: `docstrings` **`400 -> 290`** (`-110`), `other_prose` **`52 -> 43`** (`-9`), `# why:` `732 -> 747` (`#522` + wave; `0153`, `0608`).                                                                                                                               |
|  6  | **Extensibility & Plug-in Seams**                           |     **8.1 / 10 (+0.3)**     |          8.1 / 10           | HAC: `#524` added injectable `ChildPipelineRunner`, `#519` extracted `config_env_keys.py`, `#521` added deterministic lazy-export & workflow companion rules, `#513` extracted `turn_telemetry.py`.                                                                    |
|  7  | **Testability, Verification & Determinism**                 |     **9.1 / 10 (+0.4)**     |          8.6 / 10           | HAC: `unittest` **`173 -> 89`** (`-84` across 10 PRs; `0176`), `tests.files_over_900` **`9 -> 3`** (`#510`, `#523`, `#526`, `#527`; `test_turns.py` `966L` added by `#513`, **`0679`** extended); `5,797` tests (`+66`).                                               |
|  8  | **Error Handling, Resilience & Failure Modes**              |     **9.4 / 10 (+0.2)**     |          8.4 / 10           | HAC: `silent_except_pass` **`8 -> 2`** (`#515`, `#530`; `turns.py:199` & `pre_commit_check.py:89` remain in `0534`), `broad_except` `147 -> 145`, `GitHubAdapter.gh()` hardened (`#515`); `0686` & `0688` open.                                                        |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |     **9.1 / 10 (+0.1)**     |          8.8 / 10           | HAC: `0` unpinned actions, `2` unpinned Dockerfiles (`0532`), `#516` enforced shallow-wrapper ratchet in `task lint`, `touch_precision=0.943`, `0/50` reverts; `CF-0103` cycle-edge blind spot (`0685` extended).                                                      |
| 10  | **Observability, Provenance & Knowledge Retention**         |     **8.0 / 10 (-0.1)**     |          7.9 / 10           | HAC: `pending` regressed **`519 -> 591`** (`7,641` rows, `+168` vs baseline; `0636`), `0/24` `todo/flow-*.log` (`0412`), `tokens` `null` (`0682`); `touch_recall` **`0.861 -> 0.872`**, `#513` added `ToolCallStats` (`0680` S1).                                      |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |     **8.6 / 10 (+0.3)**     |          8.5 / 10           | HAC: `0/50` reverts, `hot_files` **`7 -> 1`**, `ev_err_med` **`14.325 -> 14.22`** (`451` rows), **10** metrics beat baseline (only 1 regressed); `held_out_pass_at_1 = NOT_MEASURED` (`0683`).                                                                         |
| 12  | **Agent Loop Efficiency & Inference Economics**             |     **6.9 / 10 (-0.1)**     |          6.8 / 10           | HAC: `24` PRs landed (`12/24` in `1+0` reviews), **but** `106/133` (`79.7%`) CI heads bk/sync, `173/2,319` (`7.5%`) cancelled, `8` PRs merged `main` (`0687`), `3` PRs (`#528`,`#530`,`#536`) hit Stage 5 invalidation (`~108m`, **`0689`** new).                      |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.4 / 10** (`8.5` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | Exact 12-aspect mean rose **`8.09 -> 8.37`** (`+0.28`, rounds **`8.1 -> 8.4 / 10`**; `8.5` on 10-asp basis) led by Architecture (`+0.8`), Complexity (`+0.5`), Modularity (`+0.4`), and Verification (`+0.4`).                                                         |

---

## 3. Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@37380da37f`)

- **Done well:**
  - Architectural cycle reduction: `#512` (calibration SCC), `#519` (`config_env`/`preflight` via `config_env_keys.py`),
    and `#524` (both 4-module `flow/stages` SCCs + `decomposition_summary` export) cut import cycles **`7 -> 4`** and
    eliminated the last unimported module (`1 -> 0`, Aspect 1 **`+0.8`**).
  - Test modernization & file splitting: `10` `unittest` migration PRs (`#510`, `#517`, `#523`, `#525`–`#528`,
    `#531`–`#534`, `#536`) nearly halved `tests.unittest_imports` (**`173 -> 89`**, `-95` vs baseline) and cut
    `tests.files_over_900` (**`9 -> 3`**, Aspect 7 **`+0.4`**).
  - Code cleanliness & resilience: `#529` reached **`100.0%` return typing** (`3,962/3,962`), `#514` decomposed all `4`
    Stage 4 hotspots (`CC <= 15`, closing `0677`), `#516` + `#521` pushed `shallow_wrappers` below baseline
    (`278 -> 260`), `#522` stripped `106` docstrings/comments (`docstrings` **`400 -> 290`**, `ci_timing_noise.py`
    `312L` clearing the `files_over_350` regression), and `#515` + `#530` cut `silent_except_pass` **`8 -> 2`**.
- **Could be better:**
  - **Stage 5 calibration CI bug (`0689` new):** `PR #528` (`34.45m`), `PR #530` (`46.70m`), and `PR #536` (`26.78m`)
    wasted `~108 min` on Stage 5 full `macos-latest` unit reruns + `holon-approval-invalidated` because
    `scripts/ci_bookkeeping_chain.py` refuses to walk past `in_progress` concurrent-cancelling runs and pre-matrix
    cancelled jobs (`unit (${{ matrix.os }}...)`).
  - **Post-Stage-4/5 merge-conflict churn (`0687` extended):** `8` PRs (`#510`, `#512`, `#514`–`#516`, `#519`, `#521`,
    `#522`) ran `Merge origin/main` after Stage 4/5, inflating Stage 5 `finalCI` spans up to `119.75m` (`#510`),
    including `4` PRs (`#510`, `#512`, `#514`, `#515`) conflicted solely on `KB-failure-34da5cc5f2b1c0b9.json`.
  - **Test sizing (`0679` extended) & pending fragments (`0636` extended):** `PR #513` pushed `tests/test_turns.py` to
    `966L` (`files_over_900 == 3` alongside `test_planner.py` `940L` and `test_turn_supervisor.py` `917L`), and
    `pending_fragment_files` reached **`591` files / `7,641` rows** (`+168` vs baseline — sole remaining regression).
  - **Telemetry & pre-flight (`0680`, `0682`, `0683`, `0685`):** `CF-0103` aborted `0684` Slice 1 Stage 2 (`4.4m`) on an
    unaddressed `test_import_cycle_ratchet.py` edge; `#513` shipped `ToolCallStats` parser, but runner JSON emission
    (`0682`) and `measure_agent_loop.py` readers (`0680` AC 2, `0683`) remain unwired.
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@37380da37f`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`0683` open to wire `PassAtOneReport` reader into `measure_agent_loop.py`).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across `451` `ACT-CAL` rows awaiting `0682`).
  - `tool_call_failure_rate`: `NOT_MEASURED` (`#513` landed parser; awaiting runner JSON + `0680` AC 2 reader).
  - `context_compaction_loss` & `test_flakiness_rate`: `NOT_MEASURED` (outside target git history / read-only audit).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn, `execute->PR open`
    inner split, per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` (`0/24` `todo/flow-*.log`,
    `0412`).

---

## 4. Remediation Matrix Deltas (`ca57b27f07` -> `37380da37f`)

| Area                                   | Priority | Status at `holon-agentic-coder@37380da37f`                                                       | Bean                             |
| -------------------------------------- | :------: | ------------------------------------------------------------------------------------------------ | -------------------------------- |
| `ci_bookkeeping_chain` Stage 5 bug     |  `high`  | New: walk past `in_progress` & pre-matrix `cancelled` runs (`~108m` across `#528`,`#530`,`#536`) | **`0689`** (new)                 |
| Remaining `CC >= 20` hotspots          | `normal` | New: decompose `ledger_sync.index_row` (23), `children._run_one_child` (20), `_relation_check`   | **`0690`** (new)                 |
| Complexity, typing & wrapper ratchet   |  `high`  | `0675` (`#516`), `0677` (`#507`+`#514`), and `0678` (`#506`+`#529`, `100.0%`) all closed!        | ~~`0675`~~/~~`0677`~~/~~`0678`~~ |
| `unittest` removal (`173 -> 89`)       |  `high`  | `10` PRs cut `unittest_imports` by `84` (`-95` vs baseline); remaining batches in flight         | `0176` (in-prog)                 |
| `>900L` test splits (`9 -> 3`)         | `normal` | Extended: `test_turns.py` (`966L` via `#513`) joins `test_planner` (`940L`) & `test_turn_sup.`   | `0679` (extended)                |
| Flow pre-flight cycle check (`CF-103`) |  `high`  | Extended: check `BASELINE_CYCLE_EDGE_COUNTS` incoming edges when splitting cycle modules         | `0685` (extended)                |
| Last 2 `silent_except_pass` sites      | `normal` | Extended: `8 -> 2` via `#515`+`#530`; `turns.py:199` & `pre_commit_check.py:89` left in S5       | `0534` (extended)                |
| Stale/orphaned `module_budgets.json`   | `normal` | Extended: `1` orphaned (`calibration.py`), `2` stale (`flow/__init__.py`, `ci_timing_noise.py`)  | `0537` (extended)                |
| Pending fragments (`591 / 7,641`)      |  `high`  | Extended: `+72` files / `+750` rows (`+168` vs baseline — sole latch regression)                 | `0636` (extended)                |
| `kb/failure_modes` add/add conflicts   | `normal` | Extended: `8` PRs merged `origin/main` in S4/5 (`finalCI` up to `119.75m`, 4 from `KB-failure`)  | `0687` (extended)                |
| Stage 4 push-batching & `flow-*.log`   |  `high`  | Extended: `173/2,319` (`7.5%`) cancelled (`73` macOS); `0/24` `todo/flow-*.log` (`0/56` total)   | `0443` / `0412` (extended)       |
