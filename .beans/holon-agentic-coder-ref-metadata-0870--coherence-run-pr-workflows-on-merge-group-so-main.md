---
# holon-agentic-coder-ref-metadata-0870
title: "Coherence: run PR workflows on merge_group so main can require status checks"
status: in-progress
type: task
priority: high
tags:
  - ci
  - merge
  - guardrail
created_at: 2026-12-09T14:06:35Z
updated_at: 2026-12-09T21:06:20Z
---

## Notes

Split out of bean `0866` (maintainer-approved 2026-12-09: required status checks on `main`).

- Every merge into `main` of `Holon-Agentic-Coder/holon-coherence` goes through the GitHub merge queue (`merge_queue`
  rule, `ALLGREEN`, 60 min check timeout; all of the last 10 merged PRs show `added_to_merge_queue`). No workflow on
  `origin/main` triggers on `merge_group`, and `actions/runs?event=merge_group` has `0` runs.
- A `required_status_checks` rule makes the queue wait for those checks on the `gh-readonly-queue/...` commit. With no
  `merge_group` trigger they never report, so every queue entry would fail after 60 minutes. That is why bean `0866`
  could not add the rule yet.
- Workflows to give `merge_group:` (types `checks_requested`) next to `pull_request`: `make.yml` (`macOS gate`,
  `make (*)`), `test-unit.yml` (`macOS gate`, `unit (*)`), `test-hygiene.yml`, `test-integration.yml`,
  `docker-build.yml`, `test-commit-trailers.yml`, `test-ledger-invariants.yml`, `test-no-harness-references.yml`.
- Jobs that read PR-only data (PR body, PR commit range, changed files against the PR base) must work on a `merge_group`
  event too: use `github.event.merge_group.base_sha` / `head_sha`, or pass as a no-op on that event. The `macOS gate`
  relevance diff must use the merge-group base so the macOS jobs still run or skip correctly.
- None of the workflows has a `paths` filter, so no required check can be skipped by path.

Change goes through `holon flow` (target repo workflow change). The intent must not name harness paths or bean ids.

- 2026-12-09T14:30:42Z: Intent drafted: todo/intent-0870-coh-workflows-run-on-merge-queue.json (slug
  coh-workflows-run-on-merge-queue, 9 files: 8 workflows + new tests/test_workflow_merge_group.py). Prototype on
  holon-coherence 95b68f27: YAML parses, prettier 3.10.2 clean, lint+typecheck pass, full suite 2676 passed 0 failed.
  intent-check Missing none; launch_readiness no overlap; coverage todo/intent-coverage-0870.json (ruleset step
  excluded). Workflows are not whole-tree ratchet paths: no solo run needed. Label actor shas stay PR-only (pinned by
  test_check_module_budget_label_actor).
- 2026-12-09T15:58:01Z: PR #166 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/166) head 1006ca8
  (execution head ce8d592): review loop consensus approved, calibrated (calibration report on ce8d592, stage 5 ok), CI
  green on 1006ca8 (12 checks pass), MERGEABLE/CLEAN, not draft, model claude-opus-5-5
- 2026-12-09T21:06:20Z: PR #166 merged as 4b312c1 (merge-queue workflows). As of 21:06Z no merge_group run exists on
  origin (gh run list --event merge_group is empty), so acceptance items 1-2 are not yet delivered; bean stays
  in-progress until a merge-queue run on a merged head is green.

## Acceptance

- Every workflow listed above triggers on `merge_group` and passes on a merge-queue run (one merged PR shows the queue
  commit's runs green).
- The checks `macOS gate`, `make (ubuntu-latest)`, `unit (ubuntu-latest)`, `hygiene (ubuntu-latest)`,
  `integration (ubuntu-latest)`, `docker-build`, `commit-trailers`, `ledger-invariants`, `no-harness-references` report
  on `merge_group` commits.
- Then bean `0866` adds the ruleset with those check names.

## Resolution
