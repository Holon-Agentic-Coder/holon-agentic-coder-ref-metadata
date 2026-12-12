---
# holon-agentic-coder-ref-metadata-0851
title:
  "Coherence: split providers/gemini.py (366 lines) below 350 by moving history reduction into
  providers/gemini_history.py"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - audit
  - modularity
created_at: 2026-12-08T23:21:27Z
updated_at: 2026-12-09T03:27:04Z
---

## Notes

Found by reading the Coherence findings of the fifth-merge audit `docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`
(Modularity 9.3, signal `>350=3`): `src/holon_coherence/providers/gemini.py` is 366 lines on coherence `origin/main`
`c58132cf` (override 371, 5 lines of headroom). Lines 29-148 are the history reduction (`deduplicate_gemini_contents`,
`summarize_gemini_history` and five private helpers), called only from `GeminiProvider.clean`. The Anthropic provider
already separates this (`providers/anthropic_history.py`).

Proposed change: a behaviour-neutral move into the new module `src/holon_coherence/providers/gemini_history.py`, plus a
new direct test file `tests/providers/test_gemini_history.py`. `GeminiProvider.is_cloud_host` stays in place (the
shallow-wrapper allowance names it). No budget file or ratchet edit; the file stays above the 200 default (no new stale
override, bean `0637` unaffected).

Measured (prototype in a throwaway detached worktree of `c58132cf`, removed afterwards): `gemini.py` 245 lines,
`gemini_history.py` 132 lines; all 2599 tests pass with no test edit, ruff and mypy clean. Does not fix a held-out
benchmark task. File-disjoint from the sibling OpenAI split (bean `0850`).

- 2026-12-08T23:24:47Z: Readiness (not launched): intent `todo/intent-0851-coh-split-gemini-history.json` (slug
  `coh-split-gemini-history`), touch set `src/holon_coherence/providers/gemini.py`,
  `src/holon_coherence/providers/gemini_history.py (new)`, `tests/providers/test_gemini_history.py (new)`; none is a
  whole-tree ratchet path; file-disjoint from open coherence PRs #160 and #161 and from the sibling intents of beans
  `0849`-`0852`. `holon intent-check`: Missing none, 14 proposals, exit 1; the 14 proposed companions (other provider
  modules, parsers and seven existing test files) need no edit: the prototype full-suite run passed with zero test
  edits; the 5-line headroom warning is moot because the move shrinks the file to 245.
  `launch_readiness.py --repo apps/holon-coherence --intent ...`: "No overlap in Holon-Agentic-Coder/holon-coherence for
  3 file(s).", exit 0. Coherence `origin/main` `c58132cf`, no `flow-*` worktree touches these files.
- 2026-12-08T23:29:18Z: Launching flow coh-split-gemini-history on claude-agent/claude-fable-5-2
  (HOLON_TURN_STALL_SECONDS=600); readiness exit 0, coherence main c58132cf CI green.
- 2026-12-08T23:42:09Z: First launch ran against HAC (briefed command lacked --target-worktree); it failed by itself at
  Stage 3 (no changes), no PR; stray HAC worktree and I-/P-/E- branches removed, log kept as
  todo/flow-coh-split-gemini-history.wrong-repo-hac.log. Relaunching with --target-worktree apps/holon-coherence/main.
- 2026-12-08T23:58:43Z: parked: relaunch on Coherence (worktree apps/holon-coherence/flow-coh-split-gemini-history,
  intent branch I-1796773344-coh-split-gemini-history) halted in Stage 2 after 14.5 min: plan Prettier gate ran npx
  --yes prettier@3.8.4 (Coherence workflow pin) in a role image that carries only prettier 3.10.2, registry fetch failed
  UNABLE_TO_VERIFY_LEAF_SIGNATURE (confirmed in holon/agent-claude bc9eec7d; same cause as bean 0854, CF-0169). No plan
  branch pushed, no PR. Blocked by bean 0854; resume from checkpoint
  .holon/flow/checkpoint-coh-split-gemini-history.json (never a fresh launch) once the role image serves prettier 3.8.4
  offline or the registry is reachable.
- 2026-12-09T00:38:11Z: resumed from checkpoint on claude-agent/claude-fable-5-2 after the network switch: npx --yes
  prettier@3.8.4 --version prints 3.8.4 in holon/agent-claude (own probe).
- 2026-12-09T01:10:24Z: Flow complete, awaiting maintainer merge: Coherence PR #165 head f8a866b4, Stage 4 consensus 3/3
  APPROVED at iteration 1 (0 findings, no stall-budget error), Stage 5 calibration
  plans/I-1796773344-coh-split-gemini-history/P-1796776722-CLA-CF5.2_calibration.md in the PR diff, all 12 checks pass,
  MERGEABLE/CLEAN. gemini.py 245 lines, gemini_history.py 132, new test file 240.
- 2026-12-09T03:27:04Z: Post-merge: PR #165 merged into holon-coherence main at 95b68f2 (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- src/holon_coherence/providers/gemini.py is below 350 lines and no longer defines deduplicate_gemini_contents,
  summarize_gemini_history or their private helpers; they live in src/holon_coherence/providers/gemini_history.py, which
  is at or below 200 lines and does not import gemini.py.
- GeminiProvider.clean, GeminiProvider.extract_cache_key_parts and every other public name of gemini.py keep their
  signatures, defaults and behaviour; every existing test passes with no edit to an existing test file.
- tests/providers/test_gemini_history.py exists, imports deduplicate_gemini_contents and summarize_gemini_history from
  holon_coherence.providers.gemini_history, and pins: deduplication disabled, an older repeated long part replaced by
  the omitted marker with the stats count, recent turns left alone, inputs not mutated, a summarised middle with the
  stats count, and the unchanged return when no suffix start exists.
- holon-config/hygiene/module_budgets.json and every ratchet test are unchanged, and no shallow wrapper is added.
- The held-out benchmark is unchanged by this refactor: uv run --frozen python -m holon_coherence.benchmark --commit-sha
  `<sha>` --out `<report.json>` reports the same total, passed and open_tasks, and the same outcome per task, as on the
  flow's base commit (total 49, passed 41, open_tasks 8 on main c58132cf).
- uv run pytest, uv run task lint and uv run task typecheck pass.
- No docstrings and no comments other than '# why:' comments appear in the diff.

## Resolution

Delivered via [PR #165](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/165) and merged into `main`
(`95b68f2`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: `providers/gemini.py` split: history reduction (`deduplicate_gemini_contents`,
  `summarize_gemini_history` and helpers) moved to `providers/gemini_history.py`; `gemini.py` 366 to 245 lines,
  `gemini_history.py` 132 lines; new direct test file `tests/providers/test_gemini_history.py`. Behaviour-neutral, no
  existing test edited.
- **Verification & Tests**: head `f8a866b4` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-split-gemini-history` on claude-agent/claude-fable-5-2.
