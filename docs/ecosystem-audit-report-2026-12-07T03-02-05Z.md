# Holon Ecosystem Architecture & Source-Code Audit (2026-12-07T03-02-05Z)

**Trigger:** On-demand `/ecosystem-audit`
(`ecosystem_audit.py --ref origin/main --baseline todo/ecosystem-baseline-hac.json --json --out-dir todo --history-dir todo`)
executed strictly read-only inside throwaway detached worktrees (never in `apps/*/main`).\
**Snapshot JSON:**
[ecosystem-audit-report-2026-12-07T03-02-05Z.json](../todo/ecosystem-audit-report-2026-12-07T03-02-05Z.json).\
**Target `origin/main` commits:** `holon-agentic-coder@473d98b1f`, `holon-coherence@20a311a78`, plus auto-discovered
`local-llm-eval@11b72c782`. Coordinator failure ledger: `CF-0001..CF-0149` (`150` rows, `0` malformed lines, `92.7%`
repeat rate). Advisory target: **`9.5+ / 10` per aspect** (not hard-gated).

---

## 0. Headline

- **Targets unchanged on `origin/main` (`473d98b1f` HAC, `20a311a78` COH); both remain 100% GREEN:** HAC holds mean
  **`8.98 / 10`** and Coherence holds mean **`9.25 / 10`**. Both keep `100.0%` return typing under `mypy` (`4,403/4,403`
  HAC, `847/847` COH), `0` bare/silent `except`, `0` unpinned Actions or Docker `FROM`, and `0` reverts across the last
  `50` commits.
- **Top structural gaps preventing `9.5+` in `holon-agentic-coder`:**
  1. **Modularity (`8.4`, gap `1.1`) & Architecture (`8.9`, gap `0.6`):** `1` remaining `15`-module import cycle
     (`flow <-> entrypoint.execution_workspace <-> review_ensemble <-> review_target`; **0531**), `flow` hub
     `fan_in=160`, `17` non-test files `>350L` (`15` `>400L`; `local_llm.py` `858L`, `review_ensemble.py` `831L`,
     `turns.py` `820L`; **0746**), `254` shallow wrappers (**0713**), `6` stale + `1` orphaned (`calibration.py`)
     module-budget overrides (`11` shrinkable; **0537**).
  2. **Observability (`8.1` HAC / `7.8` COH):** `885` pending fragments (`10,281` rows) in HAC (**0636**) and `261`
     pending fragments (`2,510` rows) + `16` chronological violations in COH (**0620**); `tool_call_failure_rate`,
     `context_compaction_loss`, `test_flakiness_rate`, and `patch_to_verdict_latency_seconds` remain `NOT_MEASURED`;
     `tokens_median` draws from partial row coverage (**0782**).
  3. **Loop Efficiency (`7.7` HAC, gap `1.8` / `8.7` COH, gap `0.8`) & Self-Improvement (`9.3` HAC / `9.1` COH):**
     Coherence `held_out_pass_at_1` stays saturated at `1.0 (35/35)` (**0790**); harness/Stage 3/Stage 5 friction
     persists in **0796**, **0797**, **0791**–**0794**, **0383**, **0384**, **0403**, **0775**. _(Note: `0705` /
     `PR #635`, `0733` / `PR #636`, and `0704` / `PR #637` are currently in Stage 4 review on HAC.)_
- **Baseline Latch (`todo/ecosystem-baseline-hac.json`):** `11` improved, `4` unchanged, **`1` regressed**
  (`pending_fragment_files`: `423 -> 885`, blocked on `HOLON_LEDGER_BOT_TOKEN` -> **0636**), `1` skipped `NOT_MEASURED`
  (`pass_at_1`).

---

## 1. Quantitative Metrics & Hotspots

| Metric                                | `holon-agentic-coder@473d98b1f` | `holon-coherence@20a311a78` | `local-llm-eval@11b72c782` |
| ------------------------------------- | ------------------------------- | --------------------------- | -------------------------- |
| Non-test files / LOC                  | 490 / 70,578                    | 115 / 14,200                | 3 / 784                    |
| Functions / Return-typed / Typecheck  | 4,403 / 100.0% / `[mypy]`       | 847 / 100.0% / `[mypy]`     | 54 / 0.0% / `none`         |
| Test files / LOC / tests / >900L      | 529 / 140,038 / 6,458 / 0       | 108 / 28,223 / 1,454 / 0    | 4 / 891 / 76 / 0           |
| `unittest` imports                    | 0                               | 0                           | 0                          |
| Files >200 / >350 / >400 / >900       | 111 / 17 / 15 / 0               | 14 / 3 / 0 / 0              | 1 / 1 / 1 / 0              |
| Max CC / max nesting / noqa           | 18 / 6 / 23                     | 14 / 4 / 5                  | 16 / 4 / 0                 |
| Shallow wrappers                      | 254                             | 49                          | 5                          |
| Budget over / orphan / stale (shrink) | 0 / 1 / 6 (11)                  | 0 / 0 / 5 (9)               | `NOT_MEASURED` (no config) |
| Bare / broad / silent except          | 0 / 144 / 0                     | 0 / 5 / 0                   | 0 / 0 / 0                  |
| Docstrings / `# why:` / other prose   | 9 / 960 / 3                     | 0 / 40 / 0                  | 0 / 0 / 0                  |
| Direct env reads / `sys.exit`         | 76 / 61                         | 5 / 11                      | 3 / 3                      |
| Import cycles / top hub / unimported  | 1 / `flow` (`160`) / 0          | 0 / `settings` (`28`) / 0   | 0 / — / 3                  |
| Unpinned Actions / Docker `FROM`      | 0 / 0                           | 0 / 0                       | 8 / 0                      |
| Pending fragments (files/rows); chr.  | 885 / 10,281; 0                 | 261 / 2,510; 16             | `NOT_MEASURED` (no ledger) |
| KB / Wisdom files                     | 589 / 6                         | 91 / 4                      | `NOT_MEASURED`             |
| Reverts (w=50) / guardrail touches    | 0 (0.0%) / 4                    | 0 (0.0%) / 6                | 0 (0.0%, n=13) / 5         |
| Touch-set precision / recall          | 0.943 / 0.900                   | 0.992 / 0.992               | `NOT_MEASURED`             |
| EV error median / bug drag / cals     | 13.01 / 23 / 551                | 0.555 / 0 / 110             | `NOT_MEASURED`             |
| Duration median / tokens / diff LOC   | 934.6s / 132,132.0 / 527.0      | 250.3s / 88,117.0 / 346.5   | `NOT_MEASURED`             |
| Held-out `pass@1`                     | **0.816327** (40/49)            | **1.0** (35/35, saturated)  | `NOT_MEASURED` (no entry)  |

### Top Hotspots (`ecosystem-audit-report-2026-12-07T03-02-05Z.json`)

- **`holon-agentic-coder`:**
  - `top_complexity`: `scripts/measure_ci_head_durations.py` (`flatten_paged_items` CC 18, `fetch_pr_commits` CC 17,
    `render_summary` CC 17), `scripts/pre_commit_credentials.py` (`check_file_credentials` CC 16, nesting 6),
    `entrypoint/conflict_resolver.py:from_file` (CC 15), `entrypoint/review_loop_commit.py:_commit_resolution` (CC 15).
    (`sandbox_executor` `ORIGINAL_FROZEN_FUNCTION_LIMITS` is at `0`.)
  - `largest_files`: `local_llm.py` (`858L`), `review_ensemble.py` (`831L`), `turns.py` (`820L`), `agent_runner.py`
    (`686L`), `scaffold.py` (`656L`), `git_flow.py` (`620L`).
  - `budgets` orphaned: `calibration.py`; stale (`6`): `agent_defaults.py` (`294/494`), `entrypoint/planner.py`
    (`181/655`), `env_registry.py` (`32/931`), `flow/__init__.py` (`27/522`), `flow/review/loop.py` (`172/950`),
    `scripts/ci_timing_noise.py` (`309/434`).
  - `hot_files` (`w=50`): `tests/test_agent_runner.py` (`5`), `flow/lazy_exports.json` (`5`), `agent_runner.py` (`4`);
    `guardrail_touch_commits`: `4` (`9fba42b66a`, `79c4e017a0`, `0c8b5e6363`, `d30323b466`).
- **`holon-coherence`:**
  - `top_complexity`: `proxy/addon.py:server_connect` (CC 14, nesting 2),
    `scripts/check_no_harness_references.py:_discover_tree_files` (CC 13), `commands/ca.py:find_system_ca_bundle` (CC
    13), `commands/local_llm_route.py:probe_host_local_reachable` (CC 13), `commands/metrics.py:handle_metrics` (CC 13),
    `host_local.py:_split_authority` (CC 13, nesting 4).
  - `largest_files`: `container/lifecycle.py` (`396L`), `providers/openai.py` (`395L`), `providers/gemini.py` (`366L`),
    `scripts/ci_timing_gate.py` (`343L`), `host_local.py` (`343L`), `hybrid_cache.py` (`330L`).
  - `hot_files` (`w=50`): `proxy/wire_log.py` (`6`), `tests/proxy/test_wire_log.py` (`6`),
    `tests/test_metrics_aggregation.py` (`6`), `tests/test_mitm_addon_wire_and_edge.py` (`5`), `metrics/aggregation.py`
    (`5`), `tests/test_no_unittest_references.py` (`5`), `pyproject.toml` (`5`).
- **Explicit `NOT_MEASURED` gaps:** `tool_call_failure_rate` (no per-turn tool telemetry in repo ledgers),
  `context_compaction_loss` (session compaction logs outside target git history), `test_flakiness_rate` (read-only audit
  runs no multi-seed suites), `patch_to_verdict_latency_seconds` (GitHub check timestamps outside local git); plus
  `local-llm-eval` `budgets`, `knowledge`, and `held_out_pass_at_1` (no benchmark entrypoint or `holon-knowledge/`).

---

## 2. 12-Aspect Scorecard (Target `9.5+ / 10`, Advisory)

| #   | Aspect                        | HAC (`473d98b1f`) | Gap | COH (`20a311a78`) | Gap | Qualitative Assessment & Closing Bean(s)                                                                                      |
| --- | ----------------------------- | ----------------- | --- | ----------------- | --- | ----------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.9               | 0.6 | **9.6**           | —   | HAC: `1` `15`-module cycle + `flow` hub `160` (**0531**). COH at bar (`0` cycles, `0` unimported).                            |
| 2   | Modularity & sizing           | 8.4               | 1.1 | 9.3               | 0.2 | HAC: `17 >350L` (**0746**), `254` wrappers (**0713**), `6` stale/`1` orphan (**0537**). COH: **0637**.                        |
| 3   | Complexity & control flow     | 9.4               | 0.1 | **9.5**           | —   | HAC `sandbox_executor` `<=15`/`<=4`, `scripts/` CC `18` / nesting `6`, `23` `noqa` (**0747**). COH at bar.                    |
| 4   | Clean code & idiomatic Python | 8.8               | 0.7 | 9.4               | 0.1 | Both `100.0%` return-typed (`mypy`); HAC `76` env reads/`61` `sys.exit` (**0223**, **0533**). COH: `5`/`11`.                  |
| 5   | Self-documenting code         | **9.8**           | —   | **9.6**           | —   | Both at bar (`960` / `40` `# why:` in src; COH `0` docstrings/`0` non-`why` prose).                                           |
| 6   | Extensibility & seams         | 8.8               | 0.7 | 9.4               | 0.1 | `GitForge`/`env_registry`/`RunnerSpec`/`whole_tree_ratchets.json` clean; model table & CLI seams (**0270**, **0223**).        |
| 7   | Verification & determinism    | 9.4               | 0.1 | **9.5**           | —   | `0` `unittest`, `0` tests `>900L`; `test_flakiness_rate` & `patch_to_verdict_latency_seconds` `NOT_MEASURED` (**0759**).      |
| 8   | Resilience & failure modes    | **9.6**           | —   | **9.5**           | —   | `0` bare/`silent_pass`; `144` broad `except` in HAC; `90s` stall (**0384**) & quota abort (**0793**) open.                    |
| 9   | Security & guardrails         | **9.5**           | —   | **9.6**           | —   | `0` unpinned Actions/Docker; precision `0.943` / `0.992`; `launch_readiness` ratchet gap (**0796**).                          |
| 10  | Observability & knowledge     | 8.1               | 1.4 | 7.8               | 1.7 | Pending fragments `885` (**0636**) / `261` + `16` chrono (**0620**); `NOT_MEASURED` telemetry (**0782**, **0412**).           |
| 11  | Self-improvement efficacy     | 9.3               | 0.2 | 9.1               | 0.4 | `0` reverts; HAC `40/49`; COH `35/35` saturated (**0790**); harness preflight/prune (**0796**, **0792**, **0794**, **0791**). |
| 12  | Loop efficiency & economics   | 7.7               | 1.8 | 8.7               | 0.8 | `934.6s`/`132,132` tok HAC vs `250.3s`/`88,117` COH; Stage 5 CI & quota churn (**0383**, **0403**, **0793**, **0384**).       |
|     | **Mean (12 aspects)**         | **8.98**          |     | **9.25**          |     | HAC at/above `9.5`: `3/12` (5, 8, 9). COH at/above `9.5`: `6/12` (1, 3, 5, 7, 8, 9).                                          |

_(No new beans created: all gaps map cleanly to existing open beans listed above; in-flight beans `0733`, `0705`, `0704`
kept untouched.)_

---

## 3. Held-Out `pass@1` Per-Audit Trend

| Generated at           | Repo                  | Commit      | Status         | Pass@1   | Passed / Total |
| ---------------------- | --------------------- | ----------- | -------------- | -------- | -------------- |
| `2026-12-06T23:29:16Z` | `holon-agentic-coder` | `debd441fd` | `MEASURED`     | 0.816327 | 40 / 49        |
| `2026-12-06T23:29:16Z` | `holon-coherence`     | `94e7b768d` | `MEASURED`     | 0.857143 | 30 / 35        |
| `2026-12-07T00:14:33Z` | `holon-agentic-coder` | `ef2834000` | `MEASURED`     | 0.816327 | 40 / 49        |
| `2026-12-07T00:14:33Z` | `holon-coherence`     | `5cc09778c` | `MEASURED`     | 1.0      | 35 / 35        |
| `2026-12-07T01:48:29Z` | `holon-agentic-coder` | `83ccf7d58` | `MEASURED`     | 0.816327 | 40 / 49        |
| `2026-12-07T01:48:29Z` | `holon-coherence`     | `97201a6ed` | `MEASURED`     | 1.0      | 35 / 35        |
| `2026-12-07T02:34:54Z` | `holon-agentic-coder` | `473d98b1f` | `MEASURED`     | 0.816327 | 40 / 49        |
| `2026-12-07T02:34:54Z` | `holon-coherence`     | `20a311a78` | `MEASURED`     | 1.0      | 35 / 35        |
| `2026-12-07T03:02:05Z` | `holon-agentic-coder` | `473d98b1f` | `MEASURED`     | 0.816327 | 40 / 49        |
| `2026-12-07T03:02:05Z` | `holon-coherence`     | `20a311a78` | `MEASURED`     | 1.0      | 35 / 35        |
| `2026-12-07T03:02:05Z` | `local-llm-eval`      | `11b72c782` | `NOT_MEASURED` | `null`   | `null`         |
