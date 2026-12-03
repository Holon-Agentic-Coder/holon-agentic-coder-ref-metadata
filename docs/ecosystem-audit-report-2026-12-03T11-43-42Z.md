# Holon Ecosystem Architecture & Source-Code Audit (2026-12-03T11:43:42Z)

**Refreshed:** 2026-12-03T11:43:42Z (`holon-agentic-coder@3fdece020`, +6 PRs `#482`, `#496`, `#498`–`#501` since
`f009800b7`; `holon-coherence@28507d433` unchanged from prior refresh)  
**Previous snapshot:** [ecosystem-audit-report-2026-12.md](ecosystem-audit-report-2026-12.md) (2026-12-03T07:24:40Z,
`holon-agentic-coder@f009800b7`, `holon-coherence@28507d433`)  
**Latched HAC baseline:** `todo/ecosystem-baseline-hac.json` (`c176d4a3a`, `2026-12-02T23:18:00Z`)  
**JSON snapshots:** `todo/ecosystem-audit-report-2026-12-03T11-43-42Z.json` (and pointer
`todo/ecosystem-audit-latest-hac.json`)  
**Remediation beans added or extended by this refresh:** `0682` (new); `0408`, `0412`, `0443`, `0636`, `0675`, `0679`
(extended); `0176`, `0531`, `0629`, `0652`, `0674` (updated on merge)

**Method note:** all metrics below were re-measured read-only inside a throwaway detached `origin/main` worktree via
`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` at `holon-agentic-coder@3fdece020`, scanning
all non-test `.py` trees (`apps/*/src/**` + `scripts/**` + `integration_test/**`). Target score is **`9.5+ / 10` per
aspect (advisory only; no hard gate yet)**.

---

## 1. Metrics Summary (`holon-agentic-coder@3fdece020` vs `f009800b7`)

| Metric (`ecosystem_audit.py`)           | `holon-agentic-coder` (`3fdece020` vs `f009800b7`)                                             | `holon-coherence` (`28507d433`, prior) |
| --------------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------- |
| Non-test Python files / LOC             | 445 / 64,657 (was 443 / 64,431; `+2` / `+226L`)                                                | 83 / 13,140                            |
| Test files / LOC / `test_*`             | 469 / 123,161 / 5,701 (was 468 / 122,504 / 5,675)                                              | 77 / 23,942 / 1,238                    |
| Functions / return-typed                | 3,896 / 99.6% (was 3,877 / 99.6%; `15` untyped `0678`)                                         | 756 / 98.7%                            |
| Files > 200L / > 350L / > 400L          | 83 / 21 / 19 (unchanged; `loop.py` 944L, `env_registry.py` 911L)                               | 16 / 10 / 7                            |
| Largest non-test / max CC / nesting     | `loop.py` 944L / `env_registry.py` 911L / CC 51 (`planner.py:main`) / N=10                     | `ab_testing/evaluation.py` 642L / 24   |
| Shallow wrappers                        | **278** (7.1%; was 276 / 7.1%; `+2` via `#499` `turns.py`, `+12` vs baseline `266`)            | 52 (6.9%)                              |
| Module budget overrides                 | 0 over, 1 orphaned (`calibration.py`), 2 stale, 12 shrinkable                                  | 0 over, 0 orphaned, 3 stale, 4 shr.    |
| Bare / broad `except` / silent `pass`   | 0 / 147 / 8 (unchanged)                                                                        | 0 / 26 / 5                             |
| Docstrings / `# why:` / other prose     | 402 / **730** / 64 (`# why:` `+7` via `#496`, `#498`–`#501`; was 402 / 723 / 64)               | 0 / 0 / 0                              |
| `unittest` imports / test files > 900L  | **183** (`-8` via `#501`, **`-1` vs baseline `184`**!) / **9** (`+1`: `test_preflight` 999L)   | 27 / 3 (`test_mitm_addon_sse.py` 1316) |
| Import cycles (SCCs) / hubs / unimp.    | **7 SCCs** (`-3` via `#500` + `#496` broke `flow/github -> launcher`) / 10 hubs / 1            | 1 SCC (`commands.*`) / 10 hubs / 2     |
| Unpinned GitHub Actions / Dockerfiles   | 0 / 2 (`Dockerfile` uv & python:3.13-slim)                                                     | 27 / 0                                 |
| Pending ledger fragments (files/rows)   | **495 / 6,689** (`+18` files / `+561` rows vs `f009800b7`; `+72` vs baseline `423`)            | 132 / 1,389 (`16` chrono violations)   |
| Reverts (`window=50`) / touch prec.     | 0/50 (0.0%) / **0.939** (was 0.938; recall **0.858**, was 0.855)                               | 0/50 (0.0%) / 0.987                    |
| Calibration `ev_error_med` / `bug_drag` | **14.415** (was 14.545) across **415** rows (`+6`) / 23                                        | 0.56 across 67 rows / 0                |
| `duration_seconds_median` / `tokens`    | **743.7s** (`12.40m`, 12 rows) / `NOT_MEASURED` (`null` across 415 rows; `diff_med` **595.0**) | `NOT_MEASURED` / `NOT_MEASURED`        |

### Baseline Latch Deltas (`holon-agentic-coder`, `c176d4a3a` -> `3fdece020`)

- **Improved (8, up from 6):** `codebase.src.max_cc` `222 -> 51` (`-171.0`), `codebase.architecture.import_cycle_count`
  **`10 -> 7`** (`-3.0` via `#500`), `codebase.tests.unittest_imports` **`184 -> 183`** (`-1.0` via `#501`, flipping
  from `+7` regression to net improvement), `codebase.src.broad_except` `148 -> 147` (`-1.0`),
  `codebase.src.silent_except_pass` `9 -> 8` (`-1.0`), `codebase.src.docstrings_total` `406 -> 402` (`-4.0`),
  `codebase.src.other_prose_comments` `114 -> 64` (`-50.0`), and `agent_loop.knowledge.touch_set_precision_mean`
  `0.935 -> 0.939` (`+0.004`). Non-latched wins: `ev_error_median` `14.545 -> 14.415`, `diff_lines_median`
  `599.0 -> 595.0`, `touch_set_recall_mean` `0.855 -> 0.858`, and Stage 5 `chore(calibration)` CI wait held
  **`1.78–2.38 min` (`1.83m` med)** across `6/6` PRs.
- **Unchanged (6):** `files_over_350` (`21`), `return_typed_pct` (`99.6%`), `bare_except` (`0`), `over_budget_count`
  (`0`), `orphaned_override_count` (`1`), `revert_commits` (`0`).
- **Regressed (2, down from 3):** `src.shallow_wrappers` `266 -> 278` (`+12` vs baseline / `+2` vs `f009800b7` from
  `#499` `turns.py`; `0675` in-progress), and `agent_loop.knowledge.pending_fragment_files` `423 -> 495` (`+72` vs
  baseline / `+18` vs `f009800b7`; `0636`).

---

## 2. 12-Aspect Advisory Scorecard (`9.5+ / 10` Target; Not Enforced)

|  #  | Aspect                                                      |    `holon-agentic-coder`    |  `holon-coherence` (prior)  | Signals, Deltas & Remediation Links                                                                                                                                                                      |
| :-: | ----------------------------------------------------------- | :-------------------------: | :-------------------------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   |       7.4 / 10 (+0.5)       |          8.7 / 10           | HAC: `#500` cut SCCs **`10 -> 7`** (`conflict_gate<->posting`, `stage_conflicts`, `ledger/query<->rows`) & `#496` broke `flow/github -> launcher`; `7` SCCs remain (`0531`).                             |
|  2  | **Modularity, Cohesion & File Sizing**                      |          7.3 / 10           |          8.0 / 10           | HAC: `#496` (`github_token.py` 34L) & `#482` (`preflight_image_commit.py` 146L) isolated helpers; 21 >350L, `shallow_wrappers` `276 -> 278` (`0675`), 1+2 overrides (`0585`).                            |
|  3  | **Complexity & Control Flow**                               |          7.0 / 10           |          8.0 / 10           | HAC: `max_cc=51` (`planner.py:main`, `0531`), `_run_review_stage_body` CC 49 / N=10 (`0192`), 29 `# noqa` (`0677`).                                                                                      |
|  4  | **Clean Code & Idiomatic Python**                           |          7.5 / 10           |          8.1 / 10           | HAC: 99.6% return-typed (`15` untyped `0678`), 91 env reads (`0223`), 74 `sys.exit` (`0534`), **0** static typecheckers in CI (`0533`).                                                                  |
|  5  | **Intention-Revealing & Self-Doc Code**                     |          9.0 / 10           |          8.5 / 10           | HAC: docstrings `402`, other prose `64`, `# why:` grew `723 -> 730` (`+7` across `#496`, `#498`–`#501`; `0153`).                                                                                         |
|  6  | **Extensibility & Plug-in Seams**                           |       7.7 / 10 (+0.2)       |          8.1 / 10           | HAC: `#496` added `CommandRunner` Protocol leaf seam, `#499` unified `AuthoringOutcome.token_usage`, `#500` turned 3 cycles into DAG seams; `0192` Slice 2 pending.                                      |
|  7  | **Testability, Verification & Determinism**                 |       8.5 / 10 (+0.2)       |          8.6 / 10           | HAC: `#501` cut `unittest` **`191 -> 183`** (`-8`, below baseline `184`; `0176`) & `5,701` tests (`+26`); offset by `test_preflight.py` `999L` (`files_over_900` `8 -> 9`, `0679`).                      |
|  8  | **Error Handling, Resilience & Failure Modes**              |       9.1 / 10 (+0.1)       |          8.4 / 10           | HAC: `#498` (`0674`) raised `DEFAULT_MEMORY_LIMIT` `"4g" -> "12g"` (`CF-0098`); offset by `CF-0099` on `#496` (`0681`) & warning-only Prettier in `execution_notes_format.py` (`0408`).                  |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** |       9.0 / 10 (+0.2)       |          8.8 / 10           | HAC: `#482` (`0652`) stamped `org.holon.source-commit` + added `preflight_image_commit.py` drift gate; `touch_precision` `0.939`, `0` unpinned actions, `2` unpinned Dockerfiles (`0532`).               |
| 10  | **Observability, Provenance & Knowledge Retention**         |       8.2 / 10 (+0.1)       |          7.9 / 10           | HAC: `#499` (`0629` S2) wired Stage 3 `tokens` ledger emission & `#482` added image provenance; offset by `pending` `477 -> 495` (`0636`), `0/6` logs (`0412`), `agy` text mode (`0682`).                |
| 11  | **Self-Improvement Efficacy & Non-Regression**              |       8.2 / 10 (+0.2)       |          8.5 / 10           | HAC: `0/50` reverts, `ev_err_med` **`14.415`**, `unittest` & `cycles` beat baseline; offset by `shallow_wrappers` (`0675`), `pending` (`0636`), `held_out_pass_at_1 = NOT_MEASURED` (`0672`).            |
| 12  | **Agent Loop Efficiency & Inference Economics**             |       6.9 / 10 (+0.1)       |          6.8 / 10           | HAC: `4/4` clean Neon flows (`#498`–`#501`) ran **`27.0–35.0m` (`33.4m` med)** with **`1+0` reviews** & `1.83m` med S5 CI; `#482` (`550m`) & `#496` (`291m`) + `0443` S2 (`86` canc) drag.               |
|     | **Overall (12-aspect mean / 10-aspect prior basis)**        | **8.0 / 10** (`8.1` 10-asp) | **8.3 / 10** (`8.4` 10-asp) | Exact 12-aspect mean rose **`7.77 -> 7.98`** (`+0.21` real gain; rounds to `8.0 / 10` matching prior headline; `8.1` on 10-asp basis) led by Architecture (`+0.5`) & Testing/Security/Efficacy (`+0.2`). |

---

## 3. Done Well, Could Be Better & `NOT_MEASURED` Gaps (`holon-agentic-coder@3fdece020`)

- **Done well:**
  - `#500` (`0531` Slice 4) eliminated all `3` two-module import cycles (`import_cycle_count` `10 -> 7`, beating
    baseline) and `#496` (`0531` Slice 3) broke `flow/github -> launcher` via `github_token.py` + `CommandRunner`
    Protocol with AST boundary tests.
  - `#501` (`0176` Batch 1) migrated `10` test modules off `unittest`, cutting `tests.unittest_imports` from
    `191 -> 183` (`-8`, beating baseline `184`).
  - `#482` (`0652`) stamped `org.holon.source-commit` on built Docker role images and added `preflight_image_commit.py`
    drift enforcement; `#498` (`0674`) raised `DEFAULT_MEMORY_LIMIT` `"4g" -> "12g"`; `#499` (`0629` Slice 2) wired
    `AuthoringOutcome.token_usage` into Stage 3 execution summary ledger rows (`outcome.py`).
  - All `4` clean Neon slices (`#498`–`#501`) completed end-to-end in `27.02–34.97 min` (`33.41 min` med) with `1+0`
    review iterations, `0` CI failures, and `1.78–2.38 min` Stage 5 `chore(calibration)` CI waits (`#488`).
- **Could be better:**
  - Inspecting `agent_runner.py:AntigravityAgentRunner.compose_cmd()` reveals `agy ... -p` still runs in default
    `--output-format text` mode (as do `ClaudeAgentRunner`/`CodexAgentRunner`), so `turns.py:parse_token_usage()` gets
    no JSON usage fields on live `antigravity-agent` turns and `tokens` stays `null` even after `#499` (`0682` new).
  - `#496` hit `CF-0097` (`52.37 min` Stage 3 under `--pids-limit=512`), `execution_notes_format.py` warned instead of
    failing closed on Prettier so `executions/E-1796268608-ANA-G4N.md` failed `hygiene` `3x` (`0408`), and `CF-0099`
    left `FIND-CI-001` open across `3` `3/3 APPROVED` iterations (`44.0 min` wasted -> `0681`).
  - `#482` ran `550.10 min` (`44` CI heads, `93` cancelled checks, `79` on `fix->chore` double pushes -> `0443`) across
    `25` Opus + `5` Neon review iterations and pushed `tests/test_preflight.py` from `870L -> 999L` (`files_over_900`
    `8 -> 9`, `0679`).
  - `shallow_wrappers` (`276 -> 278` via `#499`, `0675`), `pending_fragment_files` (`477 -> 495` / `6,689` rows,
    `0636`), and `0/6` `todo/flow-*.log` (`0/24` across four batches, `0412`) persist.
- **Explicit `NOT_MEASURED` Instrumentation Gaps (`holon-agentic-coder@3fdece020`):**
  - `held_out_pass_at_1`: `NOT_MEASURED` (`0672` in-progress).
  - `tokens_per_verified_merge`: `NOT_MEASURED` (`tokens: null` across all `415` `ACT-CAL` rows; `#499` landed Stage 3
    ledger persistence, awaiting `--output-format json` runner emission `0682` + `0629` Slice 3).
  - `tool_call_failure_rate` & `context_compaction_loss`: `NOT_MEASURED` (`0680` / `0629`).
  - `test_flakiness_rate`: `NOT_MEASURED` (read-only audit does not run multi-seed suites; `0676` open).
  - `patch_to_verdict_latency_seconds` & wrapper/inner step timings (`pre-flight`, Stage 1 turn, `execute->PR open`
    inner split, per-reviewer, resolver inner split, container `ci_wait`): `NOT_MEASURED` in git ledgers / `0/6` missing
    `todo/flow-*.log` (`0412`).

---

## 4. Remediation Matrix Deltas (`f009800b7` -> `3fdece020`)

| Area                              | Priority | Status at `holon-agentic-coder@3fdece020`                                                     | Bean              |
| --------------------------------- | :------: | --------------------------------------------------------------------------------------------- | ----------------- |
| Runner structured JSON tokens     |  `high`  | New: `AntigravityAgentRunner` runs `agy` in text mode so `tokens` remains `null` after `#499` | **`0682`** (new)  |
| Stale `FIND-CI` no-convergence    |  `high`  | Filed from `CF-0099` (`PR #496`, `44.0 min` wasted across `3/3 APPROVED` iters)               | `0681` (`todo`)   |
| Container memory headroom (`12g`) |  `high`  | Closed via `#498` (`DEFAULT_MEMORY_LIMIT = "12g"`)                                            | ~~`0674`~~        |
| Import cycles (`10 -> 7` SCCs)    |  `high`  | `#496` broke `flow/github -> launcher`, `#500` broke 3 two-module cycles; 7 SCCs remain       | `0531` (in-prog)  |
| `unittest` removal (`191 -> 183`) |  `high`  | `#501` migrated 10 modules off `unittest`, beating `184` baseline                             | `0176` (in-prog)  |
| Oversized `>900L` test files      | `normal` | Extended with `tests/test_preflight.py` (`870 -> 999L` via `#482`; now `9` files `>900L`)     | `0679` (extended) |
| Shallow wrapper ratchet           | `normal` | Tick up `276 -> 278` via `#499` `turns.py`; `0675` flow in-progress                           | `0675` (extended) |
| Stage 3 Prettier fail-closed      |  `high`  | `#496` `execution_notes_format.py` warned instead of failing closed (`3x` `hygiene` fail)     | `0408` (extended) |
| Stage 4 push-batching (`#488` S2) |  `high`  | `#488` S5 CI stayed `1.78–2.38m`; `#482` (`79`) & `#498`–`#501` (`7`) double-push cancels     | `0443` (extended) |
| Pending fragments (`495 / 6,689`) |  `high`  | `+18` files / `+561` rows; `HOLON_LEDGER_BOT_TOKEN` still unset                               | `0636` (extended) |
| Flow logs & step timings          | `normal` | `0/6` `todo/flow-*.log` (`0/24` across 4 batches); `dur_med = 743.7s` across `12` rows        | `0412` (extended) |
| Image source-commit provenance    |  `high`  | Target slice landed via `#482`; harness `install_holon.py`/`post-pr-merge` gate open          | `0652` (in-prog)  |
