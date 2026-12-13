---
# holon-agentic-coder-ref-metadata-0948
title:
  "Ecosystem audit: split GraphQL CI query in gh_ci_fetch.py so flake_rate and patch_to_verdict_latency_seconds measure
  on HAC and Coherence"
status: completed
type: bug
priority: high
tags:
  - audit
  - harness
  - verification
created_at: 2026-12-13T21:44:29Z
updated_at: 2026-12-13T21:56:34Z
---

## Notes

Found by the `2026-12-13T21:41:32Z` fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-13T21-41-32Z.md`, `todo/ecosystem-audit-report-2026-12-13T21-41-32Z.json`).

- **Evidence:** On the first live audit after bean `0759` landed `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py`
  and `gh_ci_verification.py`, both `holon-agentic-coder` (`b20be12b1`) and `holon-coherence` (`8ca090809`) reported
  `flake_rate=NOT_MEASURED` and `patch_to_verdict_seconds_median=NOT_MEASURED` with reason
  `NOT_MEASURED: gh exited 1: Resource limits for this query exceeded.`, while only the smaller harness repo succeeded
  (`flake_rate=0.0 (0/102)`, `patch_to_verdict_seconds_median=28.0s`).
- **Root cause:** `CI_QUERY` in `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py` queries
  `pullRequests(first: 30) { commits(last: 1) { checkSuites(first: 20) { checkRuns(first: 100) } } }` and
  `defaultBranchRef.target.history(first: 30) { checkSuites(first: 20) { checkRuns(first: 100) } }` in a single GraphQL
  request (`60 * 20 * 100 = 120,000` nested nodes), tripping GitHub's GraphQL resource limit on target repositories with
  dense CI suites/runs.
- **Proposed change:** Split `CI_QUERY` into smaller separate queries (`pullRequests` vs `defaultBranchRef` history, and
  smaller batch/suite page sizes with pagination or REST fallback if needed) so target repositories stay well below
  GitHub's GraphQL node/resource limit, keeping backward compatibility with existing `fetch_graphql_ci` callers and
  recorded fixtures.
- **Expected gain / cost:** Restores `flake_rate` and `patch_to_verdict_seconds_median` across `holon-agentic-coder` and
  `holon-coherence` so Aspect 7 Verification trends are continuously measured; single focused edit in
  `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py` + `tests/test_ecosystem_audit_ci_verification.py`.
- HAC home: `apps/sandbox-executor/src/sandbox_executor/audit/` (when `ecosystem_audit` is ported under bean `0887`).

## Acceptance

- [x] `gh_ci_fetch.fetch_graphql_ci` splits or bounds GraphQL queries so `ecosystem_audit.py` measures `flake_rate` and
      `patch_to_verdict_seconds_median` without `Resource limits for this query exceeded.` on `holon-agentic-coder` and
      `holon-coherence`.
- [x] Hermetic tests in `tests/test_ecosystem_audit_ci_verification.py` cover the split/bounded query shapes and merge
      them cleanly into `gh_ci_verification.measure_ci_verification` under `uv run pytest`.

## Resolution

- Split `CI_QUERY` in `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py` into paginated `PR_CI_QUERY` and
  `MAIN_HISTORY_CI_QUERY` (`DEFAULT_GRAPHQL_PAGE_SIZE=10`, `DEFAULT_CHECK_SUITES=20`, `DEFAULT_CHECK_RUNS=50`) with
  adaptive batch/limit backoff on GitHub GraphQL resource-limit errors, preserving `fetch_graphql_ci` compatibility.
- Verified live (read-only) via `gh_ci_verification.measure_ci_verification`: `Holon-Agentic-Coder/holon-agentic-coder`
  measured (`flake_rate=0.001`, `1/974`, `patch_to_verdict_seconds_median=84.0s`) and
  `Holon-Agentic-Coder/holon-coherence` measured (`flake_rate=0.0`, `0/588`, `patch_to_verdict_seconds_median=75.0s`)
  with zero resource-limit errors.
- Added hermetic split/pagination/resource-limit-backoff tests in `tests/test_ecosystem_audit_ci_verification.py`.
