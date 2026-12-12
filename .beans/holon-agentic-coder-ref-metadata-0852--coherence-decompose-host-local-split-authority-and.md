---
# holon-agentic-coder-ref-metadata-0852
title: "Coherence: decompose host_local._split_authority and drop its C901, PLR0911 and PLR0912 suppression"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - audit
  - complexity
created_at: 2026-12-08T23:21:27Z
updated_at: 2026-12-09T03:27:04Z
---

## Notes

Found by reading the Coherence findings of the fifth-merge audit `docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`
(signals `noqa=5`, max nesting 4): `_split_authority` in `src/holon_coherence/host_local.py` (lines 76-115 on coherence
`origin/main` `c58132cf`) is the only production function that suppresses three complexity rules at once
(`# noqa: C901, PLR0911, PLR0912`): cc 13, nesting 4, seven returns. It has no direct test; `tests/test_host_local.py`
pins it through `parse_local_target` but misses a malformed bracketed literal, a bracketed literal without a port and
the port bounds.

Proposed change: decompose it into named steps inside `host_local.py` (no new module: `normalize_host` is named by the
shallow-wrapper allowance and a new module needing it would create an import cycle), remove the suppression, and add the
missing characterisation cases first. No ratchet edit: `tests/test_complexity_baseline.py` asserts `<= 5`, so four
suppressions pass; lowering the ceiling to 4 is a later solo sweep (ratchet path).

Measured (prototype in a throwaway detached worktree of `c58132cf`, removed afterwards): `host_local.py` 347 lines
(override 357), ruff and mypy clean with the noqa removed, all 2595 tests pass with no test edit. Does not fix a
held-out benchmark task; does not touch `host_addresses.py` (open PR #160).

- 2026-12-08T23:24:47Z: Readiness (not launched): intent `todo/intent-0852-coh-decompose-split-authority.json` (slug
  `coh-decompose-split-authority`), touch set `src/holon_coherence/host_local.py`, `tests/test_host_local.py`; none is a
  whole-tree ratchet path; file-disjoint from open coherence PRs #160 and #161 and from the sibling intents of beans
  `0849`-`0852`. `holon intent-check`: Missing none, 7 proposals, exit 1; the 7 proposed companions (cli.py,
  mitm_addon.py, settings.py and four test files) need no edit: the prototype full-suite run passed with zero test
  edits; `tests/test_proxy_lifecycle.py` is deliberately left out because bean `0849` holds it; the 14-line headroom
  warning is covered by the prototype (347 of 357). `launch_readiness.py --repo apps/holon-coherence --intent ...`: "No
  overlap in Holon-Agentic-Coder/holon-coherence for 2 file(s).", exit 0. Coherence `origin/main` `c58132cf`, no
  `flow-*` worktree touches these files.
- 2026-12-08T23:29:29Z: Launch: readiness re-run exit 0 (no overlap, 2 files), coherence main c58132cf CI green, agent
  image source-commit equals engine head bc9eec7d; launching on claude-agent / claude-fable-5-2 with
  HOLON_TURN_STALL_SECONDS=600.
- 2026-12-08T23:45:33Z: First launch ran against the wrong repository (launch command lacked --target-worktree, wrapper
  defaulted to apps/holon-agentic-coder/main): Stage 3 executor refused, no code change, no PR; wrapper exited 1 on its
  own. Stray HAC worktree, local and remote I-/P-/E- branches removed, log and state moved aside. Relaunching with
  --target-worktree apps/holon-coherence/main.
- 2026-12-08T23:59:57Z: parked: relaunch against Coherence (flow worktree
  apps/holon-coherence/flow-coh-decompose-split-authority, intent branch I-1796773549-coh-decompose-split-authority/_)
  halted at Stage 2 after 12.2 min; plan Prettier gate ran npx --yes prettier@3.8.4 (Coherence workflow pin) in a role
  image carrying only prettier 3.10.2 and the registry fetch failed UNABLE_TO_VERIFY_LEAF_SIGNATURE. Same confirmed
  cause as bean 0854 / CF-0169; no PR opened, no plan committed. Blocked by bean 0854; resume from checkpoint
  apps/holon-coherence/flow-coh-decompose-split-authority/.holon/flow/checkpoint-coh-decompose-split-authority.json
  (never a fresh launch) on claude-agent / claude-fable-5-2 once the role image serves prettier 3.8.4 offline or the
  registry is reachable.
- 2026-12-09T00:38:16Z: resume: registry reachable again (npx --yes prettier@3.8.4 --version prints 3.8.4 in
  holon/agent-claude); resuming from the Stage 2 checkpoint in apps/holon-coherence/flow-coh-decompose-split-authority
  on claude-agent / claude-fable-5-2.
- 2026-12-09T01:01:19Z: Flow complete, awaiting maintainer merge: holon-coherence PR #163, head 179ede14, Stage 4
  consensus 3/3 APPROVED at iteration 1 (0 critical, 0 important, 0 nit; no stall-budget error), Stage 5 calibrated
  (plans/I-1796773549-coh-decompose-split-authority/P-1796776726-CLA-CF5.2_calibration.md in the PR diff, EV predicted
  4.80, actual 5.33), all 12 CI checks pass, MERGEABLE/CLEAN. host_local.py 345 lines (budget 357), no noqa left, only
  the three kept why-comments; diff touches host_local.py and tests/test_host_local.py plus flow artifacts.
- 2026-12-09T03:27:04Z: Post-merge: PR #163 merged into holon-coherence main at d383c6d (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- _split_authority in src/holon_coherence/host_local.py carries no noqa comment, and uv run ruff check reports no C901,
  PLR0911 or PLR0912 finding for host_local.py; no new noqa appears anywhere.
- _split_authority keeps its signature and returns the same value as before for every input; parse_local_target and
  _entry_matches are unchanged callers.
- tests/test_host_local.py pins the added inputs with today's results: '[::1', '[::1]x', '[]:80', 'localhost:65536',
  'host:notaport' and 'a:b:c' parse to None; '[::1]' to LocalTarget('::1', None); '[fe80::1%en0]:9' to
  LocalTarget('fe80::1', 9); 'localhost:1' and 'localhost:65535' to their host and port. Every existing case stays.
- src/holon_coherence/host_local.py is at or below 357 lines; holon-config/hygiene/module_budgets.json and every ratchet
  test are unchanged; no shallow wrapper is added and normalize_host, encode_targets and targets_from_env are untouched.
- The held-out benchmark is unchanged by this refactor: uv run --frozen python -m holon_coherence.benchmark --commit-sha
  `<sha>` --out `<report.json>` reports the same total, passed and open_tasks, and the same outcome per task, as on the
  flow's base commit (total 49, passed 41, open_tasks 8 on main c58132cf).
- uv run pytest, uv run task lint and uv run task typecheck pass.
- No docstrings and no comments other than '# why:' comments appear in the diff.

## Resolution

Delivered via [PR #163](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/163) and merged into `main`
(`d383c6d`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: `_split_authority` in `host_local.py` decomposed into named steps; the
  `# noqa: C901, PLR0911, PLR0912` suppression removed (`host_local.py` 345 lines); characterisation cases added to
  `tests/test_host_local.py` (malformed bracketed literals, port bounds, bracketed literal without port). No ratchet
  edit.
- **Verification & Tests**: head `179ede14` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-decompose-split-authority` on claude-agent/claude-fable-5-2.
