---
# holon-agentic-coder-ref-metadata-0732
title: "post_merge_prune.py crashes with a traceback when --repo is not a git directory"
status: completed
type: bug
priority: normal
created_at: 2026-12-05T10:29:14Z
updated_at: 2026-12-05T10:35:56Z
---

## Notes

`uv run python .agents/scripts/post_merge_prune.py --repo holon-coherence --pr 118 --dry-run` (bare repo name instead of
`apps/holon-coherence`) died in `gh_repo_of` with an uncaught `subprocess.CalledProcessError` from
`git -C holon-coherence remote get-url origin`. A post-merge agent reading only the traceback could take it for a prune
failure.

## Acceptance

- A `--repo` that is not a git directory exits 2 with one line naming the path and the expected `apps/<repo>` form; a
  bare known repo name (`holon-coherence`, `holon-agentic-coder`) resolves to `apps/<repo>` or is rejected the same way.
- A test in `tests/test_post_merge_prune.py` covers it; `uv run pytest` green.

## Resolution

`post_merge_prune.py` resolves `--repo` before any git call: a git directory is used as given, a bare known name
(`holon-agentic-coder`, `holon-coherence`) resolves to `apps/<name>` when that is a git directory, and anything else
prints one line to stderr naming the path and the expected `apps/<repo>` form and exits 2 (no traceback). Three tests
added in `tests/test_post_merge_prune.py`; `--repo holon-coherence --pr 118 --dry-run` now runs clean.
