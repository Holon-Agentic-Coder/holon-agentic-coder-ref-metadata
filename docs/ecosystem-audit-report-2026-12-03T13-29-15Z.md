# Holon Ecosystem Architecture & Source-Code Audit (2026-12-03T13:29:15Z)

**Refreshed:** 2026-12-03T13:29:15Z (`holon-agentic-coder@ca57b27f07`, +8 PRs `#495`, `#502`, `#505`–`#509`, `#511`
since `3fdece020`; `holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-12-03T11-43-42Z.md](ecosystem-audit-report-2026-12-03T11-43-42Z.md)
(2026-12-03T11:43:42Z, `holon-agentic-coder@3fdece020`, `holon-coherence@28507d433`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**JSON snapshots:** `todo/ecosystem-audit-report-2026-12-03T13-29-15Z.json` (and pointer
`todo/ecosystem-audit-latest-hac.json`)  
**Remediation beans added or extended by this refresh:** `0683`, `0684`, `0685` (new); `0412`, `0443`, `0546`, `0636`
(extended); `0192`, `0647`, `0672`, `0676`, `0681` (closed on merge); `0176`, `0677`, `0678` (updated on merge, remain
`in-progress`)

**Method note:** all metrics below were re-measured read-only inside a throwaway detached `origin/main` worktree via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` at `holon-agentic-coder@ca57b27f07`, scanning
all non-test `.py` trees (`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per
aspect (advisory only; no hard gate yet)**.

---

## 1. Metrics Summary (`holon-agentic-coder@ca57b27f07` vs `3fdece020`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`ca57b27f07` vs `3fdece020`)                                              | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------- |
| Non-test Python files / LOC             | 447 / 65,126 (was 445 / 64,657; `+2` / `+469L`)                                                  | 83 / 13,140                            |
| Test files / LOC / `test_*`             | 469 / 123,942 / **5,731** (was 469 / 123,161 / 5,701; `+781L` / `+30`)                           | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,940 / **99.9%** (`3,937/3,940`; was 3,896 / 99.6%; `3` untyped remain in `planner.py`)         | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L / > 900L | 85 / **22** / 19 / **3** (was 83 / 21 / 19 / 2; `agent_defaults.py` 352L, `review_loop.py` 904L) | 16 / 10 / 7 / 0                        |
| Largest non-test / max CC / nesting     | `loop.py` 944L / CC 51 (`planner.py:main`) / **`N=6`** (was `N=10`, `-4` via `#509`)             | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | 278 (7.1%; unchanged; `+12` vs baseline `266`; `0675` re-cut)                                    | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), **1 stale** (`flow/__init__.py` 27/522), 12 shrinkable    | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / 147 / 8 (unchanged)                                                                          | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | **400** / 732 / **52** (was 402 / 730 / 64; `-2` docstrings, `-12` other prose)                  | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **173** (`-10` via `#511`, **`-11` vs baseline `184`**!) / 9 (`test_preflight.py` 999L)          | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | 7 SCCs / 10 hubs / 1 (`decomposition_summary`; unchanged)                                        | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                                       | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **519 / 6,891** (`+24` files / `+202` rows vs `3fdece020`; **`+96` vs baseline `423`**)          | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec./rec | 0/50 (0.0%) / 0.939 / **0.861** (was 0.939 / 0.858)                                              | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **14.325** (was 14.415) across **423** rows (`+8`) / 23                                          | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **859.65s** (`14.33m`) / `NOT_MEASURED` (`null`; `diff_med` **588.5**, was 595.0)                | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `ca57b27f07`)

- **Improved (9, up from 8):** `codebase.src.max_cc` `222 -> 51` (`-171.0`), **`codebase.src.return_typed_pct`
  `99.6% -> 99.9%`** (`+0.3` via `#506`), `codebase.src.broad_except` `148 -> 147` (`-1.0`),
  `codebase.src.silent_except_pass` `9 -> 8` (`-1.0`), `codebase.src.docstrings_total` `406 -> 400` (`-6.0`),
  `codebase.src.other_prose_comments` `114 -> 52` (`-62.0`), `codebase.architecture.import_cycle_count` `10 -> 7`
  (`-3.0`), `codebase.tests.unittest_imports` **`184 -> 173`** (`-11.0` via `#501`+`#511`), and
  `agent_loop.knowledge.touch_set_precision_mean` `0.935 -> 0.939` (`+0.004`). Non-latched wins: `ev_error_median`
  `14.415 -> 14.325`, `diff_lines_median` `595.0 -> 588.5`, `touch_set_recall_mean` `0.858 -> 0.861`, `max_nesting`
  `10 -> 6`, and `noqa_comments` `29 -> 27`.
- **Unchanged (4, down from 6):** `bare_except` (`0`), `over_budget_count` (`0`), `orphaned_override_count` (`1`),
  `revert_commits` (`0`).
- **Regressed (3, up from 2):** **`src.files_over_350` `21 -> 22`** (`+1` from `agent_defaults.py` `343 -> 352L` in
  `#495`; **`0684`** new), `src.shallow_wrappers` `266 -> 278` (`+12` vs baseline; `0675` re-cut in flight), and
  `agent_loop.knowledge.pending_fragment_files` `423 -> 519` (`+96` vs baseline / `+24` vs `3fdece020`; `0636`).

---

## 2. 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                                     |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |          7.4 / 10           |          8.7 / 10           | HAC: `7` SCCs, `10` hubs, `1` unimported (`decomposition_summary`) unchanged; `0531` Slice 5 (`calibration_scc`) in flight.                                                                             |
|  2  | **Modularity, Cohesion & File Sizing**                      |       7.2 / 10 (-0.1)       |          8.0 / 10           | HAC: `files_over_350` regressed **`21 -> 22`** (`agent_defaults.py` 352L in `#495`) & `files_over_900` `2 -> 3` (`review_loop.py` 904L in `#507`; **`0684`** new); `shallow_wrappers=278` (`0675`).     |
|  3  | **Complexity & Control Flow**                               |       7.6 / 10 (+0.6)       |          8.0 / 10           | HAC: `#509` cut `_run_review_stage_body` (`CC 49 / N=10 -> <= 15 / <= 4`), `#507` cut all 4 `review_loop.py` hotspots (`CC 29 -> 17`); `max_nesting` **`10 -> 6`**, `noqa` **`29 -> 27`** (`0677` S2).  |
|  4  | **Clean Code & Idiomatic Python**                           |       7.7 / 10 (+0.2)       |          8.1 / 10           | HAC: `return_typed_pct` **`99.6% -> 99.9%`** via `#506` (`3` untyped left in `planner.py`, `0678`); `91` env reads (`0223`), `74` `sys.exit` (`0534`), **0** CI typechecker jobs (`0533`).              |
|  5  | **Intention-Revealing & Self-Doc Code**                     |       9.1 / 10 (+0.1)       |          8.5 / 10           | HAC: `docstrings` **`402 -> 400`**, `other_prose` **`64 -> 52`** (`-62` vs baseline), `# why:` `730 -> 732` (`0153`).                                                                                   |
|  6  | **Extensibility & Plug-in Seams**                           |       7.8 / 10 (+0.1)       |          8.1 / 10           | HAC: `#495` added lazy `agent_defaults.__getattr__` + dynamic `agy` model discovery; `#502` added `held_out_suite.py` + CLI on `PassAtOneReport`; `#507`/`#509` extracted stage step helpers.           |
|  7  | **Testability, Verification & Determinism**                 |       8.7 / 10 (+0.2)       |          8.6 / 10           | HAC: `#511` cut `unittest` **`183 -> 173`** (`-10`, `-11` vs baseline; `0176`), `#505` fixed `LedgerLock` flake (`0676` closed); `5,731` tests (`+30`); `files_over_900=9` (`0679` S1).                 |
|  8  | **Error Handling, Resilience & Failure Modes**              |       9.2 / 10 (+0.1)       |          8.4 / 10           | HAC: `#508` (`0681`) auto-clears stale sole `FIND-CI-*` on green CI; `#495` (`0647`) stubs `os.killpg` in timeout tests & eliminates import-time `agy` subprocess hangs; `0` bare `except:`.            |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |          9.0 / 10           |          8.8 / 10           | HAC: `0` unpinned actions, `2` unpinned Dockerfiles (`0532`), `touch_precision=0.939`, `0` reverts; `CF-0100`..`CF-0102` flagged new pre-flight intent-hygiene gaps (`0685`).                           |
| 10  | **Observability, Provenance & Knowledge Retention**         |       8.1 / 10 (-0.1)       |          7.9 / 10           | HAC: `pending` regressed **`495 -> 519`** (`6,891` rows, `+96` vs baseline; `0636`), `0/8` `todo/flow-*.log` (`0412`), `tokens` `null` (`0682`); `touch_recall` `0.858 -> 0.861`.                       |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |       8.3 / 10 (+0.1)       |          8.5 / 10           | HAC: `0/50` reverts, `ev_err_med` **`14.325`**, `9` metrics beat baseline; `#502` shipped `held_out_suite.py`, yet `ecosystem_audit.py` still leaves `held_out_pass_at_1 = NOT_MEASURED` (`0683`).      |
| 12  | **Agent Loop Efficiency & Inference Economics**             |       7.0 / 10 (+0.1)       |          6.8 / 10           | HAC: `6/6` clean Neon flows (`#505`–`#509`, `#511`) passed in **`1+0` reviews** with `0` CI fails; offset by `30.3m` `execute->PR` wait (`#505`–`#508`), `45` cancels (`0443`), `PR #503` halt (`76m`). |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.1 / 10** (`8.2` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | Exact 12-aspect mean rose **`7.98 -> 8.09`** (`+0.11`, rounds **`8.0 -> 8.1 / 10`**; `8.2` on 10-asp basis) led by Complexity (`+0.6`), Typing (`+0.2`), and Verification (`+0.2`).                     |

---

## 3. Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@ca57b27f07`)

- **Done well:**
  - `#509` (`0192` Slice 2) decomposed `flow/stages/review.py:_run_review_stage_body` (`CC=49`, `nesting=10`) and `#507`
    (`0677` Slice 1) decomposed all `4` `entrypoint/review_loop.py` hotspots (`CC 29/29/25/24`), cutting repo-wide
    `max_nesting` **`10 -> 6`** and `# noqa` **`29 -> 27`** (Aspect 3 `+0.6`).
  - `#506` (`0678` Slice 1) annotated all `12` non-planner untyped functions (`return_typed_pct` **`99.6% -> 99.9%`**),
    and `#511` (`0176` Batch 2) migrated `10` more test modules off `unittest` (`unittest_imports` **`183 -> 173`**).
  - `#505` (`0676`) eliminated the `LedgerLock(timeout=10.0)` contention flake (`0` flakes across all subsequent flows),
    `#508` (`0681`) added green-CI auto-clear for stale sole `FIND-CI-*` findings, `#502` (`0672`) shipped
    `sandbox_executor.benchmark.held_out_suite` + `__main__.py`, and `#495` (`0647`) landed lazy `agy` model discovery.
  - All `6/6` fresh Neon flows (`#505`–`#509`, `#511`) passed Stage 4 in **`1+0` review passes** with `0` CI failures.
- **Could be better:**
  - `PR #495` pushed `agent_defaults.py` from `343L -> 352L` (regressing `src.files_over_350` `21 -> 22`, **`0684`**),
    and `PR #507` grew `entrypoint/review_loop.py` from `845L -> 904L` (`src.files_over_900` `2 -> 3`, **`0684`**).
  - Bean `0672` closed on `#502` without wiring `measure_agent_loop.py` to execute/read `sandbox_executor.benchmark`
    (`held_out_pass_at_1` remains `NOT_MEASURED`, **`0683`**).
  - Three new coordinator failures (`CF-0100`..`CF-0102`) caused `~86 min` of avoidable aborts/halts (`PR #503` `76m`,
    `0677`/`0680` Stage 2 `~10m`, `0678` Stage 1), missing pre-flight validation in `run_holon_flow.py` (**`0685`**) and
    `holon intent-check` (`0546`).
  - `execute -> PR open` spiked to `3.47–10.32 min` across concurrent wave `#505`–`#508` (`0/8` `todo/flow-*.log`,
    `0412`), Stage 4 double pushes cancelled `45` checks (`0443`), and `pending_fragment_files` reached `519` (`0636`).
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@ca57b27f07`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`#502` shipped suite; `measure_agent_loop.py` wiring filed as **`0683`**).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across `423` `ACT-CAL` rows awaiting **`0682`**).
  - `tool_call_failure_rate` & `context_compaction_loss`: `NOT_MEASURED` (`0680` in-flight / `0629`).
  - `test_flakiness_rate`: `NOT_MEASURED` (read-only audit does not execute multi-seed suites).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn, `execute->PR open`
    inner split, per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` (`0/8` `todo/flow-*.log`,
    `0412`).

---

## 4. Remediation Matrix Deltas (`3fdece020` -> `ca57b27f07`)

| Area                                  | Priority | Status at `holon-agentic-coder@ca57b27f07`                                                     | Bean                  |
| ------------------------------------- | :------: | ---------------------------------------------------------------------------------------------- | --------------------- |
| `ecosystem_audit` Pass@1 wiring       | `normal` | New: `#502` shipped `benchmark/__main__.py`, but `measure_agent_loop.py` still `NOT_MEASURED`  | **`0683`** (new)      |
| `agent_defaults` & `review_loop`      | `normal` | New: `agent_defaults.py` `352L` (`files_over_350` `21->22`) & `review_loop.py` `904L` (`>900`) | **`0684`** (new)      |
| Flow pre-flight hygiene (`CF-100..2`) |  `high`  | New: reject `bean NNNN`, `<40L` budget headroom, & unverified ratchets before Docker launch    | **`0685`** (new)      |
| Review stage & `review_loop` CC       |  `high`  | `0192` closed (`#509`, `N=10->6`); `0677` S1 closed (`#507`), S2 in flight (`noqa` `29->27`)   | ~~`0192`~~/`0677`     |
| Return typing (`99.6 -> 99.9%`)       | `normal` | `#506` annotated 12/15 functions; 3 remain in `planner.py` (`0678` Slice 2 queued)             | `0678` (in-prog)      |
| `unittest` removal (`183 -> 173`)     |  `high`  | `#511` migrated 10 modules off `unittest` (`-11` vs baseline `184`); Batch 3 in flight         | `0176` (in-prog)      |
| `LedgerLock` & stale `FIND-CI`        |  `high`  | Both closed via `#505` (`0676`) and `#508` (`0681`); `0` flakes across `#506`–`#511`           | ~~`0676`~~/~~`0681`~~ |
| `intent-check` budget headroom        |  `high`  | Extended with `CF-0101` (`resolver.py`/`review_report.py`/`turns.py` `<40L` cap proximity)     | `0546` (extended)     |
| Stage 4 push-batching (`#488` S2)     |  `high`  | Extended: `45/603` cancelled checks (`#495` `23`, `#502` `12`, `#505`–`#511` `10` S4->S5)      | `0443` (extended)     |
| Pending fragments (`519 / 6,891`)     |  `high`  | Extended: `+24` files / `+202` rows (`+96` vs baseline `423`); `HOLON_LEDGER_BOT_TOKEN` unset  | `0636` (extended)     |
| Flow logs & `execute->PR` timing      | `normal` | Extended: `0/8` `todo/flow-*.log` (`0/32`), `3.47–10.32m` `exec->PR` spike on `#505`–`#508`    | `0412` (extended)     |
