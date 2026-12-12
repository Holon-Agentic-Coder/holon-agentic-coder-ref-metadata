---
# holon-agentic-coder-ref-metadata-0765
title: "combined_check reports origin/main red on a flaky Docker integration test teardown race"
status: completed
type: bug
priority: high
tags:
  - harness
  - combined-check
  - flaky
created_at: 2026-12-05T13:24:28Z
updated_at: 2026-12-05T13:35:02Z
---

## Notes

Bug seen 2026-12-05: `pr_readiness.py --repo Holon-Agentic-Coder/holon-agentic-coder 600 601 602` recorded `not-ready`
("origin/main itself is red", base `d2c8d6a5`) on
`apps/sandbox-executor/tests/test_review_workspace_integration.py::test_container_works_in_place_and_its_edits_survive_a_crash`,
while GitHub push-to-main CI on `d2c8d6a5` was green on all 9 workflows and the 13:16:19Z combined check of #600 + #601
on the same base was green (same test ran and passed).

- **Root cause (confirmed by repro):** the test body passes; the failure is in `TemporaryDirectory.__exit__`:
  `PermissionError: [Errno 13] Permission denied: '.../repo/.git/worktrees'` (also `hooks`, `modules`). On Docker
  Desktop for macOS the host-side read-only bind-mount points stay locked for under a second after `docker run --rm`
  returns; `shutil.rmtree` right away fails with EACCES/EPERM, the same call after a 1 s sleep succeeds. A standalone
  run on a detached worktree at `d2c8d6a5` failed 4/4 in that way. Linux CI never sees it. Target-side test fix is
  tracked separately (bean 0766).
- **Harness gap:** `combined_check.py` treats any non-zero suite exit as red and, when every prefix is red, reports
  `base_red` without rerunning the failed tests, so one timing-dependent Docker integration test blocks every batch and
  wrongly reports main red (contradicting main CI). It also keeps only the last 40 lines, which here were all `shutil`
  frames, hiding the failing assertion or phase.
- Not a duplicate of 0733 (flow role containers stuck Dead on removal) or 0759 (flake-rate measurement in the audit).

## Acceptance

- When the combined suites fail, `combined_check.py` reruns the failed node ids once (`--lf` or explicit ids) on the
  same tree; a pass on rerun records the batch as ready with a `flaky: [node ids]` note instead of red.
- A `base_red` verdict is cross-checked against the latest push-to-main CI conclusion for that SHA; a green main CI with
  a local-only failure is reported as `local-env-red` (not "origin/main itself is red").
- The kept output names the failing test and phase (pytest `-rfE` short summary plus the `E ` lines), not just the last
  40 raw lines.
- Tests cover a fail-then-pass rerun and the main-CI-green cross-check with recorded fixtures.

## Resolution

`combined_check.py` now reruns the failed pytest node ids once on the same tree (`run_suites` + `pytest_rerun_command`);
tests that pass on rerun make the suite green and are listed as `flaky` in the verdict line
(`; flaky (passed on rerun): ...`) and in a `flaky` field of the batch-readiness ledger row. Collection errors (no node
id) are red without a rerun. `cross_check_base_red` checks a `base_red` result against the push-to-main CI check-runs
for that SHA (`main_ci_check.commit_ci`); green CI plus a teardown/infra failure turns it into
`local-only failure ... (local-env-red)`. The kept output is the pytest short summary plus the `E ` lines (last 40 raw
lines only as a fallback). Tests in `tests/test_combined_check.py` and `tests/test_pr_readiness.py`; invariant
`batch-readiness-combined-check` lists them.
