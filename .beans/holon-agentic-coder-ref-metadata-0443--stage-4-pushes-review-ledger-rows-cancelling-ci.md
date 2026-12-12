---
# holon-agentic-coder-ref-metadata-0443
title: "Stage 4 pushes review ledger rows seconds after resolver or conflict merge, cancelling CI"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - ci
  - performance
  - holon-agentic-coder
created_at: 2026-11-25T03:08:00Z
updated_at: 2026-12-07T02:21:18Z
---

## Problem

In Stage 4 (`sandbox_executor/flow/review/loop.py` and `ledger_commit.py`), whenever the resolver container pushes a fix
or `conflict_gate.py` pushes a `Merge main` commit, the engine immediately runs `_commit_pending_ledger_rows` (`9–12 s`
later) and pushes `chore(review): record review ledger rows` as a separate GitHub push. Because GitHub Actions cancels
in-progress runs per PR branch, that follow-up push immediately cancels the 5 CI workflows triggered on the code/merge
head, wastes `Docker Build` runner time (`96–126 s`), and defeats `ci_bookkeeping_gate` (`PR #272`), forcing the
ledger-row commit itself to run the full `6–9 min` CI suite because the cancelled parent head never passed CI.

## Evidence (2026-11-25T00:28Z–02:54Z fifth-merge audit)

All `5` cancelled CI heads across `holon-agentic-coder` PRs in the window were caused by this `9–12 s` double-push race:

- **`PR #305` (`git-refs-self-doc`):** `01:40:54Z` `4ea64923` (`fix(review)`) pushed $\rightarrow$ `01:41:03Z` (`+9 s`)
  `10da1c03` (`chore(review): record review ledger rows (iteration 1)`) pushed; all `5` cancellable workflows on
  `4ea64923` cancelled (`8–9 s`, `Docker Build` wasted `96 s`), forcing `10da1c03` to run full CI (`Unit: 438 s`,
  `Stress: 290 s`).
- **`PR #306` (`github-pr-merge-self-doc`):**
  - `02:07:06Z` `1a49bac5` (`fix(review)`) pushed $\rightarrow$ `02:07:15Z` (`+9 s`) `4b7c7498` (`chore(review)`)
    pushed; `5` workflows on `1a49bac5` cancelled (`9–15 s`), forcing full CI on `4b7c7498` (`Unit: 441 s`,
    `Stress: 430 s`).
  - `02:15:13Z` `4ba9ecf7` (`Merge main`) pushed $\rightarrow$ `02:15:25Z` (`+12 s`) `69fae7f4` (`chore(review)`)
    pushed; `5` workflows on `4ba9ecf7` cancelled (`13–51 s`, `Docker Build` wasted `104 s`), forcing Stage 5
    `merged_head_ci` to wait `456 s` (`7.6 min`) on `69fae7f4`.
- **`PR #296` (`split-cli-init-modules`):**
  - `00:27:55Z` `b646d346` (`fix(review)`) pushed $\rightarrow$ `ac5d3c5e` (`chore(review)`) cancelled `b646d346`
    (`8–9 s`) and ran full CI (`397 s`).
  - `00:35:45Z` `59d41deb` (`Merge main`) pushed $\rightarrow$ `00:35:57Z` (`+12 s`) `c2f861c4` (`chore(review)`)
    pushed; `5` workflows on `59d41deb` cancelled (`17–51 s`, `Docker Build` wasted `126 s`), forcing Stage 5
    `merged_head_ci` to wait `475 s` (`7.9 min`) on `c2f861c4`.

Code locations: `apps/holon-agentic-coder/main/apps/sandbox-executor/src/sandbox_executor/flow/review/loop.py:329,857`,
`conflict_gate.py:112,182`, and `ledger_commit.py:135-155`.

## Proposed change

1. Eliminate the `9–12 s` double push:
   - Have the host (not the resolver container, or deferring the container's push to the host) push once after the host
     appends and commits iteration ledger rows on top of the resolver's commit, OR fold pending Stage 4 ledger rows into
     the resolver/conflict-gate push before pushing to `origin`.
   - At `conflict_gate` / `loop.py:857` (Stage 4 exit before Stage 5), avoid pushing a bare `chore(review)` commit
     `12 s` after `Merge main` when Stage 5 is entering immediately (or push `Merge main` + final Stage 4 ledger rows
     together in one push).
2. Add a hermetic Stage 4 test asserting that a resolver fix + iteration ledger rows (and conflict-gate merge + exit
   ledger rows) result in a single `push_commit` call, not two sequential pushes.

## Expected gain

Eliminates `100%` of self-inflicted Stage 4 CI cancellations (`5` cancelled heads / `~500 s` of wasted `Docker Build`
runs in 2.4 h) and avoids invalidating `ci_bookkeeping_gate` on follow-up ledger commits.

## Cost

Medium: push batching in `flow/review/loop.py`, `ledger_commit.py`, `conflict_gate.py`, and resolver handoff, delivered
via the Holon flow.

## Notes

- Target repo change through the Holon flow (`holon-agentic-coder`).
- Related: Bean `0383` (Stage 4/5 inline commits & one push per step), Bean `0394` (Rec. 6), Bean `0403`
  (`ci_bookkeeping_gate`).

Audit 2026-12-04T05:24:59Z: cancelled runs rose to **89/420 = 21.2%** across the 8 HAC PRs (#569 10, #570 27, #572 13,
#573 23, #574 10, #576 5; 42 heads), up from 8.0%. #573 (batched Stage 4/5 pushes) and #570 (missing-run walk) merged
last in this wave, so their effect is measured by the next audit.

- 2026-12-06T21:18:41Z: Fifth-merge audit 2026-12-06: Slice 2 (resolver fix(review) -> chore(review) push batching)
  remains unlanded and caused 26 self-inflicted Stage 4 cancellations: HAC #611 e331ccc5 -> beccaa89 (+66s, 9 cancelled)
  and HAC #609 e1cbea08 -> 8ab881b9 (8 cancelled) + fb128bf9 -> d5a7105c (9 cancelled).
- 2026-12-06T21:38:05Z: Launched slice 2 flow hac-stage4-resolver-push-batch (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T23:10:04Z: PR #622 (hac-stage4-resolver-push-batch) halted at Stage 4 iter 1 (31.1m) on omitted
  flow/target_sync_result.py, flow/target_sync_merge.py (sync_review_head -> sync_with_target unconditionally calls
  push_commit), and flow/review/loop.py (per-loop state reset); logged CF-0146 and launched v2 re-cut
  (hac-s4-resolver-push-batch-v2, 11 files) with --supersedes 622 on antigravity-agent/gemini-4-neon.
- 2026-12-07T00:21:52Z: Launched v2 re-cut flow hac-s4-resolver-push-batch-v2 (antigravity-agent/gemini-4-neon,
  --supersedes 622, HOLON_TURN_STALL_SECONDS=600) off green HAC main ef28e340; launch_readiness (--skip-pr 622),
  intent-check, and intent_coverage green.

## Audit evidence, 2026-11-25T04:02Z (self-improvement audit, fifth merge)

- **`PR #308` (`workspace-survival-job-parallel`):** `3/3` code/merge pushes in `02:54Z–03:54:45Z` were cancelled
  `9–16 s` later by follow-up `chore(review): record review ledger rows` pushes (`16` cancelled workflow runs in window;
  `317 s` of `Docker Build` wasted), defeating `ci_bookkeeping_gate` on all `3` ledger commits:
  - `03:16:12Z` `0b986f9b` (`fix(review)`) $\rightarrow$ `03:16:25Z` (`+13 s`) `8f533e24` (`chore(review)`); `5`
    workflows cancelled (`9–23 s`, `Docker Build` `98 s`), forcing full CI on `8f533e24` (`Unit`: `542 s`, `Stress`:
    `396 s`).
  - Conflict gate **triple push in `20 s`**: `03:26:07Z` `5cb52b05` (`before conflict merge`) $\rightarrow$ `03:26:16Z`
    (`+9 s`) `b14bd3dd` (`sync: merge target origin/main`) $\rightarrow$ `03:26:27Z` (`+11 s`) `24d23329`
    (`chore(review)`); `5` workflows on `b14bd3dd` cancelled (`14–28 s`, `Docker Build` `111 s`), forcing
    `merged_head_ci` to wait `8.75 min` (`525 s`) on `24d23329`.
  - `03:51:41Z` `11721091` (`fix(review)`) $\rightarrow$ `03:51:57Z` (`+16 s`) `a27a4ce4` (`chore(review)`); `5`
    workflows cancelled (`10–24 s`, `Docker Build` `108 s`). (`2b840055` `Test - Unit` was also cancelled at `371 s`
    when `0b986f9b` arrived.)

## Audit evidence, 2026-11-25T05:07Z (self-improvement audit, fifth merge #290–#294)

- **`PR #308` (`workspace-survival-job-parallel`) hit two quadruple-push bursts in Stage 4:**
  - `04:01:29Z..04:02:08Z` (`39 s`): `60964f80` $\rightarrow$ `03b6dbe7` $\rightarrow$ `b95c09b7` $\rightarrow$
    `3357edd2` (Round 1 Iter 2 ledger + nested Stage 5 rerun + consensus withdrawal; cancelled CI on `03b6dbe7` and
    `b95c09b7`).
  - `05:00:49Z..05:01:19Z` (`30 s`): `54321e50` $\rightarrow$ `aab5fe10` $\rightarrow$ `bd581a65` $\rightarrow$
    `37ecf4f7` (Round 2 Iter 2 resolver + ledger + target-sync `main` merge + ledger; cancelled CI on `bd581a65`;
    earlier `3595c1f1` at `04:48:55Z` was also cancelled by follow-up `31fdc482`).
  - Overall in-window `hac` CI (`03:54:45Z..05:05:00Z`): `15/17` (`88.2%`) PR heads were churn (`8` bookkeeping, `7`
    `main`-merge), contributing to `23` cancelled workflow runs (`#290–#294` full lifetime: `43/47` = `91.5%` churn
    heads, `29` bookkeeping + `14` `main`-merge across `459` check-runs).
- **`thomashan/dev-env#42` (`tmux-focus-events-on`):** Stage 5 `ef1fbd76` push (`04:31:59Z`) cancelled `b1dc27bb`'s
  running `Unit Tests` and `Ubuntu Converge E2E` (`2/3` = `66.7%` of `#42` CI heads were bookkeeping churn).

## Audit evidence, 2026-11-25T05:41Z (self-improvement audit, fifth merge #295–#299)

- **`PR #308` hit a third Stage 4 quadruple-push burst in `29 s` (`05:16:12Z..05:16:41Z`):** `ebb688d6` (`fix(review)`,
  doc-only) $\rightarrow$ `69c4188f` (`before target sync`) $\rightarrow$ `8857f506` (`sync: merge target origin/main`)
  $\rightarrow$ `c960579d` (`chore(review)`); cancelled `5` workflows on `8857f506` (`7–12 s`, while `Docker Build`
  `45552461815` still ran `108 s`), forcing `c960579d` to run full `7.57 min` CI.
- Across `#295–#299` full PR lifetimes, `5` code/merge heads (`cb34f2eb`, `01418f78`, `b646d346`, `59d41deb` on `#296`;
  `68f4f9a6` on `#297`) were similarly cancelled by immediate follow-up `chore(review)` ledger commits.

## Audit evidence, 2026-11-25T06:05Z (self-improvement audit, fifth merge #300–#304)

- **`PR #309` (`0438`) reproduced the exact `29 s` quadruple-push Stage 4 pattern (`05:46:52Z..05:47:21Z`):** resolver
  pushed `89eae143` (`fix(review)` formatting `P-1795584464-CLA-CO5.5.md`) $\rightarrow$ `88adfe30`
  (`chore(review): ... before target sync` at `05:47:06Z`) $\rightarrow$ `26eca98f` (`sync: merge target main` at
  `05:47:20Z`) $\rightarrow$ `4ded0b14` (`chore(review) iteration 1` at `05:47:21Z`). That burst immediately **cancelled
  5 workflows on `26eca98f` at `05:47:32Z` (`7 s`)**, let `Docker Build` (`45555994086`) burn **`148 s`**
  (`05:47:25Z..05:49:53Z`) for nothing, and forced `4ded0b14` to run full **`9.95 min` CI** (`05:47:30Z..05:57:27Z`).

## Audit evidence, 2026-11-26T03:50Z (fifth-merge audit)

- Across `48` distinct `holon-agentic-coder` SHAs in `2026-11-25T22:49:00Z..2026-11-26T03:50:09Z`, **`26` SHAs
  (`54.2%`)** were cancelled mid-CI (`24` of them `fix(review)` or `chore(calibration)` heads immediately superseded
  `10–20 s` later by `chore(review)` / calibration ledger commits on `#308`, `#310`–`#314`).
- Combined with `0450`, cancelling the resolver CI head forced Stage 4 to fall back to `local_tests` on `9` review
  iterations (`#310` iters `2–7`, `#311` iters `2–3`, `#312` iter `2`), while `Docker Build` still ran to `success` on
  all `26/26` cancelled SHAs (`39.93 runner-min`, Bean `0475`).

## Audit evidence, 2026-12-02 (fifth-merge audit, `#104`, `#105`, `#470`–`#474`)

- On **all `7/7` flows** (`#104`, `#105`, `#470`–`#474`), Stage 4 pushed `chore(review): record review ledger rows` at
  stage exit and Stage 5 pushed `chore(calibration)` **`24–38 s` later** (`#104`: `27 s`; `#105`: `24 s`; `#470`:
  `29 s`; `#471`: `27 s`; `#472`: `38 s`; `#473`: `30 s`; `#474`: `32 s`).
- On all 5 HAC PRs (`#470`–`#474`), `cancel-in-progress` immediately cancelled `chore(review)` (`32–36 s`, `23`
  cancelled checks across the 5 PRs), which caused `ci_bookkeeping_chain.py` (`RULE_PREVIOUS_RUN_NOT_SUCCESSFUL`) to
  reject the parent run and force `chore(calibration)` to run **full `macos-latest` unit tests (`155–348 s` per leg)**
  on all 5 PRs instead of skipping (and on COH `#104`/`#105` `RULE_PREVIOUS_RUN_NOT_FINISHED` forced full CI on
  `chore(calibration)` too).
- Result: Stage 5 calibration work took **`0.27–0.40 min` (`med 0.38 min`)**, yet Stage 5 `final_head_ci` wait took
  **`7.30–30.03 min` (`med 30.00 min`, `157.0 min` total)** across the 7 flows, timing out at `1800 s` on `#105`,
  `#471`, `#472`, and `#474`. Batching the final Stage 4 ledger commit with Stage 5 (also Bean `0383`) or walking past
  cancelled bookkeeping parents eliminates all `7` redundant Stage 5 full runs.

## Audit evidence, 2026-12-03 (fifth-merge audit, `#475`, `#477`, `#478`, `#479`, `#480`)

- **`5/5` PRs still hit the `27–37 s` Stage 4->5 double push**, cancelling **`31`** check-runs on `chore(review)`
  (`#475`: `+27 s`, `9` canc; `#477`: `+29 s`, `4` canc; `#478`: `+14 s` to `sync:` + `+4 s` to carry-over, `11` canc;
  `#479`: `+37 s`, `3` canc; `#480`: `+29 s`, `4` canc).
- Critically, this proves `#478` (`0403` ubuntu `macOS gate`) alone does NOT eliminate Stage 5 macOS runs: on **`4/5`
  PRs (`#475`, `#477`, `#479`, `#480`)**, cancelling `chore(review)` broke `ci_bookkeeping_chain.py` and forced full
  `macos-latest` unit runs (**`9.45–12.47 min`**, **`43.67 min` total**) on `chore(calibration)`. (`#475` also had `12`
  checks cancelled on `fix(review)` `390b802d6` `37 s` later by `chore(review)` `eca50d579`; `#478` had `11` checks
  cancelled on `fix(review)` `c1eb71c58` `3 s` after CI started by `854bc3fc9`.)

## Acceptance Criteria

- [x] `scripts/ci_bookkeeping_chain.py` and `scripts/ci_bookkeeping_gate.py` walk past cancelled intermediate
      bookkeeping runs on `pull_request` `synchronize` checks (preserving `diff_rule` verification across the walked
      commit and keeping `ci_main_push_gate.py` unchanged), verified by hermetic tests under `uv run pytest` and
      `uv run task lint`.
- [x] Stage 4 host push-batching (`flow/review/loop.py`, `ledger_commit.py`, `conflict_gate.py`) folds review ledger
      rows / eliminates sequential double pushes that cancel in-flight CI.

## Flow

- **Slice 1 (merged, `hac-walk-cancelled-bookkeeping`):** Merged
  [Holon-Agentic-Coder/holon-agentic-coder#488](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/488)
  (`c106236eebbb5bf7fadf20efd860a550acfb511f`, `2026-12-03T02:40:54Z`; `pr_readiness.py 488 --record` = `READY`,
  consensus `APPROVED` on `a02c0c48`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796262537-hac-walk-cancelled-bookkeeping/P-1796262575-ANA-G4N_calibration.md`), updating
  `scripts/ci_bookkeeping_chain.py` and `scripts/ci_bookkeeping_gate.py` to walk past cancelled bookkeeping runs on PR
  `synchronize` checks; pruned worktree `flow-hac-walk-cancelled-bookkeeping`. Bean stays `in-progress` for Slice 2
  (Stage 4 host push-batching).

## Audit evidence, 2026-12-03 (fifth-merge audit, `#490`–`#494`, `#497`)

- `#488`'s `walk_cancelled` succeeded live on all `6/6` PRs (`chore(calibration)` finished in `1.90–3.05 min`). However,
  because Slice 2 (Stage 4 push-batching) has not landed yet:
  - `3/3` resolver passes (`#491` `fix->chore` `+3.15 m`, `#492` `+0.47 m`, `#494` `+0.37 m`) still double-pushed
    `fix(review)` followed by `chore(review)`, cancelling **`33`** check-runs (`11/15` on each `fix(review)` head).
  - `3/3` non-sync flows (`#490` `+27 s`, `#494` `+31 s`, `#497` `+29 s`) still double-pushed `chore(review)` before
    `chore(calibration)`, cancelling **`12`** check-runs (`10` on `#490`, `1` on `#494`, `1` on `#497`).

## Audit evidence, 2026-12-03 (fifth-merge audit, `#482`, `#496`, `#498`–`#501`)

- `#488`'s `walk_cancelled` succeeded live on all `6/6` PRs (`chore(calibration)` Stage 5 CI finished in
  **`1.78–2.38 min`**, `1.83 min` med). However, Slice 2 (Stage 4 push-batching) remains unlanded:
  - `PR #482`'s `fix(review)` -> `chore(review)` double pushes across `7` resolver passes (`af279aeac`, `71ba7dbfb`,
    `844333d4a`, `e16b89c86`, `08b0b1946`, `f033e5b40`, `98f10568d`) cancelled **`79`** check-runs (`11–12` per pass).
  - `4/4` clean Neon flows (`#498`–`#501`) still double-pushed `chore(review)` `25–33 s` before `chore(calibration)`,
    cancelling **`7`** check-runs (`1–3` per flow), and `53/65` (`81.5%`) CI-tested heads across the 6 PRs were
    bookkeeping/sync commits.

## Audit evidence, 2026-12-03 (fifth-merge audit, `#495`, `#502`, `#505`–`#509`, `#511`)

- Across all `8` PRs (`ca57b27f07`), Stage 4 double pushes cancelled **`45/603` (`7.5%`)** check-runs (`8` on
  `macos-latest`):
  - `PR #495` (`0647`): **`23`** cancelled checks across `2` `fix(review)` -> `chore(review)` double pushes (`11`
    each) + `1` Stage 4->5 cancel.
  - `PR #502` (`0672`): **`12`** cancelled checks (`11` on `fix(review)` -> `chore(review)` + `1` Stage 4->5 cancel).
  - `PR #505`–`#509`, `#511`: `1–3` Stage 4->5 cancelled checks each (`10` total; `#505` `3`, `#509` `3`, `#506`–`#508`
    & `#511` `1` each). Stage 5 calibration CI held `1.55–2.50 min` on 6/8 PRs (`4.85m` on `#505`, `5.82m` on `#508` due
    to Action queue latency). Slice 2 (Stage 4 host push-batching) remains essential to eliminate the `fix->chore` and
    `chore(review)->chore(calibration)` double pushes.

## Audit evidence, 2026-12-03T21:50:23Z (fifth-merge audit, `24` HAC PRs `#504`–`#536`)

- Across the 24-PR wave (`37380da37`), `106/133` (`79.7%`) CI-tested heads were bookkeeping/sync commits and
  **`173/2,319` (`7.5%`)** check-runs were cancelled (`73` on `macos-latest`), keeping Stage 4 double pushes
  (`fix->chore` and `chore(review)->chore(calibration)`) as a primary source of CI cancellation churn (and exposing the
  `0689` `ci_bookkeeping_chain` bug on `#528`, `#530`, `#536` when `chore(review)` cancels mid-flight).

## Audit evidence (`holon-agentic-coder@063d0f67d`, `12` HAC PRs `#518`–`#548`)

- Across the 12-PR wave, `43/56` (`76.8%`) CI-tested heads were bookkeeping/sync commits and **`111/935` (`11.9%`)**
  check-runs were cancelled (`41` on `macos-latest`, up from `7.5%`):
  - `#537`, `#539`, `#540`, `#541` each triple-pushed `chore(review) (iteration 2)` $\rightarrow$ `+10s`
    `sync: merge target origin/main` $\rightarrow$ `+4s` `chore(review) (stage 5 carry-over)`, cancelling `9–11` checks
    on `iteration 2` and forcing `stage 5 carry-over` through full `12.6–48.3 min` CI (`#537` `41.0m`, `#539` `48.3m`,
    `#540` `21.2m`, `#541` `12.6m`).
  - `#538`, `#545`, `#548` double-pushed `chore(review) (iteration 1)` $\rightarrow$ `+28–31s` `chore(calibration)`, and
    on `#538`/`#545` (where `execute`'s `Test - Unit` had also been cancelled mid-flight) left no `REAL_SUCCESS`
    ancestor, forcing full `unit (macos-latest)` Stage 5 runs (`36.9m` on `#538`, `18.4m` on `#545`).

## Audit evidence (`holon-agentic-coder@693f81789`, `21` HAC PRs `#542`, `#546`–`#567`)

- Across the 21-PR wave, `60/81` (`74.1%`) CI-tested heads were bookkeeping/sync commits and **`100/1,248` (`8.0%`)**
  check-runs were cancelled (`29` on `macos-latest`):
  - `#546`, `#547`, `#549`, `#550`, `#551` each triple-pushed `chore(review) (iteration 1)` $\rightarrow$ `+9–12s`
    `sync: merge target origin/main` $\rightarrow$ `+3–4s` `chore(review) (stage 5 carry-over)`, cancelling `7–11`
    checks per PR and forcing `9.1–26.5m` carry-over CI (`#542` also hit a `33.6m` Stage 5 carry-over + `13.4m` second
    sync).
  - `#552`–`#567` continued double-pushing `chore(review)` $\rightarrow$ `+27–32s` `chore(calibration)`, cancelling
    `1–12` checks on `#552`–`#559`, `#561`, `#564` AND causing GitHub Actions to coalesce/drop
    `test-unit`/`make`/`hygiene` runs on `chore(review)` for `#560`, `#562`, `#563`, `#565`, `#567`
    (`RULE_PREVIOUS_RUN_MISSING`, forcing **`84.42m`** of full `18/18` Stage 5 CI across those 5 PRs; tracked with Bean
    `0693`). Slice 2 (Stage 4 push-batching) remains essential.
- **Progress ([PR #573](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/573), merged into `main` as
  `d8afb5aa3`)**: Slice 2a `hac-batch-stage4-pushes`: approved Stage 4 exit ledger rows stay local and ride the Stage 5
  calibration push (`flow/review/ledger_commit.py`, `loop.py`, `conflict_gate.py`, `stages/review.py`,
  `calibrate_sync.py`, `stages/calibrate.py`); tests in `tests/flow/test_stage4_stage5_single_push.py`. Note: the PR
  merged before its Stage 5 calibration landed (`pr_readiness.py 573 --record`: calibration missing, CI pending 4/18 at
  record time) while the flow driver still held its run lock; worktree `flow-hac-batch-stage4-pushes` and its branches
  were left in place. Bean stays `in-progress`: the resolver `fix(review)` -> `chore(review)` iteration-boundary double
  push was explicitly out of scope and remains.

- Progress (`2026-12-05T10:05:49Z`): Slice 2a
  [HAC PR #573](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/573) (`d8afb5aa31`) plus its Stage 5
  calibration [HAC PR #578](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/578) (`3c2c93af22`) merged
  (calibration `plans/I-1796354481-hac-batch-stage4-pushes/P-1796354506-CLA-CO5.5_calibration.md`, `calibrate=success`);
  worktree `flow-hac-batch-stage4-pushes` and all `I-*-hac-batch-stage4-pushes/` branches (incl. stale `I-1796354139`)
  pruned 2026-12-05. Remaining (explicitly out of #573 scope): the resolver `fix(review)` -> `chore(review)`
  iteration-boundary double push.

## Resolution

Delivered across three slices, completed by
[PR #631](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/631) merged into `main` (`473d98b1`,
superseding draft `PR #622`):

- **Slice 1 ([PR #488](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/488), `c106236e`)**: Updated
  `scripts/ci_bookkeeping_chain.py` and `scripts/ci_bookkeeping_gate.py` to walk past cancelled intermediate bookkeeping
  runs on `pull_request` `synchronize` checks.
- **Slice 2a ([PR #573](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/573) `d8afb5aa` +
  [PR #578](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/578) `3c2c93af`)**: Batched Stage 4 exit
  ledger rows onto the Stage 5 calibration push.
- **Slice 2b ([PR #631](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/631), `473d98b1`, head
  `256fea7b`, `APPROVED` on `8f026913`, Stage 5 calibration `P-1796602955-ANA-G4N_calibration.md`, 18/18 CI green)**:
  Reset per-loop push-batching state in `flow/review/loop.py`, added `SyncRequest.push` opt-out in
  `flow/target_sync_result.py` / `flow/target_sync_merge.py`, and deferred remote pushes in `flow/review/resolver.py`,
  `flow/review/conflict_gate.py`, `flow/review/sync_points.py`, `flow/review/ledger_commit.py`, and
  `flow/review/loop_iteration.py` so `fix(review)` and `Merge main` commits push once together with the boundary
  `chore(review)` commit while keeping rejected resolver edits unpushed.
- **Verification & Tests**: Hermetic tests in `apps/sandbox-executor/tests/flow/test_stage4_stage5_single_push.py`,
  `apps/sandbox-executor/tests/flow/review/test_ledger_commit.py`, and
  `apps/sandbox-executor/tests/flow/test_target_sync.py`; 18/18 PR checks green on head `256fea7b`.
