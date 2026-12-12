---
# holon-agentic-coder-ref-metadata-0889
title: "Harness Python has 158 docstrings and 142 prose comments against the self-explaining rule and no check"
status: completed
type: bug
priority: high
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:31:40Z
updated_at: 2026-12-10T01:17:24Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- Docstrings in source: 158 (18 module, 12 class, 128 function); prose comments: 142; `# why:` comments: 20. Tests add
  35 docstrings and 45 prose comments.
- The self-explaining hard rule in AGENTS.md covers code in any language, but no harness check enforces it: the harness
  CI (`.github/workflows/test-hygiene.yml`) runs Prettier, bean/ledger checks, ruff and pytest only. HAC enforces the
  same rule with `scripts/self_explaining_comments.py` and `scripts/check_self_doc_behavior.py` (its
  `Test - Self-Doc Behavior` workflow).
- Harness score for Aspect 5: 4.0 (HAC 9.8, Coherence 9.6).

### Port or patch

Patch the harness now. The cleanup is mechanical, and every script later ported into holon-agentic-coder must already be
clean to pass HAC's self-doc gate, so the work is not lost on port. HAC home of the check: HAC's
`scripts/self_explaining_comments.py` (the harness runs an equivalent check on `.agents/` and `tests/`, or calls the HAC
script from a pinned checkout).

### Size: large increments

One improvement, docstrings plus prose comments in harness Python, 300 (158 + 142, plus 80 in tests) to 0 in at most two
turns: turn 1 takes `.agents/scripts/` and `tests/` and lands the gate in warn-only mode (300 to under 100); turn 2
clears `.agents/skills/*/scripts/` and makes the gate fail closed (to 0). Fall back to smaller turns only if a turn
proves too hard.

## Acceptance

- [x] `.agents/**/*.py` and `tests/**/*.py` hold 0 docstrings and 0 prose comments; only `# why:` comments remain, each
      recording a reason the code cannot show.
- [x] A check runs in pre-commit and in `Test - Hygiene` and fails on any docstring or non-`# why:` prose comment in
      harness Python; a test under `tests/` covers a failing and a passing file.
- [x] The self-explaining entry in `.agents/invariants.yml` names the harness check.

## Resolution

Done in one turn (both planned turns at once), gate fail-closed from the start.

- Before: 193 docstrings and 187 prose comments in 103 harness Python files (`.agents/**/*.py`, `tests/**/*.py`), 21
  `# why:` comments. After: 0 docstrings, 0 prose comments, 44 `# why:` comments (comments that recorded a reason were
  rewritten as single-line `# why:` comments; multi-line `# why:` blocks folded to one line each).
- Names now carry meaning that lived in docstrings: `rotated_paths_oldest_first`, `_limit_is_over`, `scan_limit_lines`,
  `record_latest_reset`, `classify_window`, `_created_at_or_earliest`, `_header_safe_ascii`, `_active_child_position`,
  `_first_nested_dict_list`, `emit_redacted`.
- The seven scripts that used `description=__doc__` keep their `--help` text byte for byte through a `CLI_DESCRIPTION`
  constant.
- Gate: `.agents/scripts/check_self_explaining.py` (Python port of HAC's `scripts/self_explaining_comments.py`;
  docstrings, prose comments and unparsable files fail; `# why:`, `noqa`, `type:`, `pragma:`, `fmt:`, shebang and
  encoding lines pass). `staged_validation.py` runs it on staged harness Python blobs, so the pre-commit hook and
  `harness_commit.py` refuse a violation; `tests/test_check_self_explaining.py::test_harness_python_is_self_explaining`
  runs it over the whole tree in the `Test - Hygiene` pytest step (no workflow edit was needed).
- `.agents/invariants.yml` `self-explaining-code` names the script, hook, workflow and tests; it stays `partial` on bean
  0153 for the target repositories.
- Ruff format also settled four files that had drifted on `HEAD` (`main_ci_check.py`, `post_merge_prune.py`,
  `pr_readiness.py`, `ast_metrics.py`); formatting only.
