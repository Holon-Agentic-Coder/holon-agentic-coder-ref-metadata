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
updated_at: 2026-12-05T14:58:52Z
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
