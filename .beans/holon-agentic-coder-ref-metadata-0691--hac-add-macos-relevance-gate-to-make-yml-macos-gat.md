---
# holon-agentic-coder-ref-metadata-0691
title: "HAC: add macos-relevance-gate to make.yml macOS gate so build (macos-latest) skips non-platform runs"
status: completed
type: task
priority: high
created_at: 2026-12-03T23:07:51Z
updated_at: 2026-12-04T02:39:53Z
---

## Problem

In `holon-agentic-coder`, `.github/workflows/make.yml` runs `build (macos-latest)` (`uname -m`, `make help`, `make`,
where `.DEFAULT_GOAL := help`) on every PR and push. Unlike `.github/workflows/test-unit.yml`, `make.yml`'s `macOS gate`
job (`gate`) only invokes `./.github/actions/bookkeeping-gate` and omits `./.github/actions/macos-relevance-gate` (or
any `Makefile`/workflow relevance check).

## Evidence (2026-12-03 fifth-merge audit, `#518`–`#548` wave at `063d0f67d`)

- **`PR #518` (`cd283d453`, `Merge remote-tracking branch 'origin/main'`):** `unit (macos-latest)` finished in `~31 min`
  (`17:42:46Z`), **but `build (macos-latest)` sat queued on GitHub `macos-latest` runners for `243.20 min`
  (`17:12Z -> 21:14:45Z`)** just to run `make help` for `13 s`.
- **`PR #520` (`d2d64fcb0`, `Merge remote-tracking branch 'origin/main'`):** `unit (macos-latest)` finished in `~53 min`
  (`18:30:28Z`), **but `build (macos-latest)` sat queued for `253.73 min` (`17:38Z -> 21:51:19Z`)** just to run
  `make help` for `10 s`.
- **`PR #535` (`333530873`, Stage 5 `chore(calibration)`):** After `ea0105626` cancelled, `test-unit.yml`'s `macOS gate`
  skipped `unit (macos-latest)` on `ubuntu-latest` in `13 s` (`20:28:12Z -> 20:28:25Z`), **while `make.yml`'s
  `build (macos-latest)` queued for `106 minutes` (`20:28Z -> 22:14:01Z`)** for a `13 s` run.

## Proposed Change

1. Update `.github/workflows/make.yml` `gate` (`macOS gate`) to also run `./.github/actions/macos-relevance-gate`
   (mirroring `.github/workflows/test-unit.yml`, or skipping `build (macos-latest)` whenever no `Makefile` / workflow /
   platform-sensitive input changed and `bookkeeping-gate` did not already decide).
2. Verify `build (macos-latest)` preserves its required check name on `ubuntu-latest` when
   `needs.gate.outputs.skip == 'true'`, and add/update any CI workflow contract test covering `make.yml`'s `macOS gate`.

## Acceptance Criteria

- [x] `.github/workflows/make.yml` `macOS gate` skips `build (macos-latest)` onto `ubuntu-latest` when neither
      bookkeeping rules nor `macos-relevance-gate` / `Makefile` inputs require a `macos-latest` runner.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (verified at `063d0f67dca877d5588ebf1766a39824c7f1c814`).
- Complementary to Bean `0689` (`ci_bookkeeping_chain` `walk_cancelled` fix), which fixes cancelled bookkeeping parents
  (`#535`) while this bean eliminates `243–254 min` `build (macos-latest)` runner-queue waits on non-Makefile PRs and
  `Merge origin/main` passes (`#518`, `#520`).

## Resolution

- **Merged (`hac-make-yml-macos-relevance`):**
  [PR #554](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/554) merged into `main` as
  `5b55d367a885713b55a14055093ff3cd96b133e1` after completing all 5 stages cleanly (`antigravity-agent` /
  `gemini-4-neon`), wiring `./.github/actions/macos-relevance-gate` into `.github/workflows/make.yml` `macOS gate` and
  updating `apps/sandbox-executor/tests/test_macos_relevance_wiring.py` while preserving `gate` permissions and
  `test_ci_bookkeeping_wiring.py`. Verified via `pr_readiness.py 554 --record` (`READY`, head
  `881e340fa8b933deba382e78a4bb20fa8a8c8302`, consensus `APPROVED` on `952ae7e6`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796339822-hac-make-yml-macos-relevance/P-1796339844-ANA-G4N_calibration.md`, Predicted EV `71.12` / Actual
  EV `80.16`, ΔEV `+9.04`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-make-yml-macos-relevance`, local/remote `I-1796339822-hac-make-yml-macos-relevance/*` branches, and state
  file pruned.
