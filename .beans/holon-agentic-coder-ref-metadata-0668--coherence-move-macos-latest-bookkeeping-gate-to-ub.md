---
# holon-agentic-coder-ref-metadata-0668
title: "Coherence: move macos-latest bookkeeping gate to ubuntu-latest gate job in make.yml and test-unit.yml"
status: completed
type: feature
priority: high
created_at: 2026-12-03T01:12:15Z
updated_at: 2026-12-04T03:13:52Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit)

- `holon-coherence/main` (`3a23cfade34a`, `COH #105`) `Run Make` (`46988249432`) failed at `2026-12-02T23:03:34Z`
  because `make (macos-latest)` was cancelled after `17m28s` queueing (`steps: []`, never started).
- In `holon-coherence`, `.github/workflows/make.yml` (`make (${{ matrix.os }})`) and `.github/workflows/test-unit.yml`
  (`os: [ubuntu-latest, macos-latest]`) still run `bookkeeping-gate` inside `runs-on: ${{ matrix.os }}`, forcing every
  bookkeeping-only commit (`chore(review)`, `chore(calibration)`) to queue on `macos-latest` before deciding to skip.
- `HAC #478` (`bb33b869c`, Bean `0403`) proved the `ubuntu-latest` `macOS gate` pattern (`needs: gate`, dynamic
  `runs-on` redirect to `ubuntu-latest` when `needs.gate.outputs.skip == 'true'` so required check names remain intact
  without claiming a `macos-latest` runner), cutting `chore(calibration)` Stage 5 CI span to `2.37 min` (`10s` per macOS
  leg).

### Proposed Change

1. Port the `HAC #478` `ubuntu-latest` `macOS gate` job pattern (`needs: gate`, `runs-on` redirect when
   `skip == 'true'`, gate marker step, and `ci_bookkeeping_chain.py` / wiring test updates) to `holon-coherence`
   `.github/workflows/make.yml`, `.github/workflows/test-unit.yml`, and `.github/workflows/README.md`.
2. Update `scripts/ci_bookkeeping_chain.py`, `scripts/ci_bookkeeping_gate.py`, and workflow wiring tests in
   `holon-coherence` to prove `macos-latest` runners are never requested on gate-skipped bookkeeping pushes while
   keeping required check names intact.

### Expected Gain & Cost

- Eliminates `macos-latest` runner queueing and `Run Make` / `Test - Unit` cancellations on Coherence bookkeeping pushes
  (avoiding `17–30+ min` delays).
- Cost: medium, scoped to Coherence workflows, CI gate scripts, and wiring/chain tests, delivered via Holon flow.

## Acceptance Criteria

- [x] `.github/workflows/make.yml` and `.github/workflows/test-unit.yml` in `holon-coherence` decide bookkeeping skip in
      an `ubuntu-latest` gate job (`needs: gate`) and redirect skipped `macos-latest` legs so `macos-latest` runners are
      never requested on gate-skipped pushes while keeping required status check names intact.
- [x] `scripts/ci_bookkeeping_chain.py` and workflow wiring tests verify job-level gate skips and pass under
      `uv run pytest` and `uv run task lint`.

## Resolution

- **Slot 8 backfill (`coh-macos-bookkeeping-gate`):** Queuing `holon flow` on `holon-coherence` with
  `todo/intent-0668-coh-macos-bookkeeping-gate.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0668.json`) moving the `macos-latest` bookkeeping gate into an `ubuntu-latest` `gate` job in
  `.github/workflows/make.yml` and `.github/workflows/test-unit.yml`, updating `.github/workflows/README.md`, and
  extending `tests/test_ci_bookkeeping_gate.py`.

Delivered via [PR #106](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/106) and merged into `main`
(`c0d7d04`):

- **Key Architectural Deliverables**: `.github/workflows/make.yml` and `.github/workflows/test-unit.yml` now decide
  bookkeeping skip in an `ubuntu-latest` gate job and redirect gate-skipped `macos-latest` legs (`macOS gate`) so macOS
  runners are not requested while required check names stay intact; `.github/workflows/README.md` documents it.
- **Verification & Tests**: `tests/test_ci_bookkeeping_gate.py` extended; readiness record: head `217b3489`, review
  `APPROVED`, calibrate=success, all 12 merge-time checks `SUCCESS` (incl. `macOS gate`, `make`/`unit` on both OSes).
- **Holon Flow Traversal**: all 5 stages completed (Intent -> Plan -> Execute -> Review Loop -> Calibration;
  `plans/I-1796345636-coh-macos-bookkeeping-gate/P-1796345658-ANA-G4N_calibration.md`).
- **Post-merge**: `holon-coherence` image rebuilt and CLI reinstalled; flow worktree, local and remote intent branches
  removed.
