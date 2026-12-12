---
# holon-agentic-coder-ref-metadata-0850
title:
  "Coherence: split providers/openai.py (395 lines) below 350 by moving history reduction into
  providers/openai_history.py"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - audit
  - modularity
created_at: 2026-12-08T23:21:27Z
updated_at: 2026-12-09T03:27:03Z
---

## Notes

Found by reading the Coherence findings of the fifth-merge audit `docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`
(Modularity 9.3, signal `>350=3`): `src/holon_coherence/providers/openai.py` is 395 lines on coherence `origin/main`
`c58132cf`. Lines 41-166 are the history reduction (`deduplicate_openai_messages`, `summarize_openai_history` and six
private helpers), called only from `OpenAIProvider.clean`. The Anthropic provider already separates this
(`providers/anthropic_history.py`).

Proposed change: a behaviour-neutral move into the new module `src/holon_coherence/providers/openai_history.py`, plus a
new direct test file `tests/providers/test_openai_history.py`. No budget file or ratchet edit: the override for
`openai.py` (442) only ratchets down and the file stays above the 200 default (no new stale override, bean `0637`
unaffected).

Measured (prototype in a throwaway detached worktree of `c58132cf`, removed afterwards): `openai.py` 267 lines,
`openai_history.py` 138 lines; all 2599 tests pass with no test edit, ruff and mypy clean. Does not fix a held-out
benchmark task. File-disjoint from the sibling Gemini split (bean `0851`).

- 2026-12-08T23:24:47Z: Readiness (not launched): intent `todo/intent-0850-coh-split-openai-history.json` (slug
  `coh-split-openai-history`), touch set `src/holon_coherence/providers/openai.py`,
  `src/holon_coherence/providers/openai_history.py (new)`, `tests/providers/test_openai_history.py (new)`; none is a
  whole-tree ratchet path; file-disjoint from open coherence PRs #160 and #161 and from the sibling intents of beans
  `0849`-`0852`. `holon intent-check`: Missing none, 14 proposals, exit 1; the 14 proposed companions (other provider
  modules, parsers and seven existing test files) need no edit: the prototype full-suite run passed with zero test edits
  and `providers/_common.py` is at its 200-line budget, so it stays out.
  `launch_readiness.py --repo apps/holon-coherence --intent ...`: "No overlap in Holon-Agentic-Coder/holon-coherence for
  3 file(s).", exit 0. Coherence `origin/main` `c58132cf`, no `flow-*` worktree touches these files.
- 2026-12-08T23:41:51Z: First launch (23:29Z) omitted --target-worktree and ran against the agentic-coder repository; it
  failed on its own in Stage 3 (no changes, no PR); stray worktree and I-/P-/E- branches removed locally and on the
  remote. Relaunched 23:41Z with --target-worktree apps/holon-coherence/main on claude-agent/claude-fable-5-2, worktree
  apps/holon-coherence/flow-coh-split-openai-history.
- 2026-12-08T23:57:09Z: parked: Stage 2 halted on the plan Prettier gate (npx --yes prettier@3.8.4 not in the role
  image, registry fetch fails TLS verification; bean 0854). Intent branch I-1796773270-coh-split-openai-history/_
  pushed, no plan, no PR. Worktree apps/holon-coherence/flow-coh-split-openai-history and checkpoint kept; resume with
  --checkpoint (same runner/model) once 0854 is resolved.
- 2026-12-09T00:38:45Z: resumed from checkpoint (plan stage) after the registry became reachable: npx --yes
  prettier@3.8.4 --version prints 3.8.4 in holon/agent-claude; claude-agent/claude-fable-5-2, target
  apps/holon-coherence.
- 2026-12-09T01:03:19Z: Flow complete, awaiting maintainer merge: coherence PR #162 head 42fdd46e, Stage 4 APPROVED 3/3
  at iteration 2 (one Testing nit resolved in iteration 1), Stage 5 calibration
  plans/I-1796773270-coh-split-openai-history/P-1796776716-CLA-CF5.2_calibration.md in the PR diff (EV predicted 1.19,
  actual 0.55), CI green on the final head, MERGEABLE/CLEAN against main c58132cf. openai.py 267 lines,
  openai_history.py 138, new test file 137 (6 tests); execution notes report the held-out benchmark equal per task to
  base (49/41/8).
- 2026-12-09T03:27:03Z: Post-merge: PR #162 merged into holon-coherence main at 90a9032 (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- src/holon_coherence/providers/openai.py is below 350 lines and no longer defines deduplicate_openai_messages,
  summarize_openai_history or their private helpers; they live in src/holon_coherence/providers/openai_history.py, which
  is at or below 200 lines and does not import openai.py.
- OpenAIProvider.clean, OpenAIProvider.extract_cache_key_parts and every other public name of openai.py keep their
  signatures, defaults and behaviour; every existing test passes with no edit to an existing test file.
- tests/providers/test_openai_history.py exists, imports deduplicate_openai_messages and summarize_openai_history from
  holon_coherence.providers.openai_history, and pins: deduplication disabled, an older repeated long tool output
  replaced by the omitted marker with the stats count, recent turns left alone, inputs not mutated, a summarised middle
  with the stats count, and the unchanged return when no suffix start exists.
- holon-config/hygiene/module_budgets.json and every ratchet test are unchanged, and no shallow wrapper is added.
- The held-out benchmark is unchanged by this refactor: uv run --frozen python -m holon_coherence.benchmark --commit-sha
  `<sha>` --out `<report.json>` reports the same total, passed and open_tasks, and the same outcome per task, as on the
  flow's base commit (total 49, passed 41, open_tasks 8 on main c58132cf).
- uv run pytest, uv run task lint and uv run task typecheck pass.
- No docstrings and no comments other than '# why:' comments appear in the diff.

## Resolution

Delivered via [PR #162](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/162) and merged into `main`
(`90a9032`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: `providers/openai.py` split: history reduction (`deduplicate_openai_messages`,
  `summarize_openai_history` and helpers) moved to `providers/openai_history.py`; `openai.py` 395 to 267 lines,
  `openai_history.py` 138 lines; new direct test file `tests/providers/test_openai_history.py`. Behaviour-neutral, no
  existing test edited.
- **Verification & Tests**: head `42fdd46e` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-split-openai-history` on claude-agent/claude-fable-5-2.
