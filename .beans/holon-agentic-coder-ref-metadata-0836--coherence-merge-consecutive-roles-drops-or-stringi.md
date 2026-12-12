---
# holon-agentic-coder-ref-metadata-0836
title: "Coherence: merge_consecutive_roles drops or stringifies a dict content block"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - providers
created_at: 2026-12-08T12:43:17Z
updated_at: 2026-12-09T21:06:14Z
---

## Notes

Found while probing coherence `origin/main` `3d05016` (throwaway detached worktree) for bean `0831` (floor of
open-defect tasks in the held-out benchmark). Reproduced with a one-line probe:

`merge_consecutive_roles` (`src/holon_coherence/providers/_common.py`) loses a content block given as a single dict:
`[{"role": "user", "content": {"type": "text", "text": "a"}}, {"role": "user", "content": [{"type": "text", "text": "b"}]}]`
returns one message whose content is only the `b` block (`_to_content_blocks` returns `[]` for a dict), and `"a"`
followed by a dict content gives `"a\n\n{'type': 'text', 'text': 'b'}"` (a Python repr written into the prompt).
`extract_single_message_user_text` in the same module treats dict content as valid. `_common.py` sits at its 200-line
module budget, so the fix must not grow it.

Bean `0831` adds the held-out benchmark task `defect_merge_roles_drops_dict_content`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0831`) and log new defects first if it would drop
below it.

- 2026-12-09T18:38:14Z: Intent drafted: todo/intent-0836-coh-merge-keeps-dict-content.json (slug
  coh-merge-keeps-dict-content; 2 files: src/holon_coherence/providers/_common.py,
  tests/providers/test_merge_consecutive_roles.py). _common.py stays at 195 lines by collapsing the unreachable str arm
  of extract_single_message_user_text. Prototype on 95b68f27: full uv run pytest 2662 passed, task lint (budgets) and
  typecheck green; patch todo/prototype-coh-merge-keeps-dict-content.patch. Coverage todo/intent-coverage-0836.json. Do
  not merge before 0876 (held-out floor).
- 2026-12-09T19:16:22Z: PR #168 https://github.com/Holon-Agentic-Coder/holon-coherence/pull/168, head
  cce6f7571d22ab7ffa498e2b5d27e6c90f12aeba, approved (3/3 reviewers, critical 0 important 0 nit 0), calibrated
  (plans/I-1796841660-coh-merge-keeps-dict-content/P-1796841687-CLA-CO5.5_calibration.md), model claude-opus-5-5 on
  claude-agent, MERGEABLE/CLEAN

## Acceptance

- [x] Merging a dict content with a list or a string keeps both texts as content blocks, with no Python repr; a
      regression test covers both orders.
- [x] The matching held-out `defect_*` task passes, without editing the benchmark handler.
- [x] `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #168](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/168) and merged into `main`
(`31bdab1`). Acceptance ticked against the PR's own evidence: parametrized `test_merge_keeps_dict_content_as_block`
covers the four orders in `tests/providers/test_merge_consecutive_roles.py`; held-out
`defect_merge_roles_drops_dict_content` passes. Review consensus approved, calibrated on the PR head, CI green on the
final head.
