---
# holon-agentic-coder-ref-metadata-0403
title: "No full CI run for commits that only touch bookkeeping files"
status: in-progress
type: feature
priority: high
tags:
  - ci
  - flow
  - performance
  - holon-agentic-coder
created_at: 2026-11-24T08:30:00Z
updated_at: 2026-12-08T11:46:06Z
---

## Problem

Stage 4's ledger rows and Stage 5's calibration commits touch only `plans/`, `executions/` and `holon-knowledge/`. They
cannot change a test result, yet each push of them starts the whole pipeline (median 7.9 minutes) and the flow waits for
it. No workflow has a path filter today. This is the second CI wait of every Stage 5.

## Goal

- A push whose changes since the last fully tested commit lie only in those paths finishes its required checks in
  seconds: path filters with a matching always-green job for each required check, or one gate job that decides and skips
  the rest.
- The engine may equally treat such a head as covered by the last full run and not wait at all; pick one mechanism and
  make the other consistent with it.
- A change outside those paths, however small, always gets the full pipeline. The rule is tested with a mixed commit.
- Formatting checks that do apply to these files (Prettier on the calibration report) still run.

## Notes

- Logged from Bean 0394 (no unnecessary waiting in the holon flow), on the maintainer's word of 2026-11-24. Split out of
  Bean 0383 (Goal 2) so it can run by itself: it changes the workflow files, not the flow engine.
- Saves about 8 minutes in every flow.
- 2026-12-05T14:58:52Z: Audit 2026-12-05T14-54-27Z evidence: 15 PRs merged (HAC #599-#607, coherence #130-#134 #136) had
  37 pipeline heads and 0 failed runs; 22 heads were bookkeeping-only (calibration report and reconciliation, review
  ledger rows, main merges). Every PR pays at least one extra full pipeline for its calibration head; #606 ran 50
  workflow runs over 5 heads.
- 2026-12-06T13:48:42Z: Audit 2026-12-06 session-start: 18/45 commits (40.0%) across the 4 merged PRs (HAC #608/#610,
  COH #137/#138) were bookkeeping/sync heads; COH #135 accumulated 20/26 bookkeeping/sync commits across 13 CI heads.
- 2026-12-06T21:18:41Z: Fifth-merge audit 2026-12-06: across the 5 merged PRs (HAC #611-#614, COH #135), 53/91 commits
  (58.2%) were Stage 4/5 bookkeeping/sync commits across 40 CI heads and 350 workflow runs (27 failed, 16 cancelled).
- 2026-12-06T21:44:00Z: Fifth-merge audit (2026-12-06T21:38:10Z): across the 5 merged PRs (COH #140-#142, HAC #615,
  #609), 39/70 commits (55.7%) were Stage 4/5 bookkeeping/sync commits across 25 CI heads and 241 workflow runs (204
  pass, 20 fail, 17 cancelled, all 17 cancelled on HAC #609).
- 2026-12-06T23:38:13Z: Fifth-merge audit (2026-12-06T23:29:16Z): across the 9 merged PRs (HAC #616-#621, #623, #624;
  COH #144), 30/90 (33.3%, down from 55.7%) commits were bookkeeping/sync across 22 CI heads and 216 workflow runs (197
  passed, 1 failed on #621 i1, 18 cancelled: 9 on #617 and 9 on #621; 7/9 PRs had 0 cancellations); open HAC #622 added
  6 cancelled runs.
- 2026-12-07T00:19:29Z: Fifth-merge audit (2026-12-07T00:14:33Z): across the 5 merged PRs (HAC #625; COH #143, #145,
  #146, #147), 19/34 (55.9%, up from 33.3%) commits were bookkeeping/sync across 11 CI heads and 92 workflow runs (90
  pass, 2 pre-#144 fail on #143 i1). Coherence still lacks the ubuntu-latest gate job (COH #145 calibration-only PR ran
  8 jobs; #143/#146/#147 waited 65.0-66.1s in Stage 5).
- 2026-12-07T01:55:21Z: Fifth-merge audit (2026-12-07T01:48:29Z): 49/70 (70.0%) commits across the 7 merged PRs (HAC
  #626-#630, COH #150-#151) were bookkeeping/sync across 18 CI heads and 168 workflow runs (166 passed, 2 cancelled on
  #630); COH #150/#151 each ran 24 runs (8 per head) and waited 179.2s/260.5s in Stage 5 without the ubuntu-latest gate.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): 26/61 (42.6%) commits across the 5 merged PRs (HAC
  #631-#634, COH #152) were bookkeeping/sync across 16 CI heads and 156 workflow runs (136 pass, 0 fail, 20 cancelled on
  #631). On HAC #631-#634 calibration-only heads, ci_bookkeeping_gate skipped unit/build/integration jobs in 8-12s and
  hygiene ran 57-70s, yet Stage 5 still waited 82.7s-131.5s for GitHub CodeQL Analyze (python) because the engine does
  not yet treat pure bookkeeping heads as CI-covered.
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): bookkeeping/sync commits across HAC #635-#640 fell
  further to 24/69 (34.8%, down from 42.6%) across 15 CI heads and 150 runs with 0 cancellations (down from 20 on #631);
  Stage 4 push batching shared 1 CI head per fix+ledger pair on #638 and #640. Calibration-only heads still wait
  81.7s-130.7s for Analyze (python) (93s-132s), and Coherence still lacks the ubuntu-latest gate.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): across HAC #641-#654, bookkeeping/sync commits were
  62/165 (37.6%, up from 34.8%) across 46 CI heads and 400 workflow runs (390 pass, 6 fail, 4 cancelled). PR #648
  (5fa8a4d -> f127fd3a) caught a 311 > 310 shallow wrapper ratchet failure in hygiene after Stage 5 merged main, and PR
  #648 (7b77a00) hit 1 timing-gate noise rerun.
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): 33/88 commits (37.5%) were bookkeeping/sync across 21
  CI heads and 336 check runs (334 passed, 1 failed, 1 cancelled).
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): 37/57 (64.9%) commits on #662-#667 were
  bookkeeping/sync across 13 CI heads and 234 check runs (229 passed, 4 failed, 1 cancelled).
- 2026-12-08T10:13:52Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md): window PR pipelines:
  `60` workflow runs across `6` heads on `#679`, `#680`, `#681`; `3/6` heads (`50%`, `30` runs) were
  ledger/calibration-only pushes after the code head (`59` success, `1` `Test - Unit` failure =
  `unit (macos-latest, shard 2 of 2)` cancelled after `15.0 min` on `#681` `62eca357`).
- 2026-12-08T11:46:06Z: Fifth-merge audit (2026-12-08T11-41-21Z): the 6 merged PRs ran CI on 13 heads for 6 code changes
  (HAC #682 2, #686 3, #687 2; coherence 2 each), each flow approved in 1 review iteration; the 7 extra heads are Stage
  5 pushes (calibration commits, and one merge of main on #686). Across the 8 HAC PRs in the window: 21 heads, 257
  workflow runs, 0 failures.

## Progress

- 2026-11-24: flow `ci-skip-bookkeeping-only-pushes` launched (`claude-agent` / `claude-fable-5-2`). Design chosen: an
  in-job gate, not workflow path filters, because on pull request events GitHub evaluates path filters against the whole
  pull request diff. The main ruleset has no required status checks, so job names are kept only for continuity.

- 2026-11-24 21:10Z: PR #272 merged (`4c82c0f`) through the merge queue. The gate (`scripts/ci_bookkeeping_gate.py`, the
  composite action, six workflow wirings, 225 tests) is on `main`. Not closed: the live effect is not yet shown. On PR
  #272 the calibration and reconciliation pushes had no workflow runs at all, and the promotion push fell back to a full
  run (unit macOS 259 s). The engine-side wait is not changed by this PR. Next step: confirm on a real bookkeeping-only
  push that every job finishes in seconds. Flow worktree and branches pruned after post-merge; backup in
  `todo/post-merge-backups/ci-skip-bookkeeping-only-pushes-2026-11-25.bundle`.

## Measured (self-improvement audit 2026-11-24)

From GitHub check runs of the 47 pull requests merged 2026-11-21 to 2026-11-24 (both target repositories; scripts in the
git-ignored `todo/self-improvement-audit-2026-11-24/`, `pipelines.py`): 422 pipeline runs, 230 of them (55 percent) on
heads whose diff against the previous tested head lies only in `holon-knowledge/`, `plans/` and `executions/`. Every
pull request had at least two such runs; PR #263 had 11, PR #267 and #268 had 9 each. 14 of these bookkeeping-only heads
failed a check anyway: 7 involving `hygiene` (Prettier on engine-written `executions/E-*.md` and calibration reports,
Bean 0408) and 8 involving `unit` (mostly the macOS timing ceiling, Bean 0404), each of which withdrew or delayed an
approval of unchanged code. The Stage 4 ledger commit (148 in the logged flows) is the main source.

## Audit evidence, 2026-11-25T02:54Z (self-improvement audit, fifth merge)

- Verified live effect across `22` post-Stage-3 bookkeeping heads in `2026-11-25T00:28Z–02:54Z` (`#278`, `#298`–`#307`,
  `#296`): `Test - Unit` skipped in `13–23 s`, `Test - Stress` in `9–19 s`, `Test - Integration` in `11–16 s`,
  `Docker Build` in `9–18 s`, `Run Make` in `11–23 s`, and `Test - Hygiene` finished in `38–62 s`, dropping Stage 5
  `final_head_ci` wait across `13` runs to a median of `0.82 min` (`max 1.81 min` on `#296`) vs `7.92 min` on
  `merged_head_ci`.
- Remaining gap: when Stage 4 pushes `chore(review): record review ledger rows` `9–12 s` after a resolver or
  conflict-gate push (`#296`, `#305`, `#306`), the earlier head's CI is cancelled before finishing, so the ledger-row
  push cannot skip CI and runs the full `6–9 min` suite anyway; tracked in Bean `0443`.

## Evidence (audit 2026-11-26T10:50Z)

Heads that ran full CI per PR (unit workflow runs, all green): #325 8 (19 commits), #326 14 (22), #327 7 (17), #329 3
(9), #330 5 (13), #331 7 (15): 44 heads, 0 failed unit runs, so every extra head was bookkeeping or review-resolver
churn. Each head also runs six other workflows.

## Acceptance

- [ ] A push whose changes since the last fully tested commit lie only in `plans/`, `executions/` and `holon-knowledge/`
      finishes its required checks in seconds via an in-job gate (delivered by PR #272).
- [ ] A change outside those paths, however small, always gets the full pipeline; the rule is tested with a mixed commit
      (delivered by PR #272).
- [ ] Formatting checks that apply to these files (Prettier on the calibration report) still run (delivered by PR #272).
- [ ] The live effect is confirmed on real bookkeeping-only pushes: unit, stress, integration, docker build and make
      jobs skipped in seconds, hygiene under about a minute (measured 2026-11-25 across 22 heads).
- [ ] The engine-side wait treats a bookkeeping-only head as covered, or the gate and the engine wait are consistent
      with the one mechanism chosen.
- [ ] A ledger-row push shortly after a resolver or conflict-gate push also skips full CI (remaining gap, tracked in
      Bean 0443).

## Assumptions

- The in-job gate is the chosen mechanism (not workflow path filters). Validated by the progress note of 2026-11-24.
- The remaining gap is delivered by Bean 0443 and not by new scope here. Validated by reading 0443 before closing.

### Update (2026-12-01T07:36:03Z audit)

- The nine PRs merged since the 04:03Z audit (HAC #465–#469, Coherence #96, #101–#103) ran CI on 63 heads; 46 (73%) were
  bookkeeping or `main` syncs (review ledger rows, calibration, plan Prettier, sync merges). Coherence #96 alone: 22
  heads, 18 bookkeeping, 11 `Test - Hygiene` failures, all on bookkeeping heads (the execution report Prettier failure,
  bean 0650).
- Cancel-in-progress worked on HAC (#467: 9, #468: 18, #469: 11 runs cancelled), so the waste is runner time, not wall
  time.

### Update (2026-12-02 fifth-merge audit: hosted `macos-latest` starvation + `ubuntu-latest` gate job)

- **Evidence (`#104`, `#105`, `#470`–`#474`, plus `main` run `46750522745`):**
  - During the `2026-12-01`–`2026-12-02` hosted `macos-latest` capacity shortage, `macos-latest` jobs queued for
    `10 min` to `33.1 h` (`COH #105` `3ebc9de8` `Run Make`: `33.1 h` queued; `HAC #470` `ff4ea3b7` `Run Make`: `31.7 h`;
    `HAC #473` `3ca90661` `unit shard 1`: `31.7 h`; `HAC main` `46750522745` `unit shard 2`: `25.1 h`; `HAC #471`
    `da0243d9` `unit shard 1` still `queued` `>30 h`) and suffered `macos-latest` cancellations across `#105` (`3`),
    `#470` (`7`, incl. concurrency), `#471` (`8` + `1` queued), `#473` (`13`), `#472` (`3`), `#474` (`3`).
  - Because `bookkeeping-gate` (and `macos-relevance-gate`) run as **in-job steps inside `macos-latest` matrix legs**
    (`test-unit.yml`, `make.yml`), every bookkeeping-only push (`20/30 = 66.7%` of CI-tested heads across the 7 flows)
    still **requests and queues for a `macos-latest` runner just to check out the repo and skip** (e.g., `HAC #473`
    `3ca90661` `Run Make` waited `10.1 min` in the `macos-latest` queue just to skip `Run make help` and `Run make`).
- **Proposed change (architectural upgrade):**
  - Move `bookkeeping-gate` (and `macos-relevance-gate`) out of the matrix legs into a single fast `ubuntu-latest`
    `gate` job (`needs: gate`, `if: needs.gate.outputs.skip != 'true'`) across `test-unit.yml`, `make.yml`,
    `test-integration.yml`, `test-stress.yml`, `docker-build.yml`, and `test-hygiene.yml` in both `holon-agentic-coder`
    and `holon-coherence`, and teach `ci_bookkeeping_chain.py` / `ci_policy.py` to treat job-level `SKIPPED` as
    gate-skipped rather than unverified/failed.
  - **Expected gain:** Bookkeeping-only pushes never request, queue for, or cancel on a `macos-latest` runner; removes
    `7.3–30.0 min` (`med 30.0 min`) Stage 5 wait stalls and `10 min–33 h` macOS queue stalls on bookkeeping heads.
  - **2026-12-03 (`HAC PR #478` merged at `2026-12-03T01:00:44Z`, `bb33b869c`):** `pr_readiness.py --record` passed
    (`18/18` checks `SUCCESS`, consensus `APPROVED` on `854bc3fc`, calibrated at
    `plans/I-1796254007-hac-ubuntu-bookkeeping-gate/P-1796254031-CLA-CO5.5_calibration.md`), landing the `ubuntu-latest`
    `gate` job upgrade for `holon-agentic-coder` workflows; `flow-hac-ubuntu-bookkeeping-gate` pruned. Coherence half
    remains deferred while focusing exclusively on `holon-agentic-coder`, and remaining AC 6 is tracked in Bean `0443`.
- 2026-12-07T20:57:42Z: Fifth-merge audit (2026-12-07T20-51-56Z): across the 9 merged PRs (`#668`–`#678`), `77/113`
  (`68.1%`) commits were bookkeeping/sync, across `579` check runs (`558` passed, `21` cancelled, `0` failed; `795`
  total incl. `#664`/`#672` with `30` cancelled) plus `11` `startup_failure` runs on `#677`/`#678` calibration heads.
