---
# holon-agentic-coder-ref-metadata-0846
title:
  "HAC: review_markdown_gate falls back to bare npx prettier and its why comment names an unpinned spec that no longer
  exists"
status: completed
type: bug
priority: low
tags:
  - holon-agentic-coder
  - hygiene
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-09T11:34:21Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`). Residue of bean `0832` (PR `#690`, merged `0f83e58a`), whose
intent pinned the developer-host Prettier tasks and left this module out of scope.

### Evidence

On HAC `origin/main@bc9eec7d`, `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_markdown_gate.py`:

- Lines `15-16`: a `# why:` comment that says "the same unpinned spec as the lint-md and lint-docs tasks, so the gate
  and CI agree on the Prettier release", above `PRETTIER_COMMAND = ["npx", "prettier"]`. After `#690` those tasks run a
  pinned, already-installed Prettier, so the reason given is no longer true.
- `_prettier_command` (lines `78-82`) returns that bare `npx prettier` whenever `detect_pinned_prettier_version` finds
  no pin. In a target repository with no pin the resolver's Markdown gate therefore fetches whatever release `npx`
  resolves, over the network: the failure shape of `CF-0155` (`UNABLE_TO_VERIFY_LEAF_SIGNATURE` behind TLS inspection),
  and a formatter release that CI may not share.
- `MISSING_FORMATTER_HINT` still tells the reader that Markdown checks need "npx and a reachable Prettier".

### Proposed change

Route the no-pin case through the same resolver as the pinned case (`resolve_prettier_command`): use an installed
Prettier when there is one and fail closed with the missing-tool message when there is none, with no floating `npx`
fetch. Remove `PRETTIER_COMMAND` and its comment, and reword the hint.

### Expected gain and cost

- Gain: no code path in the engine can fetch an unpinned Prettier; one stale `# why:` comment removed.
- Cost: a small engine flow (`review_markdown_gate.py`, `tests/test_review_markdown_gate.py`).
- 2026-12-08T23:50:38Z: Slice drafted on HAC origin/main bc9eec7d: todo/intent-0846-hac-md-gate-no-floating-npx.json
  (touch set entrypoint/review_markdown_gate.py, tests/test_review_markdown_gate.py,
  tests/test_review_loop_plan_artifacts.py, tests/test_review_loop_execution_notes.py). Prototyped in a throwaway
  detached worktree: full unit suite 14251 passed; the only changed outcomes are in those three test modules (two
  load-related timeouts in test_review_environment_child_suite_contract.py also fail without the change), so the
  companions test_resolver_lint_parity.py and test_uv_lock.py are not added. Residue outside this slice:
  calibration_format.prettier_npx_command still returns npx --yes prettier@latest for an unpinned repository
  (calibration report formatting), a floating fetch that is not the bare npx prettier of acceptance item 1.
  launch_readiness exit 1 only on the solo whole-tree-ratchet flow hac-complexity-final-s5b (it holds the scan roots
  until it lands); exit 0 with --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing none, no violation,
  exit 1 on advisory companion proposals only; intent_coverage COVERED (todo/intent-coverage-0846.json). Pairwise
  disjoint from the other nine drafted HAC intents. Not launched.
- 2026-12-09T11:30:32Z: PR #704 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/704; head 2fcc624
  (approved at 15a05b3, later head after calibration); review: consensus APPROVED 3/3 (claude-agent / claude-opus-5-5);
  calibrated: plans/I-1796795949-hac-md-gate-no-floating-npx/P-1796796016-CLA-CO5.5_calibration.md on
  E-1796796268-CLA-CO5.5/calibrated; CI 18/18 pass; MERGEABLE/CLEAN at flow end; model claude-opus-5-5. Note: PR was
  merged by thomashan at 2026-12-09T11:29:26Z via merge queue (not by the flow).

## Acceptance

- No source file under `apps/sandbox-executor/src` builds a bare `npx prettier` command; a test asserts it for the
  Markdown gate with and without a repository pin.
- With no installed Prettier the gate fails closed with the missing-tool message and makes no network call.
- `uv run pytest` and `uv run task lint` pass in the target.

## Acceptance (slice 1: the Markdown gate never builds a floating npx Prettier)

- apps/sandbox-executor/src/sandbox_executor/entrypoint/review_markdown_gate.py builds no bare npx prettier command:
  PRETTIER_COMMAND and its comment are removed, and a test in apps/sandbox-executor/tests/test_review_markdown_gate.py
  asserts it for the Markdown gate with and without a repository pin.
- With no repository pin and no installed Prettier the gate fails closed with the missing-tool message, runs no command
  and makes no network call; with an installed Prettier it runs that binary.
- With a repository pin the gate invokes the same command as before this change.
- apps/sandbox-executor/tests/test_review_loop_plan_artifacts.py and
  apps/sandbox-executor/tests/test_review_loop_execution_notes.py no longer import PRETTIER_COMMAND and keep their
  assertions.
- uv run pytest and uv run task lint pass.

## Resolution

Delivered via [PR #704](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/704) and merged into `main`
(`a5a8fb32`):

- **Key Architectural Deliverables**: `review_markdown_gate` no longer builds a bare `npx prettier` command. The no-pin
  case routes through `resolve_prettier_command`, so the gate uses an installed Prettier or fails closed with the
  missing-tool message. `PRETTIER_COMMAND` and its stale `# why:` comment are removed, and the hint is reworded.
- **Verification & Tests**: `pr_readiness.py` READY on head `2fcc6240` (review APPROVED on `15a05b3`, 18 of 18 CI jobs
  SUCCESS). Post-merge `main_ci_check.py` reports MAIN GREEN on `a5a8fb32`.
- **Holon Flow Traversal**: all 5 stages completed. Intent, plan and execute ran in flow `hac-md-gate-no-floating-npx`
  (model `claude-opus-5-5`); the review consensus gate was APPROVED; Stage 5 calibration is
  `plans/I-1796795949-hac-md-gate-no-floating-npx/P-1796796016-CLA-CO5.5_calibration.md`.
