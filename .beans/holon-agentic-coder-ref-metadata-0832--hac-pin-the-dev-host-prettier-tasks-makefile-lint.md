---
# holon-agentic-coder-ref-metadata-0832
title:
  "HAC: pin the dev-host Prettier tasks (Makefile lint-md and lint-yaml, pyproject lint-docs and format-docs,
  LINT_DOCS_PRETTIER) to the role-image and CI pin"
status: completed
type: bug
priority: high
tags:
  - hac
  - ci
  - resilience
created_at: 2026-12-08T12:37:02Z
updated_at: 2026-12-08T22:18:35Z
---

## Notes

Follow-up to bean `0817` ([PR #685](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/685), `3f7b22ee`).
Target: `holon-agentic-coder` (through the Holon flow only).

- **What `#685` pinned:** the role images (`apps/sandbox-executor/Dockerfile`) and the hygiene workflow
  (`.github/workflows/test-hygiene.yml`) install `prettier@3.10.2` globally, and `_resolve_prettier_cmd` trusts a `PATH`
  `prettier` that matches the pin.
- **What still floats (read from `main@4aa9dc52`):**
  - `Makefile:461` (`lint-yaml`), `Makefile:480` and `Makefile:482` (`lint-md`) run bare `npx prettier --check`;
  - `pyproject.toml:32` `lint-docs = 'npx prettier --check "**/*.md"'` and `pyproject.toml:35`
    `format-docs = 'npx prettier --write "**/*.md"'`;
  - `calibration_format.py:18` `LINT_DOCS_PRETTIER = ("npx", "--yes", "prettier")`, also used by
    `execution_notes_format.py:51`;
  - `tests/test_calibration_commit.py:632-641` `test_invocation_matches_lint_docs_task_and_ci_lint_md` asserts
    `calibration_spec == lint_docs_spec == ["npx", "prettier"]` and that the `Makefile` `lint-md` spec is the same bare
    text, so the pin cannot change in one place without this test; the error text asserted at line `668`
    (`npx prettier --check <report>`) and `formatting.py:144` carry the same bare form.
- **Effect:** on a dev host with no global `prettier@3.10.2`, `uv run task lint-docs`, `uv run task format-docs`,
  `make lint-md` and `make lint-yaml` fetch the registry's latest Prettier, so a host can format differently from CI and
  the role images, and the tasks fail under a TLS-intercepting proxy or with no network (the failure class of `0817`).
- **Measured in the rebuilt image** (`holon/agent-antigravity:latest`, `docker run --rm --network none`): bare
  `npx prettier --version` prints `3.10.2`, but `npx --yes prettier@3.10.2 --version` fails with
  `EAI_AGAIN registry.npmjs.org`. Writing the exact spec into the `npx` calls is therefore not an offline pin by itself;
  the fix must resolve the pinned binary (a repository-local install, or the resolver's pinned `PATH` lookup) or fail
  with a clear "install prettier@<pin>" message instead of floating.
- **Why it was left out of `#685`:** `test_calibration_commit.py` was held by the calibration tool-call flow (`0820`,
  now merged), so the file is free.
- **Scope hint:** `Makefile`, `pyproject.toml`, `calibration_format.py`, `execution_notes_format.py`, `formatting.py`,
  `tests/test_calibration_commit.py`, `tests/test_prettier_pin_consistency.py`; list files, never directories.
  `calibration_format.py` is a shared hotspot, so check it against live flows before launch.
- 2026-12-08T12:50:28Z: Readiness on HAC main@4aa9dc52 (throwaway detached worktree, removed): all five floating sites
  confirmed undelivered. Design: scripts/pinned_prettier.py (stdlib, bare python3 because the bookkeeping-only hygiene
  step has no uv) runs only an installed Prettier matching the pin via a new
  calibration_format.resolve_installed_prettier, never npx; Makefile and pyproject tasks call it; LINT_DOCS_PRETTIER is
  removed and execution_notes_format uses resolve_prettier_command; format errors print the resolved command as the
  reproduce hint. A prototype of the source changes passed lint-docs, make lint-md, make lint-yaml and uv run task lint;
  uv run task test failed only in six test files, all in scope (13952 passed); import under python3.12 measured;
  import-cycle, budget, shallow-wrapper ratchets not raised; no whole-tree ratchet path in scope. holon intent-check:
  none missing; launch_readiness exit 0 for 17 files (disjoint from PR #689 and the 0383 and 0819 sibling scopes).
  Acceptance item 4 (rebuilt image, network none) is excluded from the flow and stays a post-merge check. Left out:
  review_markdown_gate.py bare npx prettier and docs/review_consensus.md. Intent
  todo/intent-0832-hac-devhost-prettier-pin.json; launching flow hac-devhost-prettier-pin on
  antigravity-agent/gemini-4-neon.
- 2026-12-08T13:09:38Z: Flow hac-devhost-prettier-pin: Stage 1 and 2 done on antigravity/gemini-4-neon (plan
  P-1796734308-ANA-G4N, EV 72.65, Touch Set lists all 17 scope files). Stage 3 refused by the base CI gate after 804 s:
  main moved to e400dc51 (PR #689 merged, file-disjoint) and its Run Make job build (macos-latest) was cancelled by
  GitHub for macOS arm64 runner capacity ('not acquired by Runner of type hosted'), not a code failure. Re-ran the
  cancelled job (run 48064257060); resuming from the checkpoint once main is green, on claude-agent/claude-fable-5-2 per
  the coordinator's relayed maintainer runner switch (antigravity out of quota until 2026-12-13T10:28Z).
- 2026-12-08T13:36:39Z: Main CI green after the macOS job re-run; resumed from the checkpoint on
  claude-agent/claude-fable-5-2 (HOLON_TURN_STALL_SECONDS=600). Stage 3 completed on E-1796735776-CLA-CF5.2 with 17
  changed paths, no touch-set violation; Stage 4 review started.
- 2026-12-08T13:46:52Z: HAC PR #690 opened (head bb5662c2); CI green on the first head including hygiene (make lint
  through the pinned runner) and both macOS unit shards. Stage 4 iteration 1 full review running on claude-fable-5-2, no
  stall-budget error.
- 2026-12-08T14:47:20Z: Flow complete, all 5 stages: HAC PR #690 head ea551d1c, Stage 4 consensus APPROVED 3/3 at
  iteration 3 (iterations 1 and 2 raised nits only; the resolver applied them, including deleting
  test_invocation_matches_lint_docs_task_and_ci_lint_md as a weaker duplicate of test_prettier_pin_consistency.py, so
  that acceptance item is met by the consistency test rather than an updated test). Stage 5 calibration
  plans/I-1796734279-hac-devhost-prettier-pin/P-1796734308-ANA-G4N_calibration.md is in the PR diff (EV predicted 72.65,
  actual 72.69). CI 18/18 pass, MERGEABLE/CLEAN; diff has no docstrings or non-why comments. Awaiting maintainer merge.
  Post-merge: rebuild role images and run the printed reproduce hint with --network none (acceptance item 4). The
  executor also reworded the Makefile check-prerequisites npx advisory, which the intent had listed as out of scope;
  reviewers accepted it and test_makefile.py covers it.

## Acceptance

- The `Makefile` `lint-md` and `lint-yaml` targets, the `pyproject.toml` `lint-docs` and `format-docs` tasks and
  `LINT_DOCS_PRETTIER` all run the same exact Prettier version as the Dockerfile and `test-hygiene.yml` pin; none can
  fetch a floating latest.
- `test_invocation_matches_lint_docs_task_and_ci_lint_md` is updated to pin the new invocation, and
  `tests/test_prettier_pin_consistency.py` fails when any of the five places (Dockerfile, workflow, `Makefile`,
  `pyproject.toml`, `LINT_DOCS_PRETTIER`) names a different version.
- A hermetic test shows the dev-host tasks resolve the pinned Prettier with no registry access when it is installed, and
  report the missing pinned install plainly when it is not.
- Inside a rebuilt role image with `--network none`, the documented reproduce command printed by the format errors runs
  and reports `3.10.2`.
- `uv run pytest` and `uv run task lint` pass; no docstrings and no explanatory comments, only `# why:` where needed.

## Resolution

Delivered via [PR #690](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/690) and merged into `main`
(`0f83e58a`):

- **Key Architectural Deliverables**: the `Makefile` `lint-md` and `lint-yaml` targets, the `pyproject.toml` `lint-docs`
  and `format-docs` tasks and `LINT_DOCS_PRETTIER` run the same pinned Prettier (`3.10.2`) as the Dockerfile and
  `test-hygiene.yml`; `tests/test_prettier_pin_consistency.py` fails when any of the five places names a different
  version (it replaces `test_invocation_matches_lint_docs_task_and_ci_lint_md`, deleted in review as a weaker
  duplicate).
- **Verification & Tests**: `pr_readiness.py --record`: head `ea551d1c6d28a8fff1e5813f8326094be8c1dd64`, APPROVED on
  `e27203f7`, Stage 5 calibration present
  (`plans/I-1796734279-hac-devhost-prettier-pin/P-1796734308-ANA-G4N_calibration.md`), 18/18 merge-time checks SUCCESS,
  no outstanding gates. Acceptance item 4 checked post-merge on the role images rebuilt from `bc9eec7d`: in
  `holon/agent-claude:latest` and `holon/orchestrator:latest` run with `--network none` and a read-only export of
  `bc9eec7d` mounted, `calibration_format.prettier_reproduce_command` returns `/usr/local/bin/prettier`; that command
  with `--version` prints `3.10.2` and with `--check README.md` exits 0.
- **Holon Flow Traversal**: flow `hac-devhost-prettier-pin` completed all 5 stages (Stage 3 onwards on `claude-agent` /
  `claude-fable-5-2` after a checkpoint resume).
