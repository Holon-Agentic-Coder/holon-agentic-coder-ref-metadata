---
# holon-agentic-coder-ref-metadata-0757
title: "Coherence: retire the per-scope self-doc scanner in test_metrics_aggregation.py that forbids why comments"
status: completed
type: bug
priority: high
tags:
  - holon-coherence
  - self-explaining-code
  - tests
  - audit
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-05T14:50:45Z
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
- 2026-12-05T13:05:02Z: Flow coh-single-self-doc-gate (claude-agent/claude-opus-5-5): PR
  https://github.com/Holon-Agentic-Coder/holon-coherence/pull/133, 1 review iteration, consensus 3/3 APPROVED (0/0/0),
  calibrated (EV predicted -0.46, actual 0.04), 12/12 CI green, MERGEABLE/CLEAN; awaiting maintainer merge. Per-scope
  scanner removed from tests/test_metrics_aggregation.py; new detector in tests/test_repo_self_doc.py fails on any
  tests/ or scripts/ comment allowlist without '# why: '; read_offline_metrics except line carries its why reason.
  History check (0608 territory): no '# why:' line was ever deleted from metrics/ab_testing files; the 0153 slice
  (coherence #46, 5f7d6bb) deleted 9 plain comments, one a real reason: metrics_math.py 'Shortest genuine
  token-generation window ... cannot yield a credible tok/s value' (not restored). Open gap: tests/test_repo_self_doc.py
  itself rejects full-line '# why:' in Makefile/Dockerfile/shell and full-line YAML comments
  (ALLOWED_BUILD_DIRECTIVE_PREFIXES omits it); left unchanged as out of scope.

## Acceptance

- `tests/test_metrics_aggregation.py` has no comment or docstring scanner of its own; the files it listed are covered by
  the single repo-wide self-doc gate, which allows `# why: ` comments.
- No other coherence test carries a comment allowlist that omits `# why: ` (a test asserts this).
- The kept broad except in `metrics/` from #129 carries a `# why:` reason.
- `uv run pytest` green.

## Resolution

Delivered via [PR #133](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/133), merged into `main` as
`dcc149c` (2026-12-05T14:44:02Z):

- **Key Architectural Deliverables**: the per-scope tokenize scanner and `ALLOWED_COMMENT_PREFIXES` are gone from
  `tests/test_metrics_aggregation.py`; `tests/test_repo_self_doc.py` is the single gate and adds
  `test_no_comment_allowlist_outside_the_gate_omits_why` plus its detector test; `metrics/aggregation.py:146`
  (`except OFFLINE_METRICS_ERRORS`) carries its `# why:` reason.
- **Verification & Tests**: all four acceptance items checked on main `50f52d0`. Post-merge: push-to-main CI
  `MAIN GREEN` on sweep head `50f52d0d` (sweep #130 #131 #132 #133 #134 #136); `pr_readiness.py --record` merge-time CI
  all `SUCCESS`; holon-coherence image and CLI reinstalled from `50f52d0`. Out of scope, left open:
  `ALLOWED_BUILD_DIRECTIVE_PREFIXES` still rejects full-line `# why:` in build/shell/YAML files.
- **Holon Flow Traversal**: all 5 stages completed (review 3/3 APPROVED at iteration 1, calibrated).
