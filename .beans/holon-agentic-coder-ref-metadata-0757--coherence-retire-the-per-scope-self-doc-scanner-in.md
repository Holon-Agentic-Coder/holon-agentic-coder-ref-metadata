---
# holon-agentic-coder-ref-metadata-0757
title: "Coherence: retire the per-scope self-doc scanner in test_metrics_aggregation.py that forbids why comments"
status: todo
type: bug
priority: high
tags:
  - holon-coherence
  - self-explaining-code
  - tests
  - audit
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-05T12:39:28Z
---

## Notes

Self-improvement audit 2026-12-05T12:35:30Z (fifth merge, coherence #125-#129).

- **Evidence:** `tests/test_metrics_aggregation.py::test_metrics_and_ab_testing_files_are_self_documenting` (coherence
  `5b3e6ef`) keeps its own tokenize scanner over 13 metrics/ab_testing files with `ALLOWED_COMMENT_PREFIXES` that omit
  `# why: `, while the repo-wide `tests/test_repo_self_doc.py` allows it. The self-explaining invariant allows exactly
  `# why:` comments, so this test forbids what the invariant permits. In #129 (`coh-broad-except-ratchet`) a reviewer
  asked for a `# why:` reason on a kept broad except in `metrics/`; the resolver had to reject it citing this test,
  costing a second full review iteration (12:17:25Z-12:18:59Z) and leaving that boundary without its reason.
- Bean 0601 (one gate instead of per-slice scanner copies) is completed, but this copy survived it.
- **Proposed change:** delete the per-scope scanner and its classifier test; the repo-wide gate already covers these
  files. Then add the missing `# why:` reasons the reviewer asked for.
- **Gain:** removes a rule contradiction that costs review iterations and blocks reason comments (Aspect 5, Self-doc,
  9.0 -> 9.5 together with 0608). **Cost:** small test-only change.

## Acceptance

- `tests/test_metrics_aggregation.py` has no comment or docstring scanner of its own; the files it listed are covered by
  the single repo-wide self-doc gate, which allows `# why: ` comments.
- No other coherence test carries a comment allowlist that omits `# why: ` (a test asserts this).
- The kept broad except in `metrics/` from #129 carries a `# why:` reason.
- `uv run pytest` green.

## Resolution
