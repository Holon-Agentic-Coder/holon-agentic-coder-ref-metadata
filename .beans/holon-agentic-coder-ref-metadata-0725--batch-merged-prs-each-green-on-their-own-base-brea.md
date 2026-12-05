---
# holon-agentic-coder-ref-metadata-0725
title: "Batch-merged PRs each green on their own base break main through path-keyed whole-tree guards"
status: completed
type: feature
priority: high
tags:
  - flow
  - pipeline
  - merge
  - stage-3
created_at: 2026-12-05T09:58:57Z
updated_at: 2026-12-05T10:11:36Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (pipeline / flow / architecture).

### Evidence

- 27 flow PRs (coherence #111..#116, HAC #568, #571, #577..#591, #593..#596) were created 2026-12-04T01:03Z..08:30Z and
  merged by the maintainer in one sweep 2026-12-05T09:53Z..10:00Z (median wait for the human merge 26.7 h). Every PR was
  green on its own base, and none was re-tested on the combined state.
- Result: both target `main` branches went red. Coherence (bean 0724): #111 moved a silent pass into a new file while
  #115 pinned a path-keyed allowance. HAC (bean 0727): #579 deleted `flow/lazy_exports_review.py` while #581 added a
  test importing it (`Test - Integration` red from `1808a58`).
- Coherence detail: #111 moved a silent pass into a new file; #115 added a whole-tree ratchet
  (`tests/test_broad_except_ratchet.py`) whose allowance is keyed by file path. Their touch sets were disjoint, so Stage
  3 admission saw no overlap; the coupling sits in a test that scans every file under `src/` and `scripts/`.
- The same shape exists for every path-keyed whole-tree guard: module budget overrides, the unittest allowlist
  (`tests/test_no_unittest_references.py`), complexity ratchets (`tests/test_function_complexity_ratchet.py`), broad
  except caps, self-doc checks. Splits and moves are frequent (5 split PRs in this window).

### Proposed change (pick the cheapest that closes the gap)

1. Admission: a plan that creates, moves or deletes a file under a guarded scan root overlaps any in-flight PR that
   edits a path-keyed whole-tree guard (and vice versa); the engine derives guard files from a small registry in the
   target repository.
2. Pre-merge combined check: before the maintainer's merge sweep, a harness step (or a merge-train workflow) runs the
   unit suite on `origin/main` plus all ready PRs merged in order and reports the first PR whose addition turns it red,
   so it is fixed before the sweep instead of after.
3. Guards key their allowances by symbol (module plus function) rather than path where possible, so a move carries the
   allowance with it.

### Expected gain and cost

- Gain: no red `main` after a batch merge; avoids a fix flow (about 15 to 30 min) and blocked launches per incident.
- Cost: option 2 is one CI job per sweep (about 6 min); option 1 is an engine change in Stage 3 admission.

## Resolution

Implemented option 2 (pre-merge combined check) in the harness readiness path.

- New `.agents/scripts/combined_check.py`: fetches `origin/main` and every ready PR head (fails closed if a head moved
  since its readiness line), builds the combined state in a scratch worktree with `git merge-tree` / `commit-tree` (no
  hooks, no merge state, removed afterwards), runs the target's registered unit and integration suites, and on red
  bisects over the batch order to name the first PR whose addition turns it red (or reports `origin/main itself is red`
  or the PR that does not merge).
- `.agents/scripts/pr_readiness.py` takes several PRs: two or more form a batch (or `--combined` for one), and the last
  line is `BATCH READY:` only when every PR passes its own gates and the combined check is green; any error is
  `batch not ready` with exit 1.
- `.agents/pr-merging.md` requires the batch form before reporting two or more ready PRs on one target and before any
  merge sweep. Registry entry `batch-readiness-combined-check` in `.agents/invariants.yml`.
- Tests: `tests/test_combined_check.py` (real git repos: two PRs green alone, red together, second named; red base;
  conflict; moved head; cleanup; bisect) and five batch tests in `tests/test_pr_readiness.py`, failing before, passing
  after.
- Options 1 (Stage 3 admission on guard files) and 3 (symbol-keyed allowances) are target-repository engine changes and
  are not part of this harness fix.
