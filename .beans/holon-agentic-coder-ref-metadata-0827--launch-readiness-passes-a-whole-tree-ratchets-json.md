---
# holon-agentic-coder-ref-metadata-0827
title: "launch_readiness passes a whole_tree_ratchets.json that Stage 3 admission cannot parse"
status: completed
type: bug
priority: high
tags:
  - harness
  - launch-readiness
created_at: 2026-12-08T11:00:48Z
updated_at: 2026-12-08T11:05:09Z
---

## Notes

Found launching bean `0823` on 2026-12-08. `.agents/scripts/launch_readiness.py` (lines 222-255) returns `None` ("no
ratchets") when `whole_tree_ratchets.json` exists but `scan_roots` or `ratchet_paths` is missing or not a list. The
coherence config has `ratchet_files` instead of `ratchet_paths` (bean `0826`), so `launch_readiness.py --intent` and the
wrapper's `preflight:overlap` both passed (exit 0), and the flow then spent Stage 1 and Stage 2 (2.3 min) before Stage 3
admission refused it because the engine could not parse the same file while flow `coh-scrub-four-secret-shapes` was in
flight. The readiness check must apply the engine's parsing rule and fail closed.

## Acceptance

- `launch_readiness.py` exits non-zero, naming the file and the bad field, when the target's `whole_tree_ratchets.json`
  exists but would be rejected by the engine's parser (invalid JSON, non-object, `scan_roots` or `ratchet_paths` missing
  or not a list of non-empty strings) and another open PR or `flow-*` worktree exists in that target.
- A hermetic test in `tests/test_launch_readiness.py` covers the `ratchet_files`-only config; `uv run pytest` passes.

## Resolution

`.agents/scripts/launch_readiness.py` now applies the engine parser's rule to `whole_tree_ratchets.json`: invalid JSON,
a non-object, or a `scan_roots` / `ratchet_paths` that is missing or not a list of non-empty strings raises
`RatchetConfigInvalid`. When another open PR or `flow-*` worktree exists in the target, the CLI exits 2 naming the file
and field, and `launch_refusal` (the flow wrapper's `preflight:overlap`) refuses the launch; with nothing in flight it
still passes, as Stage 3 admission does. Tests in `tests/test_launch_readiness.py` cover the `ratchet_files`-only config
and every rejected shape; two are registered under `launch-readiness-overlap` in `.agents/invariants.yml`. Run against
`apps/holon-coherence` it now exits 2 on `'ratchet_paths'` until bean `0826` lands.
