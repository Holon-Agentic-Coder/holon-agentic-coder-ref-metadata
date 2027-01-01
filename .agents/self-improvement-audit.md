# Self-Improvement Audit

A standing instruction from the maintainer (2026-11-24): the harness audits itself and proposes improvements, at the
start of every session and after every fifth merge.

---

## When it runs

1. **At the start of a session**, as part of the incoming agent checklist in [AGENTS.md](../AGENTS.md), before new work
   is picked up.
2. **After every fifth merge.** Count pull requests merged into `main` of `holon-agentic-coder` and `holon-coherence`
   since the last audit recorded in the audit log (below). The `post-pr-merge` skill checks the count at the end of each
   run and reports when an audit is due; the agent that receives that report launches the audit.

An audit that is due is not skipped because flows are running; it is read-only apart from the issues it writes.

## How it runs

- **In a subagent, never inline.** The main orchestrator spawns one dedicated subagent and returns to its work.
- **The brief says what it is.** The prompt states plainly that this is a comprehensive audit carried out for the
  self-improvement of the harness and of the Holon flow, that it is not a task on any issue, and that its output is a
  set of suggestions, each logged as a GitHub issue.
- **Routine audits run 0 LLM synthesis**: the session-start and fifth-merge audit runs only `ecosystem_audit.py` and
  `ecosystem_audit_render.py` (scorecard, deltas, threshold findings, deduplicated issue filing, audit log entry). LLM
  synthesis (qualitative review, regression synthesis, open-ended architectural issues) runs only on an explicit
  request, the renderer's `--llm-synthesis` flag or a named instruction in the brief (see
  [ecosystem-audit](skills/ecosystem_audit/SKILL.md)).
- **Model tier**: a routine audit runs scripts only, so the lowest tier suffices; an explicitly requested synthesis uses
  the session model or one tier below it ([model-tiers.md](model-tiers.md)).
- **Read-only** on target repositories, flows, worktrees, branches and pull requests. It writes only new or extended
  issues, the new UTC-timestamped architecture & code-quality report
  (`docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md`), and the audit log (`docs/self-improvement-audits.md`). It
  never launches a flow and never edits another issue's scope.

## How issues are sized

Self-improvement work is ambitious, and the objective is expected value, not low risk (maintainer, 2026-12-10: "we need
to maximise the expected value while minimising the entropy; what you've done is minimising entropy only").

- **Objective:** `risk_adjusted_ev_per_slot_hour` = sum over merged flows of actual EV x 1[merged without re-cut] /
  total slot-hours, where slot-hours run from wrapper start to PR ready and include halted, resumed and re-cut attempts
  and merge-queue wait.
- **Entropy (constraint, kept low):** spread of the outcome: calibration error |predicted EV - actual EV| and its
  variance, variance of slot-hours, dispersion of the diff across modules/packages, number of distinct concerns in one
  intent.
- **Risk (constraint, kept low):** probability x cost of a bad outcome: halt, resume, re-cut, revert, main breakage,
  wasted slot-hours, review iterations beyond the first, merge-queue wait.
- Entropy and risk are tracked separately; they are often coupled but not necessarily (a large uniform mechanical change
  is big but low-entropy), so no rule assumes one implies the other.
- Data: `plans/**/_calibration.md` and the calibration rows of the executions ledger (predicted and actual EV,
  `files_changed`), executions ledger durations, flow logs and checkpoints (`todo/flow-*.log`,
  `.subagent/flow_<slug>_state.json`), `.agents/ledger/coordinator-failures.jsonl`, the `gh` PR timeline.
- When you find a specific improvement (e.g. the shallow-wrapper count), think big and complete that improvement in at
  most 2 turns using large increments (e.g. 256 -> under 100, then -> 0); fall back to multiple smaller turns only if
  large increments prove too hard.
- Size each issue to one such improvement done in large increments, not to a whole aspect score. The old "at most 3
  files per slice" drafting habit does not apply; the drafter picks the largest slice with the highest risk-adjusted EV
  per slot-hour (see
  [coordination.md](coordination.md#7b-how-drafters-slice-self-improvement-work-maintainer-2026-12-10)).
- Evidence of 2026-12-10: slices of 8-14 files predicted EV 28-38 and mostly landed 1-3 below; flows of 20-43 files
  predicted 45-60 and landed 2-5 above; no large flow halted for size; one improvement split into about 13 PRs
  lengthened the merge queue. The size -> EV/entropy/risk curve is investigated in holon-agentic-coder#899.
- Sizing policy from the audit of 718 flow PRs (`docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md`), kept under the
  EV-per-slot-hour objective (full text in
  [coordination.md](coordination.md#7b-how-drafters-slice-self-improvement-work-maintainer-2026-12-10)):
  - Cap concerns, not files: a concern is one kind of change (one improvement applied uniformly, e.g. inlining wrappers,
    adding types, one bug fix); one concern per slice. A uniform mechanical change across many directories is one
    concern and runs as a sweep: one solo PR up to about 150 files after a drain window, when CI on its PR passes the
    full suite and the PR body states the rule (maintainer, 2026-12-10; see
    [coordination.md](coordination.md#7c-sweep-windows-for-uniform-mechanical-improvements-maintainer-2026-12-10));
    module splits 2-3 per PR. Directory/package spread (at most 2 source directories, one package) is a risk proxy for
    heterogeneous changes only; with more than 2 concerns: 14 or fewer files and 1,000 or fewer lines.
  - Never split a uniform mechanical improvement just to raise EV per slot-hour: EV is scored per PR on a capped scale,
    so splitting games the metric until EV is scored in proportion to the improvement (holon-agentic-coder#900).
  - Halt and re-scope a PR past 4 review iterations (holon-agentic-coder#1379 for the engine cap).
  - Watch a rolling halt rate per size band and act above 0.25.
  - Forward test F3 vs F4 with paired regret over at least 30 flows; drafters record both scores per intent.
  - Merge-queue cost to measure: maintainer ready-to-merge wait (about 1 h per PR) plus queue CI time.
  - Tokens are a budget to use fully, not a cost to save.
- Automatic check: tracked by holon-agentic-coder-ref-metadata#304 (flag an improvement that has taken more than 2
  attempts without large increments); the slice-economics metrics are reported by `ecosystem_audit.py` (below).

## What it audits

The evidence is what happened since the last audit **plus** a comprehensive source-code quality, architecture, and
cleanliness audit across `holon-agentic-coder` and `holon-coherence` (maintainer instruction, 2026-11-27):

- **Process & flow evidence:** merged pull requests and their review threads, the flow logs, checkpoints, and prior
  comprehensive audit reports and measurement artifacts in `todo/` (e.g., `todo/flow-time-audit-*.md`,
  `todo/test-suite-audit-*.md`, `todo/self-improvement-audit-*/`), calibration reports, CI run times and failures, the
  issues opened and closed, and the bugs logged along the way.
- **Ecosystem & source-code quality, architecture, efficacy & efficiency (`ecosystem-audit` skill):** run the standalone
  [`ecosystem-audit`](./skills/ecosystem_audit/SKILL.md) skill
  (`uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py`) against **throwaway detached worktrees at
  `origin/main`** (never inside `apps/*/main`). It dynamically evaluates all 12 aspects (static architecture & code
  quality, modularity & budgets, complexity, clean/self-doc Python, extensibility, test determinism, resilience,
  security/blast radius & guardrail integrity, observability & knowledge retention, self-improvement efficacy &
  non-regression, and agent-loop efficiency & inference economics), targeting **`9.5+ / 10` per aspect (advisory only;
  latch baselines first)** and explicitly reporting uninstrumented signals as `NOT_MEASURED`.

- **Harness code as an extra target (maintainer, 2026-12-10; temporary, until the harness operations are ported into
  `holon-agentic-coder`):** every audit also scores this harness repository (its `.agents/scripts/`,
  `.agents/skills/*/scripts/` and `tests/`) on the same 12 aspects, run as an extra target with
  `--repo <harness root> --ref HEAD` in the same `ecosystem_audit.py` run (the harness is read from its own checkout, so
  no throwaway worktree at `origin/main` exists for it). The report carries a third column for the harness and harness
  gaps get issues like any other. Harness code was unaudited before this rule. Each harness finding notes, where it
  applies, whether the gap is better fixed by porting the operation into `holon-agentic-coder` than by patching the
  harness, and names the HAC home it should eventually move to; so does each new coordinator-ledger rule (the port of
  harness learnings is tracked by holon-agentic-coder#1372).
- **Idle flow-slot time (maintainer, 2026-12-10; CF-0182):** under loop economics (Aspect 12) the audit measures idle
  slot-hours (slot-hours with fewer live flows than the slot cap while issues were ready) and the time a ready intent
  waited on merges or the merge queue. Each report states the slot cap it used
  (`check_slot_utilisation.py --measure-idle --cap <n>`), and idle slot-hours are compared only between reports measured
  at the same cap. The 2026-12-09 audits missed idle slot time because the rubric measured time inside flows only.
- **Slice economics (maintainer, 2026-12-10; holon-agentic-coder#899):** under Aspect 12 the audit reports, per
  repository, `risk_adjusted_ev_per_slot_hour` overall and per slice-size band (small < 15 files, medium 15-30, large >
  30); under Aspect 11 the calibration error median per band. Entropy (calibration error median and variance, slot-hour
  variance) and risk (halt, resume and re-cut rates, review-iteration median, merge-queue wait median, reverts) are
  reported as separate quantities, with their correlation across PRs. `ecosystem_audit.py` computes these as
  `agent_loop.slice_economics` over every wrapper attempt (flow logs and `.subagent/flow_runs.jsonl`,
  holon-agentic-coder-ref-metadata#316) and reads re-cuts, review iterations, merge-queue wait and the maintainer's
  ready-to-queue wait from the `gh` PR timeline; EV per slot-hour is per repository only (plus a normalised figure),
  never summed across repositories. Anything without data (no `gh`, diff dispersion, concerns per intent) is
  `NOT_MEASURED` with its reason.
- **Coordinator failures feed the rubric:** the audit reads the coordinator-failure ledger rows since the last audit
  and, for each failure class that costs flow time (idle slots, halts waiting on CI, refused launches), adds or extends
  a measured signal in the rubric, not only an issue, so coordinator failures feed the flow-efficiency score.

It looks for improvements of at least these kinds:

| Area                   | Examples                                                                                     |
| :--------------------- | :------------------------------------------------------------------------------------------- |
| Pipeline               | slow or flaky jobs, runs that test nothing new, checks that fail on noise                    |
| Flow                   | any rearrangement of the Holon flow: waits that can go, work that can start earlier, steps   |
|                        | that repeat, failures recognised late, resumes that redo finished work                       |
| Coding standards       | defects the reviewers keep finding, rules that would have prevented them, tests that add     |
|                        | cost without protection                                                                      |
| Architecture standards | modules that keep conflicting or growing, boundaries that flows keep crossing, duplicated    |
|                        | mechanisms                                                                                   |
| Harness                | instructions that were unclear or contradicted each other, skills that failed, steps a human |
|                        | had to repeat by hand                                                                        |

## The end state that matters

At the end of the review process only two things matter: **the pipeline passes** and **the consensus passes**
(maintainer, 2026-11-24: "the only important things is the pipeline pass and concensus passes. Everything else is a
churn").

- Every pipeline and flow suggestion is judged against that end state: does the step help reach a passing pipeline and a
  passing consensus sooner, or with fewer attempts? A step that does neither is churn, and the audit proposes removing
  it, moving it out of the critical path or making it free.
- Examples of churn to look for: commits and pushes that restart the pipeline without changing code, repeated pipeline
  runs on code already tested, review iterations spent on a head that later moves, postings and bookkeeping done between
  the two gates and redone when one of them fails, and waits that neither gate needs.
- The audit counts, per flow, how many pipeline runs and how many review iterations it took to reach both passes, and
  how many of them were made necessary by churn and not by a defect in the change.

## Timing for flow improvements

A flow improvement is proposed from measurements, never from impression (maintainer, 2026-11-24: "for the flow
improvements, comprehensive timing around all the steps are to be done").

- For every flow that ran since the last audit, the audit builds a timing table of **every step**, not only the five
  stages: pre-flight, each stage's agent turn, admission and overlap waits, each conflict check and merge, each push,
  each CI registration wait and CI wait, each review iteration (reviewers, resolver, ledger commit), calibration,
  reconciliation, promotion, publishing, the final-head check, and the idle time between a stop and its resume.
- Sources: the timestamps in the flow logs and checkpoints, the stage summaries, commit times on the flow branches, and
  pull request and check-run times from GitHub.
- The table gives, per step, the count, the median and the longest time, and splits each stage into working time,
  waiting on CI, waiting on another flow, waiting on a human, and idle.
- A step whose time cannot be read from the evidence is listed as **not measured**, and the audit files an issue to make
  the engine or the wrapper record it. Missing timing is itself a finding.
- Each flow suggestion names the step it removes, shortens or moves, and the time it is expected to save according to
  the table.

## What it produces

- **Comprehensive architecture, code-quality, efficacy & efficiency report**,
  `docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` (written as a new immutable UTC-timestamped file per audit run
  by the single run
  `uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py --out-dir docs --snapshot-dir todo`, which
  also writes the matching `todo/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.json` snapshot under the same timestamp and
  reads the pass@1 trend from the earlier snapshots in `todo/`, so reports can be plotted over time; the snapshot
  carries each target's own `scripts/check_shallow_wrappers.py` count, so quote that figure and never re-measure it by
  hand; run from throwaway detached worktrees at `origin/main`, consulting `todo/` audit reports): 12-aspect scorecard
  targeting `9.5+ / 10` (advisory, with latched baseline deltas), done-well vs could-be-better commentary, explicit
  `NOT_MEASURED` instrumentation gaps, and updated remediation matrix linking each actionable gap to an open or newly
  created issue.
- **One issue per suggestion**, with the evidence (pull request, log line, timing, or AST/code-quality measurement), the
  proposed change, the expected gain and the cost. Each issue is created with `gh issue create` in the repository that
  owns the work, added to Project #2, and lists its acceptance items as `- [ ]` bullets under a top-level
  `## Acceptance` heading, so `holon flow --issue` reads the same level on every issue. Before creating an issue it
  searches open issues (`gh issue list --search`) and adds to an existing one instead of duplicating it.
- **A short report** to the main orchestrator: the suggestions ranked by value, the updated architecture & code-quality
  scorecard, the issues created or extended, which untouched critical/high harness issues moved since the last audit
  (holon-agentic-coder-ref-metadata#233), and what was examined but found in order.
- **An entry in the audit log**, `docs/self-improvement-audits.md`: the date and time (UTC), the trigger (session start
  or fifth merge), the last merged pull request of each target repository at that moment, a link and summary of the new
  timestamped `docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` architecture & code-quality report, and the issues
  created. The next count of five starts from that entry. Insert it as a `### <UTC stamp> — <title>` heading under
  `## Entries` in the newest-first position: `check_audit_log.py` reads only `### ` headings, so an entry logged as a
  `## ` section at the end of the file is invisible and `--check-due` keeps reporting the audit due.
  - **Write once, last (holon-agentic-coder-ref-metadata#238):** assemble the entire entry (findings, per-step timing
    summary/table, architecture summary, issues created/extended) in a git-ignored scratch file (`todo/`) first, and
    insert it into `docs/self-improvement-audits.md` in **one single edit at the end**, after the architecture report
    and all issues are written. If the subagent cannot finish (e.g. quota exhaustion or timeout), it writes **nothing**
    to `docs/self-improvement-audits.md`; the main orchestrator re-runs the audit or, if a partial entry already exists,
    writes a supersede entry naming the replaced entry (`supersedes the YYYY-MM-DDTHH:MM:SSZ entry` / `Supersede note:`)
    or adds a `Superseded by <timestamp>` marker. `.agents/scripts/check_audit_log.py` rejects any entry containing
    `"not completed"` without an explicit supersede marker or supersede entry at pre-commit and in CI.
- **If an audit opens a harness pull request**, it must finish ready for review (`isDraft: false`) with green CI before
  reporting done (either opened non-draft after local checks pass, or promoted via `gh pr ready` once CI completes);
  never leave a green audit PR in draft.

The main orchestrator passes the ranked suggestions to the maintainer. It does not start work on a suggestion without
the usual priority order or the maintainer's word.

## Coordinator failure ledger

The audit also reads `.agents/ledger/coordinator-failures.jsonl` and flags repeats (the same category recurring, or a
rule already recorded being broken again) as high-priority issues.
