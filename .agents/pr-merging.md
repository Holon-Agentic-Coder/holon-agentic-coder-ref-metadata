# PR Merging — Human-Only

The absolute rule that agents never merge a PR into `main`, what to do instead, and the post-merge protocol. Moved
verbatim from `AGENTS.md`.

---

## 🔒 PR Merging — Human-Only

> [!CAUTION] **Agents MUST NEVER merge a Pull Request that targets `main`.** This is an absolute, non-negotiable
> constraint. Merging into `main` is exclusively the human maintainer's responsibility. PRs into any other branch are
> covered by the maintainer ruling below.

The following actions are **strictly forbidden** for all agents at all times, regardless of context, user request
phrasing, or skill instructions:

- Running `gh pr merge` (with any flags: `--squash`, `--rebase`, `--merge`, `--auto`, `--delete-branch`, etc.).
- Running `gh pr merge --auto` or any command that enables auto-merge on a PR.
- Calling GitHub API endpoints (`gh api`) to merge, auto-merge, or queue a PR.
- Enabling repository settings that trigger automatic merging (`allow_auto_merge: true` via `gh repo edit` or any other
  method).
- Adding a PR to the merge queue by any means.

**Maintainer ruling (2026-11-09): only a PR that targets `main` is human-only.** A PR whose base branch is **not**
`main` (nor the repository's default branch) may be merged **autonomously**, by the Holon flow engine or by an agent:
for example a sub-intent PR into its plan branch. Before merging, verify immediately beforehand that the PR's
`baseRefName` is not `main` or the default branch (refuse otherwise), that its consensus review is approved, that its
calibration report is included, that CI is green, that it is mergeable and, for a flow-engine change, that the affected
suite ran under the review environment with the result recorded (holon-agentic-coder#1227). Prefer a merge commit, so
the branch's commits stay ancestors of the base. Auto-merge, the merge queue and `gh repo edit` settings that merge on
their own stay prohibited. **Everything else in this section applies unchanged to a PR that targets `main`**, including
the combined PR from a decomposed plan's branch into `main`.

**What agents must do instead:**

After the pr-reviewer ensemble consensus review is approved and posted to GitHub, the agent MUST stop all GitHub-facing
PR activity (no further `gh pr` writes of any kind). On a PR the Holon flow drove it then runs stage 5
(`holon calibrate <execution_branch>`) itself before requesting the merge, per "Ordering of the merge boundary" above:
it creates and pushes the `/calibrated` branch, merges or fast-forwards the calibration commit into the PR head
execution branch (`.../_`) so the calibration report is included in the PR diff, pushes the updated PR branch to
`origin`, runs `uv run python .agents/scripts/pr_readiness.py <pr_url>` to generate the fixed per-head readiness block
(head SHA, review verdict, Stage 5 calibration state, and CI table), and pastes that block when reporting: never report
a PR as merge-ready if the script's first line says `not ready:` (for example `not ready: CI pending` or
`not ready: Stage 5 calibration missing`). Once `pr_readiness.py` prints `READY:`, and if the PR carries an on-hold
comment from a halt, first post
`Ready to merge: approved by consensus review, calibrated, CI green and MERGEABLE/CLEAN on head <short sha>. This supersedes the earlier on-hold comment.`
(keep the on-hold comment; maintainer, 2026-12-09), then report:

> ✅ **PR #N is approved.** The 3-agent ensemble consensus review has been posted to GitHub and Stage 5 calibration has
> been completed and included in the PR. Please review and merge it manually at `<pr_url>` when you are ready; merging
> before stage 5 (`holon calibrate`) has run destroys the `E-...` branch that calibration reads.

**Only an independently verified head is ready** (maintainer, 2026-12-26): a target PR is ready only when a comment
names its current head SHA as independently verified against the acceptance criteria. Holon's own
`Hold Cleared — Ready for Merge` comment is not that. An engine comment that claims readiness earlier is marked
`Not valid` by the slot orchestrator at once, naming the head, and the PR stays a draft. _Why_: the engine claims
readiness before the independent acceptance check is done. This holds until the engine fix (filed with the `hac#2218`
work) is installed. With that fix the engine exits 4 for a finished flow held in draft. The wrapper reads this as
success: it exits 0, records status `awaiting_independent_check` in the state file and the run row, and starts no retry.
Its own exit code 4 still means only a connectivity outage. Start the independent check for such a flow; do not resume
it. Before running `gh pr ready` on any PR, the independent acceptance check also verifies that the PR title is
intention-revealing (not a slot slug like `feat(agy): 4 c2356` or a bare card number); `pr_readiness.py` refuses
readiness when it is not.

**Harness pull requests start as drafts** (2026-12-26): a harness pull request is opened as a draft and marked ready
only when its CI is green and the slot orchestrator has said it is checked, because meta#638 was open as ready, was
merged while its check was still running, and the check then failed and turned `main` red.

**Batch readiness: combined check (holon-agentic-coder-ref-metadata#248).** Each PR green on its own base does not make
a batch green: on 2026-12-05 sibling PRs broke `main` in both targets (a path-keyed ratchet allowance against a moved
file; a test importing a module a sibling deleted). Whenever two or more PRs on one target are ready at once, and before
any merge sweep, run the batch form of the readiness script, which merges every ready PR onto `origin/main` in a scratch
worktree (plumbing merges, no hooks, removed afterwards) and runs the target's unit and integration suites there:

```bash
uv run python .agents/scripts/pr_readiness.py <pr> <pr> ... --repo <owner>/<target>
```

Report the batch ready only when the last line reads `BATCH READY:`. A `batch not ready:` line names the PR whose
addition turns the suites red (bisected over the batch order), the PR that does not merge, or
`origin/main itself is red`; fix that PR (a resume or fix flow on top of the others) before reporting any PR of the
batch to the maintainer. The suites do not run whole on the host: only the test files affected by files that more than
one side of the merge touches (two of the PRs, or a PR and `main` since its fork) run, at most 20, with `-n 2`, `nice`
and a test slot, never those below an `e2e` folder. Every PR of the batch has to share a file with another PR or with
`main`, and have a test affected by it. Otherwise, or when the selection is too large or cannot be measured, no slot
frees or no selected test passes, the line reads
`batch not ready: ... merge clean, combined tests not run: <reason>, CI on the pull request decides` and the row's
verdict is `not-run`. A `not-run` PR is decided as a single PR is: by its own green CI and the clean merge with `main`.
`--verify-sweep` still holds a list of two or more such PRs. The check fails closed: an unknown target, a PR head that
moved since its readiness line, or any git failure is `batch not ready`. A single PR may run the same check with
`--combined`. Every batch verdict, ready or not, is appended to `.agents/ledger/batch-readiness.jsonl` (repo, PR numbers
and heads, base SHA, verdict, clock-read `recorded_at`); rows are appended at run time in the main checkout (`main` is
protected, so the writers cannot commit in place) and `post-pr-merge` Step 6 lands them with
`uv run python .agents/scripts/batch_readiness_commit.py` (worktree, `harness_commit.py`, PR, then the checkout is
restored), so the sweep stays auditable and no run leaves the checkout dirty.

Before recommending any multi-PR merge list to the maintainer, enforce the recorded gate:

```bash
uv run python .agents/scripts/pr_readiness.py <pr> <pr> ... --repo <owner>/<target> --verify-sweep
```

It exits zero (`SWEEP VERIFIED`) only when every PR in the list is covered by a `BATCH READY` row on the current
`origin/main` head SHA and exact PR head SHAs. If any PR is flagged `not-ready` or uncovered, it exits non-zero and
separates the `Safe BATCH READY subset` from `Held / excluded` PRs; never include held or uncovered PRs in the
maintainer's merge sweep. The one exception: a single PR whose row is `not-run` passes when it is ready on its own.

Branch and worktree cleanup (removal of feature branch worktrees, pruning tracking refs) must only be performed
**after** the human confirms the merge has completed, or when the user explicitly requests cleanup.

**Dependency records (maintainer, 2026-12-25).** Opening, pausing, resuming and merging a PR update both sides in the
same step; after a merge, strike the entry on every issue and PR the merge unblocks
([coordination.md](coordination.md#dependencies-on-the-issue-and-the-pull-request)).

**Post-Merge Protocol (target repository PRs only).** When an agent detects that a **target repository** PR
(`holon-agentic-coder` or `holon-coherence`) it drove or tracked has been merged (the human says so, a merge watcher or
`pr_merged` event fires, or `gh pr view` shows `MERGED`), it MUST, without waiting for a further instruction — harness
PRs are exempt: harness branches are the operational logbook and their merge to `main` is an infrequent maintainer
checkpoint needing no reaction:

1. **Update the issues**: comment on the issue(s) the PR delivered with a summary (PR number, merge commit, review id,
   calibration commit and EV predicted vs actual), confirm the acceptance criteria are already ticked (the slot
   orchestrator ticks them while the card is `In review`, see below; tick any the merged diff delivers that are
   missing), and refresh any related issues the merge unblocks or supersedes.
2. **Update Project #2**: move the card to `Done` once every acceptance criterion is verified, and read the next work
   item from the top of the `Ready` column on GitHub Project #2.
3. **Backfill open flow slots (never past the slot cap or the
   [In progress limit](coordination.md#finish-started-work-before-starting-more))**: after updating issues, first resume
   parked flows unblocked by this merge from their checkpoint (they take free slots ahead of new issues; parked flows do
   not count toward the cap; maintainer, 2026-11-26). Then, while a slot is free, automatically pick up and launch the
   highest-priority card in the `Ready` column (honouring `blocked_by`, solo-sweep rules, and pairwise-disjoint touch
   sets with active flows; at most one issue touching a shared hotspot such as `flow.py` or `cli.py` per repository
   unless explicitly allowed) via `holon-flow` in a background subagent. Report both the post-merge summary and the
   newly launched flow (or explain why no eligible issue could start).
4. **Self-improvement audit**: after each merge, count the pull requests merged into `main` of both target repositories
   since the newest entry in `docs/self-improvement-audits.md`. When the count reaches five, launch the self-improvement
   audit subagent per [self-improvement-audit.md](self-improvement-audit.md).

---

**Post-merge steps run through the `post-pr-merge` skill** (maintainer, 2026-11-13): on any detected target-repository
merge, invoke the skill in a dedicated lowest-tier subagent (tier per [model-tiers.md](model-tiers.md)), passing it the
PR facts (repo, number, merge commit, review id, flow worktree, calibration report path), and verify its report. Never
run the post-merge steps inline.

## Merge queue disabled (maintainer, 2026-12-14)

The GitHub merge queue is disabled on purpose on both target repositories; the maintainer merges a PR directly once
checks are green and the PR is MERGEABLE/CLEAN and not draft.

- **What was removed**: the `merge_queue` rule on ruleset `main` of `holon-agentic-coder` (12665348, hac#1389) and of
  `holon-coherence` (23978119, coh#322), both edited on 2026-12-14. The rules `deletion`, `required_linear_history`,
  `pull_request` and `non_fast_forward` stay (plus `copilot_code_review` and `code_quality` on HAC), and the separate
  rulesets `main required status checks` (HAC 29140381, 13 checks; coherence 29140384) stay active with
  `strict_required_status_checks_policy: false`. The harness repository never had a merge queue. Dormant `merge_group`
  workflow triggers were left in place so re-enabling stays cheap.
- **Why (recorded in hac#1389 and coh#322)**: the queue was latency and runner cost without matching safety. Queue wait
  averaged 9.8-12.8 min per PR (all-time 12.5 min) and re-ran the whole 18-job matrix, macOS included, on `merge_group`,
  roughly doubling Actions minutes and amplifying macOS capacity cancellations (the 2026-12-10 audit saw a queue head
  starve for macOS runners and a median 69.6 min wait; coh#321 had tried head-only macOS runs and HEADGREEN grouping
  first). Revert rate was 0 of 50 and CI flake rate 0 of 588, because concurrent flows already hold disjoint touch sets
  at Stage 3 admission, every PR passes all required checks on its final calibrated head, and push CI on `main` after
  the merge catches any cross-PR interaction.
- **What replaces it**: direct merge by the maintainer after green required checks, then post-merge on the push CI
  result of `main`. Agents still never merge into `main`, never enable auto-merge and never touch queue settings.
- **Re-enable criterion**: only if merge concurrency grows until post-merge semantic interactions occur on `main`, and
  then as a lightweight Ubuntu-only queue. Ruleset edits stay with the maintainer.
- **Consequences for the harness**: queue states (`isInMergeQueue`) are always false, queue length is always 0, and
  "merge-queue wait" in audits is the maintainer's ready-to-merge wait only. The merge-queue watcher still reports
  merged PRs and runs post-merge (see below).

## Merge-queue watcher (maintainer, 2026-12-10)

The watcher keeps its name although the queue is disabled (above). Post-merge never waits for the maintainer to say PRs
merged or for the main orchestrator. A merge-queue watcher always runs:

- **Who**: one dedicated lowest-tier subagent (name `merge-queue-watcher`), started by the main orchestrator at session
  start and restarted whenever it stops
  ([coordination.md](coordination.md#7a-merges-never-hold-flow-slots-maintainer-2026-12-10)).
- **Push, no timer**: run `uv run python .agents/scripts/merge_queue_watcher.py` in the background. One
  `gh event listen` per open PR reports the merge. It looks once at the start, when a listener attaches again or ends,
  and when a new PR is announced ([push first](coordination.md#push-first)); after a failed look it tries again with
  growing pauses. `--interval <s>` is the old polling, `--once` one look. The look: read-only GraphQL via `gh` on
  `holon-agentic-coder`, `holon-coherence` and the harness lists PRs merged into `main` by `mergedAt` with cursor
  pagination since the last handled merge (state kept outside the tracked tree in
  `.subagent/merge_queue_watcher_state.json`) and counts each repo's merge-queue length (always 0 while the queue is
  disabled).
- **Handover by a queue file, never by a process end**: the watcher keeps running and writes each merge into
  `.subagent/merges_to_handle.json` before it reports it. Handlers wait with
  `uv run python .agents/scripts/merge_handover.py --wait` (ends as soon as an entry waits, at once if one was left),
  take entries with `--take-all --by <name>` or `--take <repo>#<N> --by <name>`, and report them with
  `--done <repo>#<N>` when the post-merge steps are finished. `--put-back <repo>#<N>` frees an entry whose handler has
  died. An entry that nobody took for 2 minutes, or that is not reported done 30 minutes after it was taken, is a
  stoppage of kind `merge-untaken`, read from the file without asking GitHub. Run the watcher in the root checkout. Do
  not use `--until-merge` for this. While listening the watcher only queues, also with `--apply`: the handler does the
  steps. A merge of the harness repository is always only queued. _Why_: on 2026-12-29 the watcher ended at each merge;
  seven PRs merged within 100 s, five were seen by nobody until an alarm 7 minutes later. On 2026-12-30 it waited for
  the CI of `main` for one merge and queued the next two 3 minutes late.
- **No fast-forward under a live flow**: the installed `holon` runs out of the target's `main` worktree. While a flow,
  wrapper, lease, container or lasting `holon watch-slots` run lives on this host, or one of them cannot be read,
  `sync_main.py` leaves the `main` worktree of a target as it is, names what lives (`POSTPONED`) and exits 4. Keep the
  queue entry open, note it with `merge_handover.py --postpone <repo>#<N>` and run it again when nothing lives, directly
  before the installation. A noted entry is no stoppage while a flow lives and is one as soon as none does; when that
  cannot be read, 30 minutes after the note.
- **Batch**: every PR merged since the last look is one batch per repo; each PR is reported once, also after a restart;
  run the `post-pr-merge` skill once per batch at once (in its own lowest-tier subagent, or inline when the watcher is
  itself that subagent), passing the PR facts.
- **Ticks before merge** (maintainer, 2026-12-17; confirmed 2026-12-23 on hac#1406, superseding its 2026-12-15 wording);
  engine home hac#1502: A card moves to `In review` when its flow reports the PR ready, even when only some acceptance
  criteria are met, provided every acceptance criterion has been verified against the PR diff (each met one ticked with
  a comment citing PR + head SHA), every unmet one is named with why this PR cannot meet it and where it will be
  delivered, and deliberate slices live on child cards (the parent keeps the full `## Acceptance`). `Done` still
  requires every acceptance criterion ticked and verified, the change merged to `main` and CI green. The slot
  orchestrator ticks before moving the card, because a merged PR's `Closes #N` sends it straight to `Done`. The issue
  body starts with a `## Pull request` section (full PR URL + head SHA, kept current). All acceptance criteria met: PR
  body `Closes #N`. Otherwise the section says `Partial: N of M acceptance criteria met` (legacy `boxes met` still
  accepted) with, per unmet criterion, why this PR cannot meet it and where it will be delivered (follow-up slice/flow
  or post-merge step), the PR body says `Refs #N` (merging does not close it) and repeats the reason, and the same text
  is posted as an issue comment. Post-merge then only confirms the ticks. A deliberate slice is not a partial on one
  card: it runs on a child card whose PR says `Closes #<child>` and `Refs #<parent>` (see
  [Parent and child cards](#parent-and-child-cards-for-slices-maintainer-2026-12-18)), and the parent's
  `## Pull request` section is not required.
- **The independent check uses the launch list** (maintainer, 2026-12-26): the PR is checked against the criteria as
  they stood when the flow started. A new finding gets its own card, unless the PR makes something worse than on `main`,
  breaks a hard rule or misses a listed criterion; a criterion may be made clearer, never wider. See
  [coordination.md](coordination.md#acceptance-criteria-are-final-at-launch).
- **Ready-PR drift check**: after each batch the watcher also runs
  `uv run python .agents/scripts/check_ready_prs_in_review.py --json` (read-only); it exits 1 for each open non-draft
  MERGEABLE/CLEAN PR whose linked issue (`Closes`/`Refs #N`) is not `In review`, lacks a `## Pull request` section
  naming the PR URL, or (with `Refs` or any unticked acceptance criterion) lacks a `Partial:` line with a reason per
  unmet criterion; unticked acceptance criteria alone never fail it. A linked issue that is a parent (has sub-issues) is
  skipped; its child is checked as a normal `Closes` card. The main orchestrator has each fixed at once (PRs with no
  linked issue are skipped).
- **Comment acceptance criteria count (maintainer, 2026-12-17)**: every `- [ ]` / `N. [ ]` item in an issue comment
  (audit, verification, maintainer or re-scope comments) is an acceptance criterion like a body acceptance criterion:
  verify and tick it by editing the comment (`gh api -X PATCH repos/<o>/<r>/issues/comments/<id>`, appending the
  evidence), or mark it `- [x] ~~<text>~~ superseded by <decision/PR>`; copy a comment-added criterion into the body's
  `## Acceptance`. A closed issue (not not-planned) never has an unticked comment acceptance criterion
  (`check_board_invariants.py` `closed-issue-comment-acceptance`); `check_ready_prs_in_review.py` counts comment
  acceptance criteria toward the `Partial:` line.
- **Issue close vs note**: close an issue only when every Acceptance item is delivered; a multi-slice issue is a parent
  with child cards (below) and is never reopened by a slice merge; a legacy single-card partial (not yet converted)
  whose slice merged (partial PR: `Refs #N`, `Partial: N of M acceptance criteria met`) gets a comment naming the PR and
  what remains, and is reopened if the merge closed it, labelled `unmet-acceptance` with its card at the top of
  `In progress` (next slice drafted or launching) or `Ready` otherwise (maintainer, 2026-12-17; drift rule
  `partial-merge-unmet-acceptance` in `check_board_invariants.py`) (a closed issue is always in `Done`, an open one
  never is).
- **Ledger promotion**: after each batch the post-merge run also executes `ledger_promotion.py` for that repo (see
  [Step 1e](skills/post_pr_merge/SKILL.md)): when no `holon-ledger-promote/*` PR is open and pending fragments exist, it
  opens one ledger-only promotion PR with the operator's `gh` login. This is the only PR the watcher opens; it never
  merges it or enables auto-merge.
- **Prune scope**: only the merged flows' worktrees and branches (`post_merge_prune.py --pr <N> ... --no-sweep`); never
  another flow's worktree, checkpoint or files.
- **Commit**: harness updates through `uv run python .agents/scripts/harness_commit.py "<message>" <paths...>` only.
- **Never**: merge, enqueue, dequeue, comment on or label a PR (the promotion PR above is the one exception to opening
  none), or launch flows; backfill stays with the main orchestrator.
- **Report**: right after `merge_handover.py --take` (or `--take-all`), **before** waiting on `main` CI,
  `merge-queue-watcher` sends an immediate one-line intake message to the main orchestrator:
  `merge intake: <repo>#<N> (<sha>) taken; verifying main CI and post-merge`. After a harness merge passes `main` CI,
  fast-forward the clean root checkout (`git pull --ff-only origin main`) so live watchers pick up the updated scripts.
  When the batch finishes, send one dense line to the main orchestrator per batch (repo, PRs, merge commits, issues
  closed or noted, worktrees pruned) plus each look's queue length per repo; a queue length that rises across three
  looks is reported as such.
- **Live state before reporting**: never report a PR as ready or waiting for merge from memory without reading live
  `gh pr list` or `merge_handover.py --list` first (`CF-0380`).
- **Session-start check**: `uv run python .agents/scripts/merge_queue_watcher.py --status` exits non-zero when the
  process of the watcher has ended or an open PR has had no attached listener for 3 minutes. With the old `--interval`
  way it exits non-zero when the last poll is older than 10 minutes (600 s).

## Parent and child cards for slices (maintainer, 2026-12-18)

Deliberate partial slices stop living on one card. The card tree mirrors the intent tree (fractal intent framework): the
parent card is the parent intent's full acceptance, each child card is the slice intent (child sub-intent) and holds a
slice of the parent's acceptance criteria.

- **Parent**: keeps the full `## Acceptance`, stays OPEN until every acceptance criterion is delivered, is never
  launched. Each acceptance criterion is annotated `- [ ] <text> (slice: <repo>#<child>)` and ticked when that child's
  PR merges, with a resolution comment citing child, PR and merge commit. It closes when every acceptance criterion is
  ticked.
- **Child**: a GitHub sub-issue of the parent, created by the drafter WHEN it cuts the slice (never pre-split
  speculatively), holding only that slice's acceptance criteria copied verbatim, with the parent's `type:` and
  `priority:` labels and Priority field, on Project #2. The flow runs with `--issue <child>`; the PR says
  `Closes #<child>` and `Refs #<parent>`; the child follows the normal definition of done and goes to `Done` on merge.
- **Unmeetable acceptance criteria** (post-merge measurements, maintainer-run actions) get their own child of
  `type:task`, so they are visible instead of silently blocking the parent.
- **Progress**: Project #2 already has the built-in "Sub-issues progress" field (and "Parent issue"); show it on the
  board view, together with the annotated acceptance criteria.
- **Board**: a parent with an open child sits in `Backlog`, because its children carry the work and "Sub-issues
  progress" shows it (checked by `parent-in-progress`); with undelivered acceptance criteria and no open child it sits
  at the TOP of `Ready`. Drafters draft the next child from parents with undelivered acceptance criteria before touching
  untouched cards. Post-merge of a child PR: close the child and move it to `Done`, tick the parent's acceptance
  criterion/criteria, set the parent's column, and close the parent when all acceptance criteria are ticked.
- **`unmet-acceptance`** is a pure failure signal: only for a merged PR that said `Closes` and did not deliver every
  acceptance criterion of ITS card. A parent with remaining slices never carries it.
- **Compatibility**: existing single-card partials (`Refs #N`, `Partial: N of M acceptance criteria met` / legacy
  `boxes met`, label `unmet-acceptance`) stay valid until converted; the checks accept both shapes and the old shape
  retires in a later slice.
- **Checks**: `check_board_invariants.py` rules `parent-complete-open` (every child closed and every acceptance
  criterion ticked, yet the parent is OPEN) and `open-child-closed-parent`; `partial-merge-unmet-acceptance` skips
  parents; `check_ready_prs_in_review.py` skips a parent linked by `Refs`.
- **HAC home**: the engine should create and close child cards itself when it slices (hac#1561, under
  holon-agentic-coder-ref-metadata#353); `Closes` on the child also makes the engine's Refs-versus-Closes choice from
  the coverage file (hac#1502) unnecessary for sliced work.
