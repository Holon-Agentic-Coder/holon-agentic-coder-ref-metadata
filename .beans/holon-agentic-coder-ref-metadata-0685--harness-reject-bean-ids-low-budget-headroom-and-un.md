---
# holon-agentic-coder-ref-metadata-0685
title: "Harness: reject bean IDs, low budget headroom, and unverified ratchets in flow preflight"
status: completed
type: task
priority: high
created_at: 2026-12-03T13:34:09Z
updated_at: 2026-12-13T15:05:08Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `CF-0100`..`CF-0102`)

Three coordinator failures landed in `.agents/ledger/coordinator-failures.jsonl` during the `#495..#511` batch across
the top two repeat categories (`intent-scope`: `31` rows, `brief`: `20` rows):

- **`CF-0100` (`brief`, Bean `0678` Slice 1):** `todo/intent-0678-hac-annotate-untyped-non-planner.json` passed host
  pre-flight even though its `goal` and `rationale` mentioned `'bean 0656'`, causing Stage 1 container validation to
  abort and forcing a worktree cleanup + relaunch.
- **`CF-0101` (`intent-scope`, Beans `0677` Slice 2 & `0680`):** Both flows failed Stage 2
  (`plan_touch_set_out_of_scope`, `~10 min` wasted) because `resolver.py` (`350/350L`), `review_report.py` (`803/803L`),
  and `turns.py` (`873/892L`) had `< 40` lines of headroom against `holon-config/hygiene/module_budgets.json`, forcing
  Stage 2 to extract cohesive sibling modules outside `intent.scope`.
- **`CF-0102` (`brief`, Bean `0675` / `PR #503`):** Spent `76.0 min` (`3.9m` plan + `15.0m` execute + `57.1m` Stage 4)
  before halting on `no-convergence` because the intent required `DEFAULT_MAX_WRAPPER_COUNT < 266` while expanding
  `check_shallow_wrappers.py` from `src/` (`298`) to `src/ + scripts/` (`351`), making the 3-file touch-set floor
  (`332`) mathematically unreachable.
- **`CF-0103` (`intent-scope`, Bean `0684` Slice 1, `2026-12-03T14:15:14Z`):** Aborted Stage 2
  (`plan_touch_set_out_of_scope` after `4.4 min`) because `agent_defaults.py` participates in pre-existing SCC
  `{agent_defaults, runners, local_llm, claude_credential}` in `tests/test_import_cycle_ratchet.py`
  (`BASELINE_CYCLE_EDGE_COUNTS`) via `local_llm.py:92` importing `normalise_agent_id`; splitting `agent_capabilities.py`
  without extracting `agent_id.py` and updating `local_llm.py` + `test_dry_normalization_numstat.py` would fail the
  import-cycle ratchet.
- **`CF-0104` (`intent-scope`, Bean `0689`, `2026-12-03T22:14:45Z`):** Aborted Stage 2 (`plan_touch_set_out_of_scope`
  after `3.7 min`, plus two Stage-2 worktrees to prune) because `test_ci_bookkeeping_gate_macos.py:335` asserted
  `status=in_progress` stops `walk_cancelled=True` and the intent slug exceeded `32` chars
  (`hac-walk-in-progress-prematrix-cancelled`).

### Proposed Change

1. Update `.agents/skills/holon_flow/scripts/run_holon_flow.py` pre-flight (for new intents, before launching Docker):
   - Refuse intents whose `slug` exceeds `32` characters (`CF-0104`).
   - Refuse intents whose `goal`, `description`, or `rationale` reference harness task IDs (`bean \d{4}`) or harness
     paths (`.beans/`, `todo/`, `.agents/`).
   - Check each existing `.py` file in `intent.scope` against `holon-config/hygiene/module_budgets.json`
     (`default_max_lines` or file override); when remaining headroom is `< 40` lines and no `(new)` sibling helper
     module is declared in `intent.scope`, emit a clear pre-flight refusal/warning (`CF-0101`).
   - Check whether any scoped module is listed in `tests/test_import_cycle_ratchet.py` (`BASELINE_CYCLE_EDGE_COUNTS`)
     and warn/refuse if incoming cycle callers are unaddressed when adding `(new)` sibling extractions (`CF-0103`).
2. Update `.agents/skills/holon_flow/SKILL.md` / intent-drafting guidance to require computing exact post-expansion
   baselines on `origin/main` before putting numeric ratchet thresholds in an intent goal (`CF-0102`).
3. Add hermetic unit tests in `tests/` covering the pre-flight bean-ID, budget-headroom, and cycle-edge checks.

### Expected Gain & Cost

- Prevents wasted Stage 1/2 container launches (`CF-0100`, `CF-0101`) and multi-iteration Stage 4 impossible-ratchet
  loops (`CF-0102`, `76.0 min` saved per recurrence).
- Cost: small host-side pre-flight check + tests in `.agents/skills/holon_flow/scripts/run_holon_flow.py`.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z, CF-0150): extend pre-flight headroom check to tests/
  against the 900-line test module limit (<120L headroom). Bean 0412 v1 (flow-hac-per-reviewer-timing-logs) burned
  4403.9s (73.4m) across 3 Stage 2 plans and 3 Stage 3 runs because tests/test_review_ensemble.py (854/900L = 46L
  headroom) forced splitting test_review_ensemble_serialization.py outside intent scope.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): CF-0152 logged for 0392 v2 (PR #669,
  hac-resolver-hist-plans-v2) hitting flow -> entrypoint import-cycle ratchet (15->16) on R2-F2 because shared helpers
  in review_markdown_gate.py and resolver.py (349/350L) needed deduplicating into acyclic leaf
  sandbox_executor/plan_paths.py. Also tests/test_agent_runner.py is now 900/900L (0L headroom) and
  test_flow_e2e_harness.py is 899/900L (1L headroom).

## Acceptance Criteria

- [x] `run_holon_flow.py` pre-flight refuses new intents mentioning harness bean IDs (`bean \d{4}`) or harness paths
      before spawning Stage 1.
- [x] `run_holon_flow.py` pre-flight checks `wc -l` vs `module_budgets.json` for scoped source files and flags `< 40L`
      headroom when no `(new)` sibling module is declared.
- [x] `uv run pytest` passes on the harness suite.

## Resolution

- Added `.agents/scripts/launch_readiness_hygiene.py` (`slug_length_refusal`, `harness_reference_refusal`,
  `budget_headroom_refusal`, `unverified_ratchet_refusal`, `import_cycle_advisories`) checking `> 32`-char slugs
  (`CF-0104`), harness bean IDs and `.beans/`/`todo/`/`.agents/` paths (`CF-0100`), `< 40L` source and `< 120L` test
  budget headroom against `holon-config/hygiene/module_budgets.json` and the `900L` test limit when no `(new)` sibling
  is declared (`CF-0101`, `CF-0150`), unverified numeric ratchet thresholds without `origin/main` baselines (`CF-0102`),
  and incoming cycle edges in `BASELINE_CYCLE_EDGE_COUNTS` (`CF-0103`).
- Wired these checks into `.agents/skills/holon_flow/scripts/run_holon_flow.py`,
  `.agents/scripts/launch_readiness_checks.py`, `.agents/scripts/make_brief.py` (`WRAPPER_CHECKS`), and documented the
  rules in `.agents/skills/holon_flow/SKILL.md`.
- Added hermetic tests in `tests/test_launch_readiness_hygiene.py`; verified with
  `uv run pytest tests/test_flow_*.py tests/test_launch_readiness*.py tests/test_make_brief.py tests/test_resume_preflight.py`
  (`374 passed`).
