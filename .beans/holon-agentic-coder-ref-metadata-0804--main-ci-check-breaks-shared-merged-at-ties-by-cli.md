---
# holon-agentic-coder-ref-metadata-0804
title: "main_ci_check breaks shared merged_at ties by CLI order instead of commit topology"
status: completed
type: bug
priority: high
tags:
  - harness
  - post-merge
  - ci
created_at: 2026-12-07T12:34:22Z
updated_at: 2026-12-07T12:43:29Z
---

## Notes

Found by the 2026-12-07T11:55:38Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T11-55-38Z.md`).

### Evidence

- **Shared `merged_at` 1-second timestamp tie (`HAC #658` vs `HAC #661`):**
  - `HAC #661` (`merge_commit_sha`: `791ef0185d32d83f0f92b58914928c651b1c26f4`, `committer.date`:
    `2026-12-07T11:31:45Z`, parent `1e6aa04ba8950ea5e5fae263ce578a9beb01e888`, **`0` check-runs**) and `HAC #658`
    (`merge_commit_sha`: `9d933e61d7c2298cf7ad49ad14361c5cb925e25f`, `committer.date`: `2026-12-07T11:31:58Z`, parent
    `791ef0185d32d83f0f92b58914928c651b1c26f4`, **`13/13` checks `success`**) both report
    `merged_at: "2026-12-07T11:32:04Z"`.
  - Similarly, `HAC #656` (`a38c8fa3f`) and `HAC #657` (`50b55496c`) share `merged_at: "2026-12-07T11:16:51Z"`.
- **CLI argument-order hang (`.agents/scripts/main_ci_check.py:69,76,112`):**
  - `merged_prs()` sorts solely by `key=lambda pr: pr.merged_at`. Because Python's `sorted` is stable,
    `--pr 658 --pr 661` preserved the CLI order and placed `#661` (`791ef0185`) last as `sweep[-1].sha`.
  - `verify_sweep()` polled `settled_ci(..., "791ef0185")`, where `classify([])` returns `PENDING` when a superseded
    same-second merge commit has `0` check runs, hanging for the full `900 s` timeout instead of checking `main` HEAD
    `9d933e61d` (`13/13` green).

### Proposed Change

1. In `.agents/scripts/main_ci_check.py`, order `merged_prs()` by commit topology / ancestry (parent-child chain or
   `repos/{repo}/commits/main` / `compare` order, with commit timestamp / PR number only as deterministic fallback) so
   the true `main` tip of the sweep is always `sweep[-1]` regardless of `--pr` argument order when `merged_at`
   timestamps collide.
2. When `settled_ci` sees `0` check runs on an intermediate superseded merge commit that is an ancestor of a newer
   commit on `main` (or after checking `sweep[-1]` on `main`), avoid hanging `900 s` on a commit GitHub skipped before
   registering checks.
3. Add hermetic unit tests in `tests/test_main_ci_check.py` replaying `--pr 658 --pr 661` with identical `merged_at` and
   `0` check runs on `791ef0185`.

### Expected Gain & Cost

- Eliminates `900 s` false `PENDING` hangs in `post-pr-merge` whenever two PRs merge within the same UTC second.
- Cost: small bounded update to `.agents/scripts/main_ci_check.py` and `tests/test_main_ci_check.py`.

## Acceptance

- `main_ci_check.py --pr 658 --pr 661` and `--pr 661 --pr 658` both resolve `9d933e61d` (`#658`) as `sweep[-1]` when
  `#658` descends from `#661` and shares `merged_at`, without polling `791ef0185` (`0` check runs) for `900 s`.
- `uv run pytest tests/test_main_ci_check.py` passes with hermetic regression coverage for shared-`merged_at` sweeps and
  superseded `0`-check-run intermediate commits.

## Resolution

- Fixed `.agents/scripts/main_ci_check.py`:
  - `merged_prs()` now orders same-`merged_at` tie groups topologically via `_commit_meta()`/`_order_tie_group()`
    (ancestors strictly precede descendants, with `(committer_date, pr.number)` as deterministic tie-breaker) so the
    true `main` tip is always `sweep[-1]` regardless of `--pr` argument order.
  - `verify_sweep()` skips `settled_ci` polling for superseded intermediate commits (`merged.sha != sweep[-1].sha`) that
    have `0` check runs (`not probe.has_runs`).
- Added hermetic regression tests in `tests/test_main_ci_check.py` covering shared-`merged_at` sweeps
  (`--pr 658 --pr 661` and `--pr 661 --pr 658`) and `0`-check-run intermediate commits
  (`uv run pytest tests/test_main_ci_check.py`: 15 passed).
