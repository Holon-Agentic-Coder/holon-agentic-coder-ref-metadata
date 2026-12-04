---
# holon-agentic-coder-ref-metadata-0701
title: "intent-check misses comment-guard test companions when an intent adds YAML/workflow comments"
status: todo
type: task
priority: normal
created_at: 2026-12-04T03:47:00Z
updated_at: 2026-12-04T03:47:00Z
---

## Notes

Seen on holon-coherence PR #108 (bean 0669): the intent added `# why: vN` comments to workflow `uses:` pins, and Stage 2
halted because `tests/test_repo_self_doc.py` (rejects inline YAML comments) was not in scope. `holon intent-check` did
not propose it as a companion. Coordinator rule CF-0106.

## Acceptance

- `holon intent-check` proposes the target's comment/self-doc guard tests as companions when the intent scope includes
  YAML, workflow or script files whose comments it changes.
- A pytest covers the holon-coherence `tests/test_repo_self_doc.py` case.

## Resolution
