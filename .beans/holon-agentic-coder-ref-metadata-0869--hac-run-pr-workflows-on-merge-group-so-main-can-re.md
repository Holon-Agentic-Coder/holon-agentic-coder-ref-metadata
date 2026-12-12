---
# holon-agentic-coder-ref-metadata-0869
title: "HAC: run PR workflows on merge_group so main can require status checks"
status: completed
type: task
priority: high
tags:
  - ci
  - merge
  - guardrail
created_at: 2026-12-09T14:06:33Z
updated_at: 2026-12-10T01:02:21Z
---

## Notes

Split out of bean `0866` (maintainer-approved 2026-12-09: required status checks on `main`).

- Every merge into `main` of `Holon-Agentic-Coder/holon-agentic-coder` goes through the GitHub merge queue
  (`merge_queue` rule, `ALLGREEN`, 60 min check timeout; all of the last 10 merged PRs show `added_to_merge_queue`). No
  workflow on `origin/main` triggers on `merge_group`, and `actions/runs?event=merge_group` has `0` runs.
- A `required_status_checks` rule makes the queue wait for those checks on the `gh-readonly-queue/...` commit. With no
  `merge_group` trigger they never report, so every queue entry would fail after 60 minutes. That is why bean `0866`
  could not add the rule yet.
- Workflows to give `merge_group:` (types `checks_requested`) next to `pull_request`: `make.yml` (`macOS gate`,
  `build (*)`), `test-unit.yml` (`macOS gate`, `unit (*)`), `test-hygiene.yml`, `test-integration.yml`,
  `test-stress.yml`, `docker-build.yml`, `test-commit-trailers.yml`, `test-ledger-invariants.yml`,
  `test-no-harness-references.yml`, `test-self-doc-behavior.yml`.
- Jobs that read PR-only data (PR body, PR commit range, changed files against the PR base) must work on a `merge_group`
  event too: use `github.event.merge_group.base_sha` / `head_sha`, or pass as a no-op on that event. The `macOS gate`
  relevance diff must use the merge-group base so the macOS jobs still run or skip correctly.
- None of the workflows has a `paths` filter, so no required check can be skipped by path.

Change goes through `holon flow` (target repo workflow change). The intent must not name harness paths or bean ids.

- 2026-12-09T14:35:30Z: Intent drafted: todo/intent-0869-hac-workflows-run-on-merge-queue.json (slug
  hac-workflows-run-on-merge-queue, 13 files: 10 workflows, one-line updates to tests/test_ci_bookkeeping_wiring.py and
  tests/test_check_no_harness_references.py, new tests/test_workflow_merge_group.py). Prototype on HAC 2e34eba8: YAML
  parses, prettier 3.10.2 clean, lint pass, full suite 14714 passed 10 skipped 0 failed (first run caught
  test_resolver_lint_parity pinning 'run: make lint'; fix baked into the intent). intent-check Missing none;
  launch_readiness no overlap; coverage todo/intent-coverage-0869.json (ruleset step excluded). Workflows are not
  whole-tree ratchet paths: no solo run needed.
- 2026-12-09T16:10:32Z: PR #721 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/721), head
  055b8ee87aed369a8718f2e36764b0988f908df8; review approved 3/3 (0 critical/important/nit); calibrated
  (plans/I-1796827001-hac-workflows-run-on-merge-queue/P-1796827034-CLA-CO5.5_calibration.md, execution head
  64a7cb8b14a9); model claude-opus-5-5 via claude-agent; flow ended mergeable MERGEABLE/CLEAN, draft=false
- 2026-12-09T20:56:24Z: Post-merge 2026-12-09: PR #721 merged (workflows trigger on merge_group). Acceptance items 1 and
  2 need a merge-queue run observed green on a queue commit; no merge_group runs were listed at the time of this
  post-merge run. Bean 0866 owns the ruleset. Stays open.
- 2026-12-10T01:02:21Z: First merge-queue result (2026-12-10, HAC): PRs #734, #736, #737, #738, #739 merged through the
  queue, 0 ejected. Enqueue to merge: #734 9m31s (23:59:47Z to 00:09:18Z), #736 17m00s (23:59:55Z to 00:16:55Z), #737
  16m54s (00:00:01Z to 00:16:55Z), #738 30m18s (00:00:09Z to 00:30:27Z), #739 30m11s (00:00:16Z to 00:30:27Z). All 14
  required contexts reported success on every queue commit. Closed: acceptance met.

## Acceptance

- Every workflow listed above triggers on `merge_group` and passes on a merge-queue run (one merged PR shows the queue
  commit's runs green).
- The checks `macOS gate`, `build (ubuntu-latest)`, `unit (ubuntu-latest)`, `hygiene (ubuntu-latest)`,
  `integration (ubuntu-latest)`, `build`, `commit-trailers`, `ledger-invariants`, `scan`, `self-doc-behavior` report on
  `merge_group` commits.
- Then bean `0866` adds the ruleset with those check names.

## Resolution

Delivered via [PR #721](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/721) and merged into `main`
(2026-12-09T20:51:49Z; workflows trigger on `merge_group`).

- **Key deliverables**: the ten PR workflows (`make.yml`, `test-unit.yml`, `test-hygiene.yml`, `test-integration.yml`,
  `test-stress.yml`, `docker-build.yml`, `test-commit-trailers.yml`, `test-ledger-invariants.yml`,
  `test-no-harness-references.yml`, `test-self-doc-behavior.yml`) run on `merge_group`.
- **Verification**: first merge-queue sweep on 2026-12-10 (PRs #734, #736, #737, #738, #739, all merged, 0 ejected).
  Each queue commit ran the 14 required contexts in ruleset 29140381 and all reported success, including `macOS gate`,
  `build (ubuntu-latest)`, `unit (ubuntu-latest)`, `hygiene (ubuntu-latest)`, `integration (ubuntu-latest)`, `build`,
  `commit-trailers`, `ledger-invariants`, `scan` and `self-doc-behavior`.
- **Ruleset**: `main required status checks` (ruleset 29140381, bean 0866) is present with those names.
