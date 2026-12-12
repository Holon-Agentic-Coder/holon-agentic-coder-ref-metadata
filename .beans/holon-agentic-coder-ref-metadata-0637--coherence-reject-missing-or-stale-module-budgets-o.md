---
# holon-agentic-coder-ref-metadata-0637
title: "Coherence: reject missing or stale module_budgets overrides and prune dashboard and aggregation"
status: in-progress
type: task
priority: normal
tags:
  - holon-coherence
  - hygiene
  - module-budgets
created_at: 2026-11-27T15:53:29Z
updated_at: 2026-12-08T10:23:13Z
---

## Notes

### Evidence (2026-11-27 fifth-merge audit, `holon-coherence@4d2cfcf8`)

- [Coherence #67](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/67) (`63a6bf3f7`) extracted inline HTML
  into `src/holon_coherence/proxy/dashboard.html`, shrinking `src/holon_coherence/proxy/dashboard.py` from `383` lines
  to `9` lines.
- [Coherence #85](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/85) (`4d2cfcf81`) extracted shared math
  into `metrics_math.py`, shrinking `src/holon_coherence/metrics/aggregation.py` from `222` lines to `150` lines.
- Both files are now below Coherence's `200`-line default cap, yet `holon-config/hygiene/module_budgets.json` still
  carries stale overrides (`"src/holon_coherence/proxy/dashboard.py": 383` and
  `"src/holon_coherence/metrics/aggregation.py": 222`), because `scripts/check_module_budgets.py` /
  `tests/test_module_budgets.py` only prints a `Ratchet notice:` on shrinking overrides and does not reject missing or
  stale override entries.

### Proposed Change

1. Update Coherence `scripts/check_module_budgets.py` (and `tests/test_module_budgets.py`) to fail when
   `holon-config/hygiene/module_budgets.json` references a non-existent file path and report/enforce pruning overrides
   whose line count is at or below `default_max_lines` (mirroring HAC Bean `0585`).
2. Under maintainer budget-change authorisation, prune the stale `dashboard.py` (`9/383L`) and `metrics/aggregation.py`
   (`150/222L`) overrides from `holon-config/hygiene/module_budgets.json`.

### Expected Gain & Cost

- Keeps `holon-config/hygiene/module_budgets.json` accurate and prevents shrunk modules from creeping back up to old
  limits (`383L` / `222L`).
- Cost: ~30 lines in `scripts/check_module_budgets.py` + `tests/test_module_budgets.py` + budget prune.

### Audit evidence, 2026-12-05T11:51:47Z

coherence@55c0576 now has **5** stale overrides (was 4): `providers/translation.py` 11/442 (left by #119, 440L split to
an 11L facade), `proxy/dashboard.py` 9/383, `ab_testing/evaluation.py` 36/644, `commands/docker_ops.py` 172/221,
`metrics/aggregation.py` 150/222; 6 more overrides are shrinkable. Every split flow leaves its own override behind; a
split intent should prune its override in the same PR (the check already flags stale entries, but pruning needs the
maintainer's budget-file authorisation).

- 2026-12-05T13:53:01Z: Readiness check 2026-12-05 on coherence origin/main 5b3e6ef: AC #1/#3 already delivered (PR
  #90). The only open item, AC #2, is a prune of holon-config/hygiene/module_budgets.json; still stale there:
  proxy/dashboard.py 9/383, metrics/aggregation.py 152/222, commands/docker_ops.py 172/221, ab_testing/evaluation.py
  36/644, providers/translation.py 11/442 (anthropic.py 243/673 also shrinkable). Every remaining slice must edit the
  budget file, so no flow was launched: blocked on an explicit maintainer instruction for the budget-file change. A
  prune only tightens, so verify_frozen_config passes without the module-budget-change label, but the intent still needs
  a module_budget_change string recording that instruction.
- 2026-12-08T10:23:13Z: parked 2026-12-08: readiness re-check on coherence origin/main d64ba57. AC #1/#3 still delivered
  (PR #90: check_module_budgets.py fails on missing override targets and has --fail-on-stale-overrides). The only open
  item, AC #2, is still undelivered and is a prune of holon-config/hygiene/module_budgets.json (file unchanged since
  #55). Stale there now: proxy/dashboard.py 9/383, metrics/aggregation.py 154/222, commands/docker_ops.py 171/221,
  ab_testing/evaluation.py 36/644, providers/translation.py 11/442; 12 more overrides shrinkable (e.g.
  providers/anthropic.py 243/673, container/lifecycle.py 396/611). No slice avoids the budget file and the brief forbids
  editing it, so no intent was written and no flow launched. Blocked on an explicit maintainer instruction naming the
  prune (to be quoted in the intent's module_budget_change field); resume by launching a fresh single-file flow once
  given. No open coherence PRs and no coherence flow worktrees at check time.

## Acceptance Criteria

- [x] `scripts/check_module_budgets.py` fails immediately if `holon-config/hygiene/module_budgets.json` names a
      missing/deleted path and flags stale overrides at or below `default_max_lines`.
- [ ] Stale overrides for `src/holon_coherence/proxy/dashboard.py` and `src/holon_coherence/metrics/aggregation.py` are
      pruned from `holon-config/hygiene/module_budgets.json` under maintainer authorisation.
- [x] `uv run pytest` and `uv run task lint` pass with zero docstrings or comments.

## Flow

- **Slice 1 (`2026-11-27`, `coherence-budget-missing-fail`):** Covers AC #1 and AC #3 in
  `scripts/check_module_budgets.py` and `tests/test_module_budgets.py` (failing on missing/deleted overrides, flagging
  stale overrides, adding `--fail-on-stale-overrides`). Completed all 5 stages on `antigravity-agent` / `gemini-4-neon`:
  - PR: [Holon-Agentic-Coder/holon-coherence#90](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/90) (merged
    `8bf6f8ffe9`, head `d1bb3471`, review `APPROVED` on `1912f238`, 10/10 CI checks `SUCCESS`)
  - Calibration: `plans/I-1795798809-coherence-budget-missing-fail/P-1795798834-ANA-G4N_calibration.md` (EV predicted
    `-0.661`, actual `0.36`, delta `+1.02`)
  - Merged into `main`; bean stays `in-progress` because AC #2 (`module_budgets.json` pruning for `dashboard.py` and
    `metrics/aggregation.py`) remains deferred to Slice 2 (`todo/intent-coverage-0637.json`).
- **Audit update (`2026-11-28T00:01Z`, `holon-coherence@bcad21c86e`):**
  [PR #92](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/92) (`596a736`) shrank
  `src/holon_coherence/commands/docker_ops.py` to `174` lines (`<= 200` default cap, override `221`), adding a **3rd
  stale override**. `uv run python scripts/check_module_budgets.py --fail-on-stale-overrides` currently exits `1` on
  `main` (`docker_ops.py` `174/221`, `metrics/aggregation.py` `150/222`, `proxy/dashboard.py` `9/383`). Include
  `commands/docker_ops.py` in Slice 2's prune list.
- **Audit update (`2026-12-03`, `holon-coherence@3a23cfa`):** `--fail-on-stale-overrides` still fails on the same `3`
  stale overrides (`commands/docker_ops.py` `172/221`, `metrics/aggregation.py` `150/222`, `proxy/dashboard.py`
  `9/383`), plus `12` shrinkable overrides (`providers/anthropic.py` `621/673`, `providers/openai.py` `395/442`,
  `proxy/addon.py` `267/316`, etc.).

### Evidence (2026-12-05 fifth-merge audit, coherence `ad42272`)

- Stale overrides rose 3 to 4: #111 split `ab_testing/evaluation.py` to 36 lines and left its 644 override; also
  `proxy/dashboard.py` 9/383, `metrics/aggregation.py` 150/222, `commands/docker_ops.py` 172/221.

## Resolution
