---
# holon-agentic-coder-ref-metadata-0788
title: "Enforce batch-readiness gate before recommending or running multi-PR merge sweeps"
status: completed
type: task
priority: high
tags:
  - harness
  - merge
created_at: 2026-12-06T23:37:38Z
updated_at: 2026-12-06T23:49:32Z
---

## Notes

Found by the 2026-12-06T23:29:16Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-06T23-29-16Z.md`).

### Evidence

- **HAC `#616`–`#620` sweep (`23:04:31Z–23:05:27Z`):** `.agents/ledger/batch-readiness.jsonl` row 14
  (`2026-12-06T22:42:28Z`) explicitly recorded `verdict: "not-ready"` (`"adding PR #617 turns the combined suites red"`,
  `test_children.py` `914L` vs `#616`'s `900L` ceiling) and row 15 (`22:50:36Z`) certified ONLY `#616 #618 #619 #620`
  (`BATCH READY`). Despite this, `#617` was merged into the sweep at `23:04:49Z`, immediately turning HAC `main`
  (`a2eae914..debd441f`) RED on `Test - Hygiene`, `Test - Stress`, and `Test - Unit` (critical repair Bean `0787`).
- **HAC `#621`, `#623`, `#624` sweep (`23:14:20Z–23:14:39Z`) and `COH #140`–`#142` sweep (`21:22:40Z`):** Both multi-PR
  sweeps merged without any covering `BATCH READY` row in `.agents/ledger/batch-readiness.jsonl`; `COH #141 + #142`
  turned Coherence `main` (`12617509`) RED.
- Bean `0774` only fixes `main_ci_check.py`'s _post-merge_ warning text; nothing _pre-merge_ verifies or formats the
  safe merge list against `.agents/ledger/batch-readiness.jsonl`.

### Proposed Change

1. Add a fail-closed `--verify-sweep <pr...>` mode (or `pr_readiness.py` subcommand / `batch_ledger.py` helper) that
   checks every PR in a proposed multi-PR merge list against `.agents/ledger/batch-readiness.jsonl` on current
   `origin/main` head SHAs.
2. Exit non-zero if any PR in the list lacks a covering `BATCH READY` row on current `origin/main` or appears in a
   `not-ready` row against current `origin/main` (like `#617`), and print a copy-pasteable maintainer merge list
   containing ONLY the `BATCH READY` subset while separating held PRs.
3. Require running the pre-merge sweep gate in `.agents/pr-merging.md` before presenting any multi-PR merge batch to the
   maintainer.

### Expected Gain & Cost

- Prevents merging PRs already flagged `not-ready` (`#617`) or unverified multi-PR sweeps (`#621/#623/#624`,
  `COH #140–#142`), avoiding `main`-red incidents and `11–30m` emergency repair flows.
- Cost: small harness script extension + unit tests in `tests/test_batch_ledger.py` / `tests/test_pr_readiness.py`.

## Acceptance

- `.agents/scripts/pr_readiness.py` (or a dedicated pre-merge helper) provides a sweep check that verifies every PR in a
  multi-PR merge list against `.agents/ledger/batch-readiness.jsonl` on current `origin/main` and exits non-zero when
  any PR is uncovered or flagged `not-ready`.
- The command prints the clean `BATCH READY` subset separately from held/excluded PRs so held PRs (`#617`) are never
  bundled into the maintainer merge list.
- `.agents/pr-merging.md` requires this check before presenting multi-PR merge batches, and unit tests in `tests/`
  replay both the `#616–#620` (`#617` `not-ready`) and `#621/#623/#624` (missing row) cases.

## Resolution

Delivered in harness:

- **Pre-merge sweep verification (`.agents/scripts/batch_ledger.py` &
  `.agents/scripts/pr_readiness.py --verify-sweep`):** Added `verify_sweep()` in `batch_ledger.py` and `--verify-sweep`
  in `pr_readiness.py` to check every PR in a proposed merge sweep against `.agents/ledger/batch-readiness.jsonl` on the
  current `origin/main` head SHA and exact PR head SHAs, exiting `1` (`SWEEP BLOCKED`) when any PR is uncovered,
  stale-head, or flagged `not-ready` and separating `Safe BATCH READY subset (merge only these)` from `Held / excluded`
  PRs (`SWEEP VERIFIED` exits `0` with exact `Merge list`).
- **Process rule (`.agents/pr-merging.md`):** Required `pr_readiness.py ... --verify-sweep` before recommending any
  multi-PR merge sweep.
- **Verification:** Replayed `#616–#620` (`#617` excluded on `not-ready` + `#616 #618 #619 #620` subset),
  `#621/#623/#624` uncovered/moved-base failure, and certified `#143 #146` pass in `tests/test_batch_ledger.py`
  (`uv run pytest tests/test_batch_ledger.py tests/test_pr_readiness.py tests/test_main_ci_check.py`:
  `38 passed in 0.46s`).
