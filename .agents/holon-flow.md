# Holon Flow Rules

Who acts ([two orchestrators](coordination.md#two-orchestrators)): the main orchestrator decides launches and
relaunches; the slot orchestrator of a card runs, watches and finishes that flow. Neither runs `holon flow` in the main
conversation.

Details of the sole change path (Holon flow), its model and runner fallback ladders, and the rule to always drive it
with `holon flow`. Moved verbatim from `AGENTS.md`.

---

## Holon CLI is the sole flow entry point

Maintainer objective, 2026-12-17: the installed `holon` command is the only way flows are dispatched, so rebuilding and
installing `holon` is exercised by the bootstrap. The epic is `holon-agentic-coder-ref-metadata#353` (make `holon` the
sole, complete flow entry point).

- **Interim rule**: until the epic closes, `holon flow` alone cannot run flows (the capabilities below are missing), so
  `run_holon_flow.py` stays the launch, resume and supervision path. Use the `holon` commands that already do the job:
  `holon intent-check`, `holon admission-check`, `holon launch-check`, `holon doctor`, `holon watch-slots`,
  `holon flow-watchdog`, `holon watch-merges` and `holon flow --supersedes` / `--checkpoint` semantics as the wrapper
  forwards them.
- **No new wrapper-only capability**: a new wrapper flag or gate is refused; file the capability as a
  `holon-agentic-coder` issue under the epic instead. `tests/test_holon_cli_objective.py` pins the wrapper's flag set.
- **After the epic**: agents run `holon` for every flow operation, the instructions and generated briefs are rewritten
  to `holon` commands, and the test flips to fail when an instruction file or brief names the wrapper as a command. The
  wrapper then retires in a later slice, never in the same one.

| Wrapper-only capability                           | Wrapper flags                                                        | HAC issue                  |
| ------------------------------------------------- | -------------------------------------------------------------------- | -------------------------- |
| Acceptance coverage and full-suite gate at launch | `--issue`                                                            | `holon-agentic-coder#1443` |
| Slot lease registry and cap                       | `--exclusive-host-slot`                                              | `holon-agentic-coder#1441` |
| Usage-limit wait and resume                       | `--transient-retry-cap`                                              | `holon-agentic-coder#1442` |
| Model fallback ladder                             | `--no-fallback`                                                      | `holon-agentic-coder#1444` |
| Per-flow log and run rows                         | `--lines`, `--no-follow`                                             | `holon-agentic-coder#1446` |
| Runner authorisation gate and credentials         | `--skip-preflight`, `--skip-review`                                  | `holon-agentic-coder#1448` |
| Terminal PR verification and state file           | `--accept-resume-failure`                                            | `holon-agentic-coder#1450` |
| Push notification when calibration is done        | none                                                                 | `holon-agentic-coder#1452` |
| Overlap and preflight before Stage 1              | `--no-wait-on-overlap`, `--overlap-poll-seconds`, `--repairs-base`   | `holon-agentic-coder#1454` |
| Detached runs with list, attach and stop          | `--detach`, `--foreground`, `--list`, `--attach`, `--stop`, `--wait` | `holon-agentic-coder#1456` |

Engine pass-through flags the wrapper also accepts (not wrapper-only capabilities; maintainer, 2026-12-24;
`holon-agentic-coder#1967`): `--targeted-execute-tests` and `--targeted-review-tests`, which every launch and resume
passes ([Targeted tests are the default](#targeted-tests-are-the-default)).

## Targeted tests are the default

Maintainer, 2026-12-26: "targeted tests should be the default", then "from now on for all flow don't execute the full
test suite".

- **Hard rule: no flow runs the full test suite in any stage, with any agent.** Only CI on the pull request runs it.
- **Every launch and resume passes `--targeted-execute-tests` and `--targeted-review-tests`**; only `holon watch-slots`
  cannot, see below. Both are also the engine's own default since `holon-agentic-coder#2185`; a resume keeps the mode of
  its checkpoint. `run_holon_flow.py` and `slot_keeper.py` always add both and log it; this forwards engine flags and is
  not a new wrapper capability. A direct `holon flow` command must carry both.
- **Every new or amended intent carries in `constraints`**: "The plan and every step name only the test files the change
  affects; no step runs the complete unit test task, because CI on the pull request runs it." The wrapper refuses a new
  launch without it, also an issue-only launch, whose engine-built intent has none; a resume only warns. The slot keeper
  holds such a new entry.
- **CI on the pull request is the only full run.** A PR is ready only when the ubuntu unit test step ran and passed at
  the head, or at an earlier head with the same code. A skipped step or `not_measured` is never a pass.
- **An empty or not measured test selection is a halt**, never a reason to run everything.
- **`holon watch-slots`** passes neither flag, neither at a launch nor at a resume. A launch is targeted by the engine's
  default; a resume keeps the mode of its checkpoint, so give it only cards without an earlier flow. It does not ask for
  the sentence in `constraints`, and its built-in draft stage does not add it: before the start, put `intent-<N>.json`
  and `intent-coverage-<N>.json` into the intent directory for every card (without the coverage file the card is drafted
  again), check the sentence, and name only these cards with `--card`. A child flow whose synced-head retest selects no
  test is blocked as not measured instead of running everything, unless only documentation or record files changed. A
  flow log that says `Test mode (execute): full` or `Test mode (review): full` is a halt to report.
- Resume behaviour: [SKILL.md](skills/holon_flow/SKILL.md#targeted-test-flags).
- **The meta#438 clean 24 h run** uses 8 slots, all `antigravity-agent` on Gemini Neon (maintainer, 2026-12-26: "yes",
  "yes 8"), as listed in [slot-table.json](slot-table.json); the engine's quota ladder steps down to Carbon, then
  Hydrogen. This sets that run's table only: the standing default of 8 places and the model order for later sessions are
  unchanged.

---

## 🔒 Sole Change Path: The Holon Flow

> [!IMPORTANT] **Every change to a target codebase (`holon-agentic-coder` or `holon-coherence`) MUST be produced by the
> 5-stage Holon flow.** No agent or developer may hand-author, hand-patch, or directly commit changes to
> `holon-agentic-coder` or `holon-coherence` outside the flow lifecycle. Invoking `holon` inside either target
> repository's worktree dynamically resolves `remote.origin.url` via `resolve_target_repo_url()`, driving the target
> repository's `holon-knowledge/ledger/` provenance pipeline.

The two exceptions are a [small cause fixed by hand](coordination.md#small-causes-are-fixed-by-hand) and a stopped
flow's [saved fix](#putting-in-a-saved-resolver-patch-by-hand-until-hac2212-is-installed).

The lifecycle is a single pipeline, not a menu. A change is only "done through the flow" when it has traversed all of
its stages:

| #   | Stage          | Invocation (manual form)                                                                      | Artifact                                                                           |
| --- | -------------- | --------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| 1   | Intent         | `holon intent <intent.json>`                                                                  | `I-{timestamp}-{slug}/_` + `holon-knowledge/ledger/intents.jsonl`                  |
| 2   | Plan           | `holon plan <intent_branch>`                                                                  | `I-.../P-{ts}-{agent}-{model}/_` + `plans/P-*.md` + `plans.jsonl`                  |
| 3   | Execute        | `holon execute <plan_branch>`                                                                 | `I-.../P-.../E-{ts}-{agent}-{model}/_` + `holon-knowledge/ledger/executions.jsonl` |
| 4   | PR review loop | `holon review <execution_branch>` (+ `pr-review-loop` ensemble/resolver when fixing findings) | Consensus approval posted to the PR + `executions.jsonl` (`ACT-REV`/`ACT-POST`)    |
| 5   | Calibration    | `holon calibrate <execution_branch>` (holon-agentic-coder#923)                                | `/calibrated` branch + `plans/P-*_calibration.md` (also included in PR diff)       |

**Ordering of the merge boundary**: stage 5 (Calibration) is a **pre-merge** stage, matching `STAGE_ORDER` in
`sandbox_executor/flow.py` (intent -> plan -> execute -> review -> calibrate). Run the review loop to consensus
approval, calibrate, and only then stop and request the merge -- never calibrate after it, because merging a flow PR
consumes the `E-...` execution branch that calibration reads.

**Calibration branch and PR inclusion**: Running calibration creates the audited `/calibrated` branch
(`I-.../P-.../E-.../calibrated`), which must be created and pushed. **For Pull Requests, the calibration report
(`plans/P-*_calibration.md`) MUST ALSO be included in the PR** (by fast-forwarding or merging the calibration commit
into the PR head execution branch `.../_` and pushing to `origin`) so that the calibration report appears in the PR diff
and is preserved in `main` history when merged. Merging itself stays human-only (see "🔒 PR Merging — Human-Only"
below).

**Always use `holon flow` to drive changes.** Changes to target codebases MUST always be executed using the unified
`holon flow <intent.json>` runner. Never use ad-hoc wrapper scripts (such as `holon-stage.sh`), and do not execute
disconnected manual stage commands when authoring or driving tasks. `holon flow` is the canonical, self-contained
orchestrator for the entire 5-stage lifecycle. When resuming an in-flight pipeline after fixing a blocker, timeout, or
stepping down model tiers, always resume through `holon flow <intent.json> --from-stage <stage>` or
`holon flow --checkpoint <path-to-checkpoint.json>`.

**Consequences for agents:**

- Changes are authored by the sandboxed role agents inside the containerised plan/execution branches and recorded in the
  append-only ledgers. The ledgers, not the agent's word, are the system of record.
- Host-side worktrees (`apps/<project>/{branch}`) exist to **build images, inspect code, run verification, and operate
  the harness** -- they are not a change-authoring surface. Editing `holon-agentic-coder` or `holon-coherence` source in
  a worktree outside the flow bypasses intent provenance, plan metrics, EV accounting, and the execution ledger, and is
  therefore prohibited.
- Skipping a stage is not permitted: **never pass `--skip-review`**; no case needs it (maintainer, 2026-11-21). If Stage
  4 or any other stage fails or stalls (missing image, failed agent, unreachable remote), the change is **blocked**:
  halt and report the blocker instead of bypassing the stage or hand-applying the diff as a workaround.
- **Default Runner, Model Ladder & Quota Fallback** (canonical rule):
  - **Default runner & coding model**: `antigravity-agent` following the "Default Holon coding model" hard rule in
    [AGENTS.md](../AGENTS.md) (`run_holon_flow.py` and `slot_keeper.py` default to `antigravity-agent` unless `--agent`
    overrides it).
  - **Fallback on Credit / Quota Exhaustion**: If a stage or subagent fails due to model credit exhaustion, session
    quota limits, or rate-limit caps (e.g. `You've hit your session limit`, `insufficient_quota`, `RESOURCE_EXHAUSTED`,
    or HTTP 429/quota errors), **do not stop or block** as long as a lower-tier model on the same runner still has
    available credit. Automatically wait out any named reset or step down the active runner's fallback ladder and
    **continue the flow from the current stage/checkpoint** (reusing any already-pushed `I-.../_`, `P-.../_`, or
    `E-.../_` branch):
    - **Rankable runners (e.g. `claude-agent`)**: top $\rightarrow$ middle $\rightarrow$ lowest, resolved at time of use
      per [model-tiers.md](model-tiers.md)
      (`lowest_model.py --probe holon --runner <runner> --tier top --ladder --check-available`). Pass the canonical id
      the probe prints, never an alias; `holon` passes `--model` through to the runner verbatim.
    - **`claude-agent` step-down order** (maintainer, 2026-12-25: "for all slots use claude/fable going forward until
      fable runs out. then fallback to opus 5.6"): Fable 5.2, then Opus 5.6, then the probed lower rungs
      (`flow_fallback.py`). A launch or resume names Fable again once its reset has passed; a running flow keeps its
      model.
    - **Antigravity (`antigravity-agent` in `holon` CLI)**: the probe cannot rank its codenamed models and exits 1;
      follow the "Default Holon coding model" hard rule in [AGENTS.md](../AGENTS.md) (use bare model ids without an
      effort suffix because `AntigravityRunner` passes `--effort ${HOLON_AGENT_EFFORT:-medium}`).
    - **AGY `invoke_subagent` fallback ladder**: `Model: "inherit"` first, then the same tier ladder with the tool's
      `Model` options passed as `--candidates`.
  - **No Ad-Hoc Cross-Runner Switch; Configured Per-Slot Fallback Chains** (maintainer, 2026-11-23; updated 2026-12-21):
    when a slot declares an explicit ordered `fallback_chain` in maintainer-owned `slot-table.json` (for example
    `antigravity/neon` → `antigravity/carbon` → `claude/opus` → `pi/local`), that configuration pre-authorizes automatic
    cross-runner fallback on `quota`, `network`, or provider `outage` failures (never on deterministic code, test,
    overlap, or schema errors), resuming from the existing checkpoint/branch/PR and promoting back to the highest
    healthy entry at the next stage boundary (and next card) once cooldown/outage clears (tracked in
    `holon-agentic-coder#1848` under `#1773`). For any slot without a declared `fallback_chain`, stay on the active
    runner's ladder and ask the maintainer before switching `--agent` between `claude-agent` and `antigravity-agent`.
- Apart from those two, the only permitted exception is an explicit, unambiguous user instruction to make a specific
  edit outside the flow, and that exception must be named in the commit message and in the issue summary.

## Putting in a saved resolver patch by hand (until hac#2212 is installed)

**What** (standing approval of the maintainer, 2026-12-26): when a flow has **stopped** and left a saved resolver patch
(`holon-resolver-partial/`), the agent driving it may put that fix in by hand before the restart. It is an exception to
the sole change path, and only when all of these hold:

- the patch's tests, the complexity gate and the shallow wrapper tests pass on the live head in a scratch clone;
- no knowledge-base or ledger files are taken from the patch;
- extra lines are added only in tests; a generated file may be regenerated;
- it goes in as one ordinary commit, with no trailer and no force push.

Report each use to the main orchestrator, which tells the maintainer: old head, new head, what went in. It never allows
stopping a running flow.

**Why**: on 2026-12-26 three stops within 15 minutes threw away finished fixes, and each was written again.

**Ends** when `holon-agentic-coder#2212` (a resumed review uses the saved fix) is installed; remove this section then.

## Never re-cut; amend the intent

Maintainer, 2026-12-18: "don't recut any intent from now on, amend the intent for all cards." and "recutting just
doubles up on effort wasting tokens." This is a general principle for every card in both target repositories; it
replaces the earlier "re-cut only when the intent itself is wrong" rule.

Reasons:

- A re-cut doubles the effort and wastes tokens: Stages 1-3 (intent, plan, execute) run again for work already done.
- It throws away committed progress, review findings already resolved and the calibration history of the original
  attempt.
- It orphans branches, PRs and worktrees, which then need superseded-PR bookkeeping (on-hold and superseded comments,
  linking, closing).
- It splits the card's history across two PRs and two intent ids, which breaks traceability in the append-only ledgers.
- It costs slot-hours that count against risk-adjusted EV per slot-hour: a re-cut zeroes the `1[merged without re-cut]`
  credit.
- The engine already supports the alternative: amend the intent and resume on the same branch and PR, with scope
  widening (`holon-agentic-coder#1514`), resume preflight and `--amend-intent`.

Mechanics:

1. Edit the git-ignored intent (scope, an excluded file the change needs, a missing field such as
   `module_budget_change`).
2. Resume from the halted stage on the existing branch and PR with
   `holon flow <intent.json> --checkpoint <checkpoint> --amend-intent`; launch the resume through
   `run_holon_flow.py --checkpoint <checkpoint> --amend-intent` (`holon-agentic-coder#1604`). Before a resume the
   launcher fast-forwards a flow worktree that is only behind its remote branch (`preflight:flow-branch`); when both
   sides moved it refuses and names both heads.
3. `--accept-resume-failure` values need the maintainer's approval per flow.
4. If the engine refuses an amended resume, park the flow with its PR kept as an on-hold draft, report it and file an
   engine issue. Never re-cut.

HAC home: `holon-agentic-coder#1605` ports the principle into the engine so it refuses a re-cut without an explicit
maintainer reason (`holon-agentic-coder#1514` `recut_guard` already does part of it). Check:
`tests/test_never_recut_amend_intent.py`.

## Flow principles (maintainer, 2026-11-24)

These rules are partly implemented in the engine; the rest is tracked in the harness issues.

- **Fail early** (hard rule): "failures should be recognised as soon as possible and actions should be taken as soon as
  possible. this is a hard rule. fail early". A failure is acted on the moment it can be known, in every stage; nothing
  waits for the rest of a pipeline or the end of a stage once the outcome is already a failure.
- **Resolve a conflict the moment it is found**: "as soon as you find a conflict resolve it straight away". Whichever
  stage finds it resolves it at once; it is never deferred to posting time or the next stage.
- **Only success postings wait for the pipeline**: "only sucess posting is waiting for the pipeline to pass. every
  failure is existed or posted early." The consensus approval and the "calibration done" result wait; every failure
  exits or is posted early.
- **At the end of the review only two things matter**: the pipeline passes and the consensus passes. Everything else is
  churn, and a step stays on the critical path only if it helps reach those two.
- **On a pipeline failure, fix at once and in one push**: do not idle on a run that has already failed; start the next
  fixing iteration on the first failed check, and give the resolver every failure of that run so one push answers them
  all.

**Harness exception & operational branches (control plane only).** The `holon-agentic-coder-ref-metadata` control plane
itself (`.agents/`, `AGENTS.md`) is the coordination harness rather than a flow-managed target repository. Those harness
files stay directly editable. Furthermore, **harness branches (such as `docs/harness-YYYYMMDD` or task tracking
branches) exist for day-to-day operations and do not need to be merged into `main` frequently**. They serve as the
continuous operational record and living logbook of work done across sessions (tracking issue states, refining agent
guidelines, and logging task history). Agents must not feel pressured to raise PRs or request merges for regular harness
updates; merging harness branches into `main` is an infrequent maintainer checkpoint.

---

9. **Route Every Change Through the Flow & Always Use `holon flow`**: Produce all `holon-agentic-coder` and
   `holon-coherence` changes via the five-stage Holon flow (intent -> plan -> execute -> PR review loop -> calibration)
   rather than hand-authored host-side edits, and calibrate before requesting the merge. **Always use the unified
   `holon flow <intent.json>` runner directly** (or `--from-stage` / `--checkpoint` when resuming); never use ad-hoc
   wrapper scripts like `holon-stage.sh` or manual disconnected stage commands. See
   [🔒 Sole Change Path: The Holon Flow](#-sole-change-path-the-holon-flow).

---

## Intent Authoring and Running Rules

Maintainer rules that every session follows when writing or running a flow:

- **Issue-only launch is the default for a whole card** (meta#465; hac#1498 delivered the engine side):
  `run_holon_flow.py --issue <repo>#<N>` with no intent path forwards `--issue` to `holon flow` and Stage 1 builds the
  intent from the issue. A hand-written intent is for partial slices and amendments (every resume takes the intent
  path). The wrapper skips its intent-file checks with a log line; the engine refuses blocked-by links and overlaps at
  Stage 1.

- **Intent `scope` lists files, never directories** (maintainer, 2026-11-20): name each source and test file, plus new
  files by name or their exact parent package file. A directory becomes planner touch-set globs, and Stage 3 admission
  then refuses every unrelated concurrent flow. `run_holon_flow.py` refuses an intent whose scope has such an entry.
- **Intent text names no harness paths, issue refs or review ids** (maintainer, 2026-10-29), not even in a "never
  reference X" constraint: `holon intent` copies it verbatim into the target's append-only `intents.jsonl`. Say
  "harness-specific directories and task-tracker ids". Grep the JSON for `todo/`, `.agents` and issue refs before
  launching.
- **Slugs are descriptive and at most 32 characters** (maintainer, 2026-11-20; see the ref-length rule in
  [rules.md](rules.md)).
- **Never stop a running flow on your own judgment** (maintainer, 2026-10-28), even when the plan splits into
  sub-intents that look undeliverable. Monitor and report; stopping needs an explicit maintainer instruction. Never
  delete the branches a flow produced unasked: completed runs are audit evidence.
- **No stage before the merge halts for a human** (maintainer, 2026-10-26). A `halted_for_human` before the merge is a
  bug: log it, never work around it by hand.
- **Diagnose a failed flow, stage or subagent immediately** (maintainer, 2026-11-12): read the log, checkpoint and
  worktree, reproduce if cheap, and report a confirmed root cause with the fix; never report the failure and ask whether
  to look. Separate confirmed from suspected.
- **A halt or resume updates the dependency records** on the issue and the PR in the same step
  ([coordination.md](coordination.md#dependencies-on-the-issue-and-the-pull-request)).
- **Halted PRs revert to draft with a takeover comment** (maintainer, 2026-12-07): whenever a flow halts with an open
  PR, immediately revert it to draft (`gh pr ready --undo <pr>`) and post a comment stating it is on hold, referencing
  the superseding PR once opened (tracked for engine automation in `holon-agentic-coder#1337`). Once such a PR is ready
  to merge (approved, calibrated, CI green, MERGEABLE/CLEAN, not draft), whoever reports it ready also posts a "Ready to
  merge" comment naming the head SHA and stating it supersedes the earlier on-hold comment; keep the on-hold comment for
  history (maintainer, 2026-12-09). **A flow is never re-cut** (maintainer, 2026-12-18; see
  [Never re-cut; amend the intent](#never-re-cut-amend-the-intent)): every halt (scope omission, failed or stale plan,
  review fix needing more files, conflict, transient failure) is resumed on the existing branch and PR after the intent
  is amended, or PARKED with the PR kept as an on-hold draft and reported when the engine refuses the resume
  (`holon-agentic-coder#1514`). **Deprecated and superseded PRs are linked both ways and closed immediately**
  (maintainer, 2026-12-20; supersedes the 2026-12-17 "keep open as draft until merge" rule): whenever a PR is deprecated
  or replaced by a new PR, (a) the old PR gets a `"Superseded by <repo>#<new>"` comment with the new PR URL as soon as
  the new PR opens (or a deprecation comment naming the reason if not replaced); (b) the new PR body names the PR it
  replaces (`"Supersedes <repo>#<old>"`); (c) **close every deprecated/superseded PR immediately**
  (`gh pr close <old> --comment "Superseded by <new PR URL>"` — never leave deprecated PRs open as drafts), and
  `post_merge_prune.py --close-superseded` also closes any remaining superseded PRs on merge as a safety net
  (`"Superseded by merged PR #<new>"`). Automated today: the engine's `--supersedes` handling comments the replacement
  PR (`holon-agentic-coder#1337`), the wrapper forwards `--supersedes`, and post-merge closes any leftover superseded
  PRs. Not automated: closing the deprecated PR immediately on creation of the replacement, the
  `"Superseded by <repo>#<new>"` wording with URL, and the `"Supersedes"` line in the new PR body
  (`holon-agentic-coder#1477`); until it lands the slot orchestrator closes the deprecated PR, posts the comment, and
  edits the new PR body (`gh pr edit`) as soon as the replacement opens.
- **Auto-continue on resourcing failures & clear stale holds on resume** (maintainer, 2026-12-08): when tests or CI fail
  during a flow, inspect the root cause instead of halting — resource/capacity/queue limits (`PENDING_CI`, pre-step
  capacity cancels, runner OOM/timeout) auto-continue/retry, code/test defects stay in the resolver loop to fix, and
  only genuine design/approach blocks or unrecoverable scope mismatches halt/revert to draft; once a held PR resumes and
  completes, clear the stale hold comment.
- **A flow whose PR conflicts with `main` at the end is not done** (maintainer, 2026-11-23): resolve it and rerun
  (`--from-stage calibrate` after a mechanical ledger merge, `--from-stage review` if the PR's own diff changed) until
  the PR is MERGEABLE and CLEAN. Never report it ready while it conflicts.
