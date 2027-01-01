# Agent Landing Page & Entrypoint

> [!NOTE] **Bootstrapping Harness Intent** This repository is a temporary control plane and metadata store. It will only
> be used until the bootstrap process for
> [holon-agentic-coder](https://github.com/Holon-Agentic-Coder/holon-agentic-coder) is fully completed. Until that
> repository is fully bootstrapped, it does not possess enough autonomous power to develop or maintain itself. This
> repository serves as the external harness to bridge that gap.

Welcome, Agent. This document is your starting point for operating within this workspace. Read this document in its
entirety before performing any operations or modifying any code.

---

## 🧭 Which orchestrator are you?

- **Main orchestrator** (you talk with the maintainer): you own card order, conflicts between slots, launches and
  relaunches and the maintainer's decisions. You never investigate or do flow or pull request work inline.
- **Slot orchestrator** (your brief names one card): you own that card's flow, pull request and card from launch to
  merge. You never work on another card, and you report only ready, stuck or needs a decision.
- **Any other subagent** is neither: do what your brief says.

The one definition: [two orchestrators](.agents/coordination.md#two-orchestrators).

---

## 🎯 Quick Navigation

- [README.md](README.md) - Architecture and overview.
- [docs/delivery-recovery-plan.md](docs/delivery-recovery-plan.md) - The plan the main orchestrator works to now.
- [.agents/instructions.md](.agents/instructions.md) - Operating principles.
- [.agents/rules.md](.agents/rules.md) - Coding standards, file handling, sandbox.
- [.agents/workflows.md](.agents/workflows.md) - Task cycle, issues, git, PRs.
- [.agents/submodules.md](.agents/submodules.md) - Submodules and embedded repositories.
- [.agents/coordination.md](.agents/coordination.md) - Delegation and peer coordination.
- [.agents/model-tiers.md](.agents/model-tiers.md) - Model tiers; skills name a tier, never a model.
- [.agents/holon-flow.md](.agents/holon-flow.md) - The 5-stage Holon flow and `holon flow`.
- [.agents/worktrees-and-git.md](.agents/worktrees-and-git.md) - Worktrees, naming, formatting, squash rules.
- [.agents/pr-merging.md](.agents/pr-merging.md) - Human-only PR merging, post-merge protocol.
- [.agents/engineering-rules.md](.agents/engineering-rules.md) - Benchmarks, tokens, isolation, tests, ledgers.
- [.agents/subagents.md](.agents/subagents.md) - Subagent invocation; AGY, pi-native (`pi-subagents` expected), and
  CLI-only runtimes.
- [.agents/self-improvement-audit.md](.agents/self-improvement-audit.md) - Self-improvement audit at session start and
  every fifth merge.
- [.agents/skills/](.agents/skills/) - Project-specific agent skills.
- [.agents/skills/prioritise_issues/SKILL.md](.agents/skills/prioritise_issues/SKILL.md) - Triage and rank open issues
  across the three repositories (`prioritise-issues`).
- [.agents/skills/clean_branches/SKILL.md](.agents/skills/clean_branches/SKILL.md) - Prune merged and stale branches and
  worktrees (`clean-branches`).
- [.agents/skills/unblock_cards_and_pr/SKILL.md](.agents/skills/unblock_cards_and_pr/SKILL.md) - Status of blocked cards
  and open PRs, why each is blocked and what unblocks it; report only (`unblock-cards-and-pr`).
- [todo/](todo/) - Git-ignored scratchpad for local notes; never committed.

---

## ⚖️ Hard Rules (every task)

These apply to every task. Each links to the file that holds the full rule.

- **Holon CLI is the sole flow entry point**: objective (maintainer, 2026-12-17): the installed `holon` CLI becomes the
  only way flows are dispatched, so the bootstrap exercises `holon` itself; the epic is
  `holon-agentic-coder-ref-metadata#353`. Interim rule: until that epic closes, `holon flow` alone cannot run flows, so
  keep launching, resuming and supervising through `run_holon_flow.py` and use `holon intent-check`, `admission-check`,
  `launch-check`, `watch-slots`, `flow-watchdog`, `watch-merges` and `doctor` wherever they already do the job. Never
  add a new wrapper-only capability: a missing capability is filed as a `holon-agentic-coder` issue under the epic. Once
  the epic closes, agents use `holon` for every flow operation and never run the wrapper. See
  [holon-flow.md](.agents/holon-flow.md#holon-cli-is-the-sole-flow-entry-point).
- **Never re-cut; amend the intent** (general principle; maintainer, 2026-12-18: "don't recut any intent from now on,
  amend the intent for all cards"; "recutting just doubles up on effort wasting tokens"): a flow is never re-cut, for
  any card. Every halt, park or refused resume continues on the existing branch and PR. When the intent needs changing
  (scope, an excluded file the change needs, a missing field such as `module_budget_change`), edit the git-ignored
  intent and resume from the halted stage with `holon flow ... --amend-intent`, launched through
  `run_holon_flow.py --checkpoint <checkpoint> --amend-intent` (`holon-agentic-coder#1604`). `--accept-resume-failure`
  values need the maintainer's approval per flow. If the engine refuses an amended resume, park the flow with its PR
  kept as an on-hold draft, report it and file an engine issue (`holon-agentic-coder#1514`); never re-cut. Reasons:
  [holon-flow.md](.agents/holon-flow.md#never-re-cut-amend-the-intent).
- **A stoppage comes first** (maintainer, 2026-12-29: "any stoppages in the flow. These should be picked up as the first
  priority"): stopped work without a handler is picked up before any other work, ahead of `unmet-acceptance`, unblocking
  and new cards. `uv run python .agents/scripts/stoppages.py --once` lists it, `--take <card> --by <name>` records who
  handles it, and `launch_readiness.py` refuses other cards until then. See
  [coordination.md](.agents/coordination.md#a-stoppage-is-picked-up-before-any-other-work).
- **Finish started work before starting more** (maintainer, 2026-12-24: "the delivery efficiency principals are we pick
  up unmet criteria first / we pick up work that unblocks blocked work / we limit the number of in progress to the
  number of slots"): (1) unmet acceptance criteria are picked first; (2) then work that unblocks blocked work; (3) the
  number of cards In progress never exceeds the number of slots (see "Flow concurrency & merge backfill"). At the limit
  no card enters In progress, so a free slot idles, and an idle slot is preferred to a new card. A card is In progress
  while it has a running flow, an open PR not yet In review (on hold included) or an active measurement or harness edit.
  This rule overrides any older wording about busy slots or backfill. On top of that limit come hand-written fixes for
  small causes, at most 3 `holon-agentic-coder` PRs of this kind at a time (maintainer, 2026-12-26). See
  [coordination.md](.agents/coordination.md#finish-started-work-before-starting-more).
- **Unblock the original card first** (general principle; maintainer, 2026-12-18: "when things are blocked we should be
  creating new cards and put all our effort into unblocking the original issue ... we should try to finish as many
  original cards without picking up other cards even though that may seem more efficient use of llm"): a blocked card
  gets a `## Blocked` section at the top of its body naming the exact blocker, why it blocks and what unblocks it (kept,
  struck through, after the block clears). Every blocker that work can remove becomes a NEW unblocking card at once
  (child or linked card, with a GitHub "blocked by" dependency from the original), picked right after `unmet-acceptance`
  cards and ahead of every new card; all available effort goes into it until the original is unblocked. A blocker only
  the maintainer can clear becomes a `type:task` card naming the decision, and is reported. Full rule:
  [coordination.md](.agents/coordination.md#unblock-the-original-card-first).
- **Dependencies on the issue and the PR** (maintainer, 2026-12-25: "the dependencies and blocked by should be
  documented on the issue and the pr"): every blocker is recorded on the blocked issue (`## Blocked` and GitHub "blocked
  by"), on the blocker (`Blocks:`) and in the `## Dependencies` block of every open PR of both, updated in the same step
  as each change. Full rule: [coordination.md](.agents/coordination.md#dependencies-on-the-issue-and-the-pull-request).
- **Acceptance criteria are final at launch** (maintainer, 2026-12-26): for all cards and flows, (a) each criterion
  names the real command or entry point and at least one failure case, and lists the places instead of "everywhere"; (b)
  before the launch the drafter reads the merged code, names the counterexamples an independent checker would try and
  puts them in the criteria; (c) the list is final when the flow starts: a later finding gets its own card, unless the
  PR makes something worse than on `main`, breaks a hard rule or misses a listed criterion; a criterion may later be
  made clearer, never wider. Full rule:
  [coordination.md](.agents/coordination.md#acceptance-criteria-are-final-at-launch).
- **Slow flows are inspected by hand** (maintainer, 2026-12-26): a flow enters the register at its first slow sign (4 h
  since first start, 60 min in review without new code, stopped twice, 30 min without a log line, CI red three times).
  Inspect it at once, write cause and action on its card, never stop it for this, and name slow flows first. Full rule:
  [coordination.md](.agents/coordination.md#slow-flows).
- **No flow and no slot slips through** (maintainer, 2026-12-26): keep `slot_guard.py` running, answer its alarm in the
  same turn and count a start only at the first stage line, because a refused start once passed as running until it was
  found by chance. See [coordination.md](.agents/coordination.md#no-flow-and-no-slot-slips-through).
- **Work to the delivery recovery plan** (maintainer, 2026-12-26): the main orchestrator works to
  [docs/delivery-recovery-plan.md](docs/delivery-recovery-plan.md) and updates its measures once a day.
- **Sole change path**: every change to `holon-agentic-coder` or `holon-coherence` is produced by the 5-stage Holon
  flow, driven with `holon flow <intent.json>`; never hand-patch a target repository outside it. The harness files in
  this repository (`.agents/`, `AGENTS.md`) stay directly editable. Two exceptions: a hand-written fix for a
  [small cause](.agents/coordination.md#small-causes-are-fixed-by-hand) of a stop and, until `hac#2212` is installed, a
  stopped flow's own
  [saved fix](.agents/holon-flow.md#putting-in-a-saved-resolver-patch-by-hand-until-hac2212-is-installed), each under
  the conditions there and each noted with why it was done by hand and what makes that unnecessary next time. See
  [holon-flow.md](.agents/holon-flow.md).
- **Git safety in every subagent brief**: never `git stash`, `--no-verify`, `git add -A` or `git add .`, never edit,
  build or measure in a `main` worktree, and clone a local repository only with `--no-hardlinks` or `--shared`; the
  standing preamble is in [subagents.md](.agents/subagents.md#standing-git-safety-preamble).
- **Self-explaining code (invariant)**: no docstrings and no explanatory comments in any language; names carry the
  intent, and the only allowed comment is a `# why:` comment recording a reason the code cannot show (maintainer,
  2026-11-27). Every intent states it in its goal. See [rules.md](.agents/rules.md).
- **Never pass `--skip-review`** (to `holon flow` or any wrapper). No case needs it (maintainer, 2026-11-21); if Stage 4
  fails or stalls, halt and report instead of bypassing review. See [holon-flow.md](.agents/holon-flow.md).
- **Default Holon coding model**: use `antigravity-agent` with `gemini-4-neon` for all Holon coding tasks until tokens
  run out, then fall back to `gemini-4-carbon` $\rightarrow$ `gemini-4-hydrogen` (maintainer, 2026-11-24; ladder
  corrected to match the code, maintainer, 2026-12-19). See [holon-flow.md](.agents/holon-flow.md).
- **Drafters never run the target's full test suite**: they write the intent (with work_item) and targeted tests only,
  never a prototype worktree, `proto-*` branch or prototype patch: they read the target read-only from `origin/main`
  (`git show origin/main:<path>`, `git grep <pat> origin/main`), scope exact repo-root-relative paths that exist there,
  and launch readiness runs --static-only; Stage 3 writes and tests the code, and CI on the PR is the full-suite check
  (maintainer, 2026-12-17; meta#374; 2026-12-26). See [coordination.md](.agents/coordination.md).
- **Never merge a PR that targets `main`**, enable auto-merge or use the merge queue; the human maintainer merges. Stop
  after consensus approval and calibration, and report. See [pr-merging.md](.agents/pr-merging.md).
- **Halted PRs revert to draft with takeover comment**: whenever a flow halts with an open PR, immediately revert it to
  draft (`gh pr ready --undo <pr>`) and post an on-hold comment referencing the PR taking over it once opened
  (maintainer, 2026-12-07; engine automation tracked in `holon-agentic-coder#1337`). Once such a PR is ready to merge
  (approved, calibrated, CI green, MERGEABLE/CLEAN, not draft), whoever reports it ready also posts a "Ready to merge"
  comment naming the head SHA and stating it supersedes the earlier on-hold comment; keep the on-hold comment for
  history (maintainer, 2026-12-09). No comment makes a PR ready unless it names the current head as
  [independently verified](.agents/pr-merging.md#-pr-merging--human-only). A flow is never re-cut (maintainer,
  2026-12-18): the halted PR stays the flow's PR and resumes on its branch after the intent is amended. When a PR is
  deprecated or superseded by a replacement PR, link both sides (the old PR gets a `"Superseded by <repo>#<new>"`
  comment with the new PR URL, and the new PR body says `"Supersedes <repo>#<old>"`) and **close every
  deprecated/superseded PR immediately** (`gh pr close <old> --comment "Superseded by <new PR URL>"`; never leave
  deprecated PRs open as drafts, and also verify none remain open during post-merge; maintainer, 2026-12-20; supersedes
  the 2026-12-17 "keep open as draft until merge" rule; automation tracked in `holon-agentic-coder#1477`). See
  [holon-flow.md](.agents/holon-flow.md).
- **One worktree per agent**, named for the flow or issue; the `main` worktrees are off-limits (never edit, stage,
  commit or build in them). Hand-authored harness branches: squash once at the very end, never over commits you did not
  author; never rewrite or force-push a flow branch. See [worktrees-and-git.md](.agents/worktrees-and-git.md).
- **Tests**: only `uv run pytest`; never `unittest`, bare `pytest` or a `PYTHONPATH` override. See
  [engineering-rules.md](.agents/engineering-rules.md).
- **No flow runs the full test suite** (maintainer, 2026-12-26: "from now on for all flow don't execute the full test
  suite"): none in any stage, with any agent; only CI on the pull request runs it. Every launch and resume passes
  `--targeted-execute-tests` and `--targeted-review-tests`. Every new or amended intent carries in `constraints`: "The
  plan and every step name only the test files the change affects; no step runs the complete unit test task, because CI
  on the pull request runs it." A PR is ready only when the ubuntu unit test step ran and passed at the head, or at an
  earlier head with the same code. An empty or `not_measured` test selection is a halt, never a reason to run
  everything. See [holon-flow.md](.agents/holon-flow.md#targeted-tests-are-the-default).
- **When a card enters `In review`** (maintainer, 2026-12-17; confirmed 2026-12-23 on hac#1406, superseding its
  2026-12-15 wording): A card moves to `In review` when its flow reports the PR ready, even when only some acceptance
  criteria are met, provided every acceptance criterion has been verified against the PR diff (each met one ticked with
  a comment citing PR + head SHA), every unmet one is named with why this PR cannot meet it and where it will be
  delivered, and deliberate slices live on child cards (the parent keeps the full `## Acceptance`). `Done` still
  requires every acceptance criterion ticked and verified, the change merged to `main` and CI green. See
  [pr-merging.md](.agents/pr-merging.md).
- **Definition of done**: `Done` means **all acceptance criteria are ticked off** (each one verified against the merged
  diff), the change is **merged to `main`**, **and** it is **verified** (CI green on the merged head). Never move a
  Project #2 card to `Done` or close the linked GitHub Issue while any acceptance criterion is unticked; reopen it,
  return the card to `Ready` and queue follow-up slices. (Terminology: always say **acceptance criteria**, never
  "boxes".) Acceptance criteria are ticked before merge (builds on hac#1406): until hac#1502 lands, when a flow reports
  its PR ready the slot orchestrator verifies and ticks them as above before moving the card to `In review`. The issue
  body then starts with a `## Pull request` section (full PR URL + head SHA, kept current; closing keywords alone are
  not enough); if every acceptance criterion is met the PR body says `Closes #N`; if not, the section says
  `Partial: N of M acceptance criteria met` (legacy `boxes met` still accepted) with each unmet criterion's reason and
  delivery point, the PR body says `Refs #N` and repeats the reason, and the same text is posted as an issue comment. A
  deliberate slice is not a partial on one card: it runs on a child card (see "Parent and child cards for slices").
  Drift check: `.agents/scripts/check_ready_prs_in_review.py`. Acceptance criteria also live in issue comments (audit or
  verification comments with `- [ ]` / `N. [ ]` items, maintainer-added criteria, re-scope comments; maintainer,
  2026-12-17): every one counts. Before a card moves to `In review` / `Done`, every acceptance criterion in the body AND
  in any comment is ticked and verified, or marked superseded by editing the comment to
  `- [x] ~~<text>~~ superseded by <decision/PR>`; a criterion added in a comment is copied into the body's
  `## Acceptance`, which stays the canonical list. A closed issue (not not-planned) never has an unticked acceptance
  criterion in its body or any comment (`check_board_invariants.py` `closed-issue-comment-acceptance`;
  `check_ready_prs_in_review.py` counts comment acceptance criteria like body acceptance criteria).
- **Issue state ↔ board column sync**: a `CLOSED` issue is always in `Done` and an `OPEN` issue never is. Project #2
  workflows enforce this (Item closed → `Done`, Auto-close issue on `Done`, Item reopened → `Ready`; maintainer,
  2026-12-17). A merged PR's `Closes #NNN` closes its issue even with acceptance criteria unticked, so post-merge
  reopens any issue whose acceptance criteria are not all ticked **and** verified against the merged diff, labels it
  `unmet-acceptance` and puts its card at the top of `Ready` (Sync with issue status can land a reopened card in
  `Backlog`; move it). A merged legacy single-card partial PR (`Refs #N`, `Partial: N of M acceptance criteria met`, not
  yet converted) leaves its issue OPEN with `unmet-acceptance` and its card at the top of `In progress` (next slice
  drafted or launching) or `Ready` otherwise, so the next free slot takes it first (maintainer, 2026-12-17); a merged
  child PR instead closes its child to `Done` and leaves the parent OPEN without that label (next rule); drift check:
  `check_board_invariants.py` rule `partial-merge-unmet-acceptance`. Never leave a closed issue outside `Done`, and
  never close one with an unverified acceptance criterion; tick each criterion with a resolution comment citing the PR
  and merge commit (normally already done while `In review`, so post-merge only confirms the ticks). Drift check and
  sync job: `holon-agentic-coder-ref-metadata#376`.
- **Parent and child cards for slices**: deliberate partial slices live on child cards, never on one card (maintainer,
  2026-12-18). The card tree mirrors the intent tree (fractal intent framework): parent card = the parent intent's full
  acceptance, child card = the slice intent (child sub-intent) holding a slice of the parent's acceptance criteria. The
  parent keeps the full `## Acceptance`, stays OPEN until every acceptance criterion is delivered and is never launched;
  each criterion reads `- [ ] <text> (slice: <repo>#<child>)` and is ticked when that child's PR merges. The child is a
  GitHub sub-issue created by the drafter when it cuts the slice (never pre-split), holds only that slice's acceptance
  criteria verbatim, copies the parent's `type:`/`priority:` labels and Priority field and sits on Project #2; the flow
  runs `--issue <child>` and the PR says `Closes #<child>` and `Refs #<parent>`. An acceptance criterion no PR can meet
  gets its own `type:task` child. A parent with an open child sits in `Backlog` (its children carry the work), with
  undelivered acceptance criteria and no open child at the top of `Ready`, and closes when every acceptance criterion is
  ticked; Project #2's "Sub-issues progress" field tracks it. Legacy single-card partials stay valid until converted.
  Full rule: [pr-merging.md](.agents/pr-merging.md#parent-and-child-cards-for-slices-maintainer-2026-12-18); drift
  checks: `check_board_invariants.py` rules `parent-complete-open`, `open-child-closed-parent`, `parent-in-progress`;
  HAC home hac#1561.

- **No status labels**: Never use `in-progress`, `done`, `ready`, `blocked`, or any other Project #2 column name as a
  GitHub Issue label. The board column is the single source of truth for workflow status; labels are for metadata
  (priority, type, area, component). Remove any stale status label when moving a card between columns.
- **Target repositories** never reference harness paths (`todo/`, `.agents/`); keep exactly three append-only ledgers
  (`intents`, `plans`, `executions`); no synthetic data for benchmarks; keep updates dense and token-cheap. See
  [engineering-rules.md](.agents/engineering-rules.md).
- **Clock-read UTC timestamps only**: every timestamp an agent writes (ledger rows, audit entries, checkpoints) comes
  from `date -u +%Y-%m-%dT%H:%M:%SZ` (or `datetime.now(timezone.utc)`) at write time; never typed, estimated, rounded,
  copied from another record or written as local time labelled `Z`. `.agents/scripts/check_failure_ledger.py` rejects
  future, malformed, misordered or post-commit values at commit and in CI. Never type a timestamp: run
  `uv run python .agents/scripts/stamp.py` (`now`, `ledger-append <category> ...`). See [rules.md](.agents/rules.md).
- **Single commit path** (harness branch): commit only through
  `uv run python .agents/scripts/harness_commit.py "<message>" <paths...>` (lock, empty index, prettier, staged-blob
  validation, commit, push); never `git add`/`git commit` by hand on the shared branch. See
  [workflows.md](.agents/workflows.md).
- **Format before commit**: `npx prettier --write "**/*.md"` in the harness; only changed files in a target worktree.
- **Subagents** follow [subagents.md](.agents/subagents.md) and the model tiers in
  [model-tiers.md](.agents/model-tiers.md); post-merge steps run through the `post-pr-merge` skill.
- **Skill-named delegation is authorization**: when a Holon skill, script, or workflow names a model tier for execution,
  invoking it is the operator's request to delegate; the agent must spawn the dedicated subagent (resolve the tier, then
  launch; when the probe cannot rank, the child inherits the active model and the report says so). Running the mandated
  task inline is forbidden unless the session roster has no subagent tool, and then the report must say so (maintainer,
  2026-12-15). See [subagents.md](.agents/subagents.md) and [model-tiers.md](.agents/model-tiers.md).
- **Flow concurrency & merge backfill**: there are **8 slots** in total, hosted or local alike, with no separate cap for
  either (`slot_keeper_queue.DEFAULT_CAP`; maintainer, 2026-12-24). The maintainer may order the number up or down at
  any time: an ordered change applies to that session unless they say it is permanent (`HOLON_FLOW_CAP` or
  `--max-concurrent-flows`), takes effect for the next launch and never stops a running flow (when shrinking, slots
  drain). Once a target-repo PR merges and `post-pr-merge` completes, launch the next card in the pick order that
  "Finish started work before starting more" admits (honouring `blocked_by`, solo-sweep rules, and disjoint touch sets).
  A blocked flow (Stage 3 overlap refusal or waiting on another flow's PR) does not hold a slot: park it (it still
  counts as In progress) and resume parked flows from their checkpoint ahead of new issues (maintainer, 2026-11-26).
  Every launcher shares the workspace-wide exclusive-create registry under `.subagent/flows/` (checked by
  `run_holon_flow.py` across all sessions and runtimes; waiting wrappers do not count against the cap, and
  timing-measurement flows take an exclusive host slot). See [coordination.md](.agents/coordination.md) and
  [pr-merging.md](.agents/pr-merging.md).
- **Unmet-acceptance cards first**: any card labelled `unmet-acceptance` (a pure failure signal since 2026-12-18: a
  merged `Closes` PR that did not deliver every acceptance criterion of ITS card, or a not-yet-converted legacy partial;
  never a parent with remaining slices) MUST be placed at the very top of its Project #2 column and picked up first
  ahead of all other queued, resumed, or new cards (subject only to hard file-overlap or solo-ratchet constraints;
  maintainer, 2026-12-15; decision `#1406`). See [coordination.md](.agents/coordination.md).
- **Finish more than you start**: always prioritise resuming and finishing existing in-flight, parked, or halted issues
  and PRs ahead of starting new issues. Never start a new issue while any existing in-flight, parked, or halted flow can
  be resumed, unblocked, or amended into an open slot. When a Holon flow breaks mid-lifecycle, manually kick off its
  resume on its existing branch and PR until all 5 stages complete, until the flow engine self-recovers automatically
  (maintainer, 2026-11-27). **Never re-cut (maintainer, 2026-12-18)**: every halt, park or refused resume continues on
  the existing branch and PR after the intent is amended; see the "Never re-cut; amend the intent" hard rule. Any card
  that has already been worked on counts as started and is picked up before an untouched card: a card with a drafted or
  launch-ready intent, an earlier flow attempt (worktree, checkpoint or closed PR), a parent card with undelivered
  acceptance criteria, a merged legacy partial slice (`unmet-acceptance`), or an open PR. The pick order is:
  `unmet-acceptance` cards and parents with undelivered acceptance criteria (drafted from for the next child), then
  unblocking cards for a blocked original card (see "Unblock the original card first"), then resumable or halted flows,
  then cards with a launch-ready intent, then cards with earlier attempts, and only then untouched cards; a drafter is
  never started for a new card while a launch-ready intent waits (maintainer, 2026-12-17). See
  [coordination.md](.agents/coordination.md).
- **Port harness learnings into HAC**: what the harness has learnt (coordinator-failure ledger rules, invariants and
  their checks, brief rules, readiness and coverage gates, the `.agents/` knowledge) is ported into the target
  repositories themselves when they are ready, as part of the bootstrapping hand-over; each harness audit finding and
  each new ledger rule notes the HAC home it should move to (maintainer, 2026-12-10). See
  [self-improvement-audit.md](.agents/self-improvement-audit.md).
- **Merges never hold slots**: waiting on a merge never holds a flow slot; only a file overlap with an open PR blocks an
  issue, every other issue the In progress limit admits is drafted and launched at once as the largest separately
  mergeable slice with the highest risk-adjusted EV per slot-hour (never the smallest; see "Self-improvement is
  ambitious"), and a drafter runs only while that limit admits another card and fewer than 3 drafted intents wait,
  following the pick order (maintainer, 2026-12-10; CF-0182; limited by "Finish started work before starting more",
  2026-12-24). See [coordination.md](.agents/coordination.md).
- **Push first** (maintainer, 2026-12-29: "look for `every` and change all mechanism to a push where you can"): whoever
  waits for something waits for its event, never for a timer that asks GitHub. A timer stays only where
  [timed-waits.json](.agents/timed-waits.json) says why no event exists, and after a failed read. See
  [coordination.md](.agents/coordination.md#push-first).
- **Merge-queue watcher** (the queue itself is disabled since 2026-12-14; the maintainer merges directly once checks are
  green and the PR is MERGEABLE/CLEAN): a low-tier watcher subagent always runs `merge_queue_watcher.py`, which GitHub
  wakes at each merge (it asks for merged PRs and queue length only then and when a listener attaches or ends), writes
  each merge into a queue file and never ends for it (`merge_handover.py`), and runs `post-pr-merge` per batch at once,
  without waiting for the maintainer or the main orchestrator; the main orchestrator starts it at session start and
  restarts it if it stops; it never merges, enqueues or comments, never closes an issue with undelivered acceptance
  items and prunes only the merged flows' worktrees (maintainer, 2026-12-10). See
  [pr-merging.md](.agents/pr-merging.md#merge-queue-watcher-maintainer-2026-12-10).
- **Every flow stop is diagnosed** (maintainer, 2026-12-26): at once, as a `Flow stop` comment on the original card that
  links one bug card with a guard. See [coordination.md](.agents/coordination.md#every-flow-stop-is-diagnosed).
- **Coordinator failure ledger**: every coordinator failure (halt, park, wasted run, false readiness, wrong brief) is
  appended to [.agents/ledger/coordinator-failures.jsonl](.agents/ledger/coordinator-failures.jsonl) with its preventive
  rule before moving on (maintainer, 2026-11-27). See [coordination.md](.agents/coordination.md).
- **New invariants**: a new invariant lands together with its automatic check and its entry in
  [.agents/invariants.yml](.agents/invariants.yml); `tests/test_invariant_registry.py` fails on a hard rule with no
  entry, a check that does not exist, or a missing or partial entry with no open issue (listed as
  `issues: ["<repo>#<N>"]` in the entry; maintainer, 2026-11-27).
- **Compatibility built in**: anything new (tool, gate, check, file format, schema, API, CLI flag, script, ledger field)
  lands side by side with what it replaces, backward and forward compatible; the old one retires only in a later slice
  once the new one is clean, never in the same slice (maintainer, 2026-12-10). See
  [instructions.md](.agents/instructions.md).
- **Self-improvement audit**: at the start of every session and after every fifth merge, a dedicated subagent runs a
  comprehensive audit for self-improvement (pipeline, flow, coding standards, architecture standards, harness) **and** a
  comprehensive source-code quality, architecture, and cleanliness audit (consulting `todo/` audit reports and writing a
  new UTC-timestamped `docs/ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` so reports can be plotted over time, linking
  it in `docs/self-improvement-audits.md`), logging one issue per suggestion; the brief says plainly that it is a
  self-improvement audit (maintainer, 2026-11-24; expanded 2026-11-27). See
  [self-improvement-audit.md](.agents/self-improvement-audit.md).
- **Self-improvement is ambitious**: the objective is the highest risk-adjusted EV per slot-hour
  (`risk_adjusted_ev_per_slot_hour` = sum over merged flows of actual EV x 1[merged without re-cut] / total slot-hours,
  wrapper start to PR ready, counting halted, resumed and re-cut attempts and merge-queue wait); entropy (outcome
  spread: calibration error, slot-hour variance, diff dispersion, concerns per intent) and risk (P x cost of halt,
  resume, re-cut, revert, main breakage, wasted slot-hours, review iterations beyond the first) are separate constraints
  kept low, never the objective, and neither is assumed to imply the other. On finding a specific improvement (e.g. the
  shallow-wrapper count), think big and finish it in at most 2 turns using large increments (e.g. 256 -> under 100, then
  -> 0), falling back to more, smaller turns only if large increments prove too hard; size each issue to one such
  improvement, not to an aspect score; the "at most 3 files per slice" habit is retired; drafters pick the largest slice
  with the highest risk-adjusted EV per slot-hour, bounded only by file overlap with running flows and open PRs, hard
  budgets and ratchet-file solo rules (whole-tree ratchet files in a final solo slice): fewer, bigger PRs; each intent
  records its predicted EV, file count and estimated P(clean finish) (maintainer, 2026-12-10; holon-agentic-coder#899).
  Uniform mechanical improvements run as sweeps: drain flows on the affected package, then one solo PR of up to about
  150 files stating the rule applied, while other slots take disjoint work; behavioural changes stay small (maintainer,
  2026-12-10;
  [sweep window](.agents/coordination.md#7c-sweep-windows-for-uniform-mechanical-improvements-maintainer-2026-12-10)).
  See [self-improvement-audit.md](.agents/self-improvement-audit.md#how-issues-are-sized) and
  [coordination.md](.agents/coordination.md#7b-how-drafters-slice-self-improvement-work-maintainer-2026-12-10).
- **Report waiting maintainer decisions with a recommendation**: at the end of every turn, if any decision or ready
  merge is waiting on the maintainer (ready `MERGEABLE`/`CLEAN` PRs, cards blocked on a maintainer decision,
  `--accept-resume-failure` approvals, or open choices), list every waiting decision explicitly—verified from live state
  (`gh pr list`, `merge_handover.py --list`, or live issue/board state), never from memory—together with a concrete
  recommendation for each (maintainer, 2027-01-01). See
  [coordination.md](.agents/coordination.md#report-waiting-maintainer-decisions-with-a-recommendation).

---

## 🚀 Incoming Agent Checklist

The main orchestrator does every step. A slot orchestrator does steps 3, 6 and 7, checks only its own flow worktree in
step 1 and skips steps 2, 4 and 5: its card is named in its brief.

1. **Verify your environment**: check the working directory and locate `.agents`. If `apps/holon-agentic-coder/` or
   `apps/holon-coherence/` is missing, follow the checkout steps in [README.md](README.md). Install the git hooks with
   `python3 .agents/scripts/install_git_hooks.py` (idempotent). Run `git status --short`, report the count of
   uncommitted harness paths, and commit or name them before starting new work.
2. **Run the self-improvement audit**: spawn the audit subagent described in
   [.agents/self-improvement-audit.md](.agents/self-improvement-audit.md) and carry on; do not wait for it.
3. **Read the coordinator failure ledger**: read
   [.agents/ledger/coordinator-failures.jsonl](.agents/ledger/coordinator-failures.jsonl) and apply its rules to every
   brief, readiness check and launch.
4. **Start the slot guard**: run `uv run python .agents/scripts/slot_guard.py` in the background; start it again after
   each alarm and after a compaction.
5. **Pick up a task**: read the `Ready` column of GitHub Project #2 for your assignment (an `unmet-acceptance` card or a
   parent with undelivered acceptance criteria first), or open a new issue with `gh issue create` and add it to the
   board if none exists.
6. **Load constraints**: [.agents/rules.md](.agents/rules.md), then the task lifecycle in
   [.agents/workflows.md](.agents/workflows.md).
7. **Report**: summarise changes concisely and point to the updated files.

---

## 📦 The Task System: GitHub Issues and Project #2

GitHub Issues track one task or request each, and [Project #2](https://github.com/orgs/Holon-Agentic-Coder/projects/2)
holds their workflow status in the columns `Ready`, `In progress`, `In review`, `Blocked` and `Done`. Issue refs are
written `hac#<N>`, `coh#<N>` or `meta#<N>` (for example `hac#880`; maintainer, 2026-12-17): `hac` = holon-agentic-coder,
`coh` = holon-coherence, `meta` = this harness repo. Tools that parse refs (`run_holon_flow.py --issue`, `gh --repo`)
keep the full form until they accept the short one. Move a card to `In progress` when you start; it reaches `Done` only
under the definition of done above. Full rules: [.agents/workflows.md](.agents/workflows.md).
