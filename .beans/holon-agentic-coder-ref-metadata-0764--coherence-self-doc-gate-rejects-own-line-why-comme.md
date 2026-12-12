---
# holon-agentic-coder-ref-metadata-0764
title:
  "Coherence self-doc gate rejects own-line '# why:' comments in Makefiles, Dockerfiles, shell scripts and GitHub YAML"
status: completed
type: bug
priority: normal
tags:
  - holon-coherence
  - self-doc
created_at: 2026-12-05T13:05:57Z
updated_at: 2026-12-05T15:17:05Z
---

## Notes

Found during the 0757 flow (coherence PR #133). The self-explaining-code invariant allows a `# why:` comment everywhere,
but the repo-wide gate `tests/test_repo_self_doc.py` accepts it only in Python and at the end of a GitHub YAML line.
Verified on holon-coherence `origin/main` 5b3e6ef in a throwaway worktree:

- `tests/test_repo_self_doc.py:51` `ALLOWED_BUILD_DIRECTIVE_PREFIXES` has no `"# why: "`; `:61` adds it only to
  `ALLOWED_YAML_INLINE_COMMENT_PREFIXES`.
- `:135-138` `_is_allowed_build_directive` checks only the build prefixes; it gates own-line comments for Makefiles,
  Dockerfiles, `.mk`, `.sh` and `docker-bake.hcl` (`_find_build_comment_violations`, `:141-147`) and for GitHub
  workflow/action YAML (`_find_yaml_comment_violations`, `:184-187`).
- `:272` and `:279` pin the bug: the classifier test counts an own-line `# why: v7` in `yaml_bad` as one of its 5
  expected violations.
- Calling the classifiers directly: an own-line `# why: reason` returns a `disallowed comment` violation for `Makefile`,
  `Dockerfile`, `a.sh` and `wf.yml`; `on: push # why: reason` in YAML returns none.

Fix: allow `"# why: "` in the own-line path for build/shell files and GitHub YAML (including own-line comments inside
YAML block scalars), keeping every other comment rejected; move the `# why: v7` line out of `yaml_bad`.

- 2026-12-05T13:07:58Z: Verified on coherence origin/main 5b3e6ef: test_repo_self_doc.py:51/135-138 omit '# why: ' for
  own-line build, shell and GitHub YAML comments; :272/:279 assert own-line '# why: v7' as a violation.
- 2026-12-05T14:45:22Z: in-progress: holon flow coh-own-line-why-build-yaml launched (claude-agent/opus); bug
  re-verified on coherence origin/main 50f52d0 (lines 51/61/135-138/184-187, yaml_bad '# why: v7' asserted as
  violation); no overlap with open PR #135 or local coh flow worktrees
- 2026-12-05T15:13:28Z: flow coh-own-line-why-build-yaml done: PR
  https://github.com/Holon-Agentic-Coder/holon-coherence/pull/138, consensus 3/3 APPROVED (0/0/0) in 1 review iteration,
  calibrated (EV predicted -0.28, actual -0.01), 12/12 CI green, MERGEABLE/CLEAN; awaiting maintainer merge. Only
  tests/test_repo_self_doc.py changed (ALLOWED_OWN_LINE_COMMENT_PREFIXES, _is_allowed_own_line_comment, per-file-type
  tests). First launch refused on stale runner image (CF ledger).

## Acceptance

- [x] An own-line `# why: <reason>` is accepted in Makefiles (incl. `.mk`), Dockerfiles, shell scripts and
      `docker-bake.hcl`.
- [x] An own-line `# why: <reason>` is accepted in `.github/workflows` and `.github/actions` YAML, as well as at the end
      of a line.
- [x] Every other comment stays rejected in those file types, including `# whyx`, `# why:` with no space and plain
      explanatory comments.
- [x] A classifier test per file type (Makefile, Dockerfile, shell script, GitHub YAML) asserts an own-line `# why:`
      passes and a plain own-line comment fails.
- [x] `uv run pytest tests/test_repo_self_doc.py` passes on the fix branch.

## Resolution

Delivered via [PR #138](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/138) and merged into `main`
(`62c5c14`, 2026-12-05T15:13:06Z):

- **Key Architectural Deliverables**: `tests/test_repo_self_doc.py` gains `ALLOWED_OWN_LINE_COMMENT_PREFIXES` (build
  directive prefixes plus `"# why: "`); `_is_allowed_build_directive` renamed to `_is_allowed_own_line_comment` and used
  by both the build/shell/bake own-line check and the GitHub YAML own-line branch (including block scalars). The `#!`
  line-1 rule, directive prefixes and inline YAML rule are unchanged; the own-line `# why: v7` sample left `yaml_bad` (5
  to 4 violations).
- **Verification & Tests**: new `test_own_line_why_in_makefile` (incl. `.mk`), `_in_dockerfile`, `_in_shell_script`
  (incl. `docker-bake.hcl`, `// why:` still rejected), `_in_github_yaml` (workflows, actions, block scalar) and
  `test_own_line_why_prefix_stays_strict` (`# whyx`, `# why:x`, bare `# why:` rejected). pr_readiness --record: READY,
  head `1e4d1709`, consensus/calibration/pipeline ok, 12/12 CI green. Main CI on `62c5c14` (includes #137 + #138): MAIN
  GREEN. No batch readiness was recorded for the #137 + #138 sweep (#137 merged a minute earlier).
- **Holon Flow Traversal**: flow coh-own-line-why-build-yaml completed all 5 stages (consensus 3/3 APPROVED in 1
  iteration; calibrated EV predicted -0.28, actual -0.01).
