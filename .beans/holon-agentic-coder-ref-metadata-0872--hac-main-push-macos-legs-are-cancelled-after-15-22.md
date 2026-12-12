---
# holon-agentic-coder-ref-metadata-0872
title: "HAC main-push macOS legs are cancelled after 15-22 min with no runner and stay red until a hand rerun"
status: todo
type: bug
priority: normal
tags:
  - pipeline
  - ci
  - holon-agentic-coder
created_at: 2026-12-09T14:41:48Z
updated_at: 2026-12-10T15:35:00Z
---

## Notes

Found by the 2026-12-09T14:37:43Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md`). Target repository: `holon-agentic-coder`
(`.github/workflows/make.yml` and the main-push path), through the Holon flow.

### Evidence

- `Run Make` on `852bee08` (merge of `#715`, run `48318916832`): `build (macos-latest)` was created at `14:01:52Z`,
  never got a runner (`runner_name` empty, `0` steps) and ended `cancelled` at `14:16:53Z` (15 min). The run is
  `failure` and was not rerun.
- `Run Make` on `e66753a8` (merge of `#713`, run `48318976775`): attempt 1 (triggered by `github-merge-queue[bot]`)
  cancelled the macOS leg the same way `14:02:15Z-14:17:35Z`; the maintainer reran it (attempt 2), cancelled again
  `14:18:10Z-14:33:11Z`; attempt 3 got a runner at `14:33:43Z` and passed in 15 s. `main` showed a red `Run Make` for
  `~32 min` and needed two hand reruns.
- Same capacity cancel on a PR head: `#716` `unit (macos-latest, shard 1 of 2)` queued `13:19:00Z-13:41:26Z` (22 min)
  and was cancelled with no runner; Stage 5 then failed closed on it (bean `0843`).
- The Linux legs of the same runs passed in seconds, and every PR head these merges came from had already passed
  `build (macos-latest)`.

### Proposed change

1. A main-push job (or `workflow_run` follow-up) reruns, once, any job that ended `cancelled` with no runner and no
   step; a second capacity cancel is reported as capacity, not as a red `main`.
2. Decide with the maintainer whether the `build (macos-latest)` leg needs to run on main pushes at all once the merge
   queue runs the PR workflows (`0869`): the queue commit is the tested tree.
3. `preflight:base-ci` and the post-merge `main` check read a capacity-only red as pending, not failed.

### Expected gain and cost

- Gain: no hand reruns of `main` and no red `main` from runner capacity (`~32 min` in this window).
- Cost: one small workflow change and one classification change; the workflow part needs the maintainer's word.
- Related: `0829` (macOS queue under load), `0843`, `0813`, `0869`.
- 2026-12-09T16:08:36Z: No HAC intent drafted (2026-12-09 backfill): the engine part of item 2 already exists on HAC
  main e66753a8: base_ci_gate.py reruns a no-step capacity cancel once through base_ci_capacity.capacity_rerun_probe (PR
  #697) and logs a second cancel as 'capacity cancel, re-run once as run N, cancelled again' with verdict cancelled, not
  failed; base_ci_gate.py is at 348 of 350 lines. What remains is the main-push workflow rerun (needs the maintainer's
  word, and .github/workflows is held by HAC PR #721) and the harness post-merge main check.
- 2026-12-09T21:58:55Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md):
  recurred after the 20:47-20:54Z sweep. HAC main tip 024f1f52 is red: Test - Unit unit (macos-latest, shard 2 of 2) was
  cancelled with 0 steps and no runner twice (attempt 1 20:52:26-21:35:29Z, attempt 2 21:36:10-21:51:10Z). ba1733ec is
  red the same way. Coherence 31bdab10 Run Make make (macos-latest) was cancelled 20:54:30-21:21:18Z (Coherence main tip
  ec459ee green). The sweep pushed 18 HAC main commits in 7 min. Every one ran its full push pipeline to completion:
  about 108 workflow runs and 54 macOS jobs, none cancelled as superseded. A main-push concurrency group that cancels
  superseded main SHAs, or skipping push runs for trees the merge queue has already tested (now possible after
  #721/#166), would remove most of that load.
- 2026-12-10T00:34:13Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): main push runs
  re-test the exact SHA the merge queue just tested. Queue group head 94b05dce (pr-737 group) and a291d30 (pr-734 group)
  each got a full 7-workflow push run on main (00:09:20Z, 00:16:57Z), including macOS legs. Skipping push runs whose SHA
  has a green merge_group run removes 100% of post-merge main runs (2 of 2 in this window) in one turn.
- 2026-12-10T02:27:24Z: Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md): still
  duplicated. #740 and #741 merged from one merge-queue group (merge_group runs 01:33:03-01:41:31Z, all green); main
  push then re-ran all 7 workflows on c44abf491 at 01:41:53Z, the SHA the queue had just tested.
- 2026-12-10T04:12:24Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): the 7-PR queue
  run (#742 to #751, queued 03:40-03:41Z, merged 03:48-04:07Z in 6 groups) was followed by main-push CI re-running every
  workflow on 34c45b4d9, 5b7f8fcd5, 3a4fe4d0f, c42250fce and d6a458669. Each of those SHAs had just been tested green by
  its merge_group run. The push runs overlapped the later queue groups: the d6a458669 merge_group Unit leg ran
  03:49-04:07Z (17.5 min) and was the queue's longest leg. Large increment: skip main-push jobs for a SHA with a green
  merge_group run, which removes about 5 full CI sets per 7 merges.
- 2026-12-10T07:11:59Z: Audit 2026-12-10T07:06:42Z: preflight:base-ci median rose from 9.5 s to 125 s (11 launches,
  longest 664 s on hac-mypy-baseline-to-32 and 355 s on hac-shallow-w1-flow-exports): launches waited on main-push CI
  for SHAs that merge_group had already tested. Twelve HAC merges in two queue runs (04:24-05:18Z, 06:30-07:03Z) each
  started a full main-push CI set.
- 2026-12-10T15:35:00Z: Audit 2026-12-10T15:28:42Z: the push re-run of the queue-tested SHA a80064b (#776) held macOS
  legs in the runner queue for up to 46 min, and three flows halted on it in the engine gate at 12:24Z (bean 0928, about
  2.5 slot-hours). Skipping push runs for SHAs with a green merge_group suite would have removed the cause.

## Acceptance

- A main-push job cancelled with no runner is rerun once automatically, and the rerun is visible in the run's attempts.
- A capacity-only red on `main` is reported as capacity by `preflight:base-ci` and the post-merge check, not as a failed
  `main`.
- The maintainer's decision on the main-push macOS leg is recorded on this bean.

## Resolution
