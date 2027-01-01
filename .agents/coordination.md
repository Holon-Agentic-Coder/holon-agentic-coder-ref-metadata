# Multi-Agent Coordination Protocol

This document outlines protocols for spawning, instructing, and coordinating with subagents and peers to execute complex
or concurrent workflows.

---

## 👥 Coordination & Roles

When multiple agents run in the same workspace, they must avoid conflicting changes:

1. **Task Locking**: Before starting a task, assign the GitHub issue to yourself (or comment your `conversation_id` or
   unique agent name on it) and move its card to `In progress`. Do not modify files related to issues assigned to other
   active agents.
2. **Communication**: Use structured messages to pass state or report completion to other agents.

---

## 🤖 Subagent Delegation

Spawning subagents helps isolate execution contexts (e.g. running unit tests, scanning dependency files, or searching
external docs). Follow these rules:

### 1. When to Spawn a Subagent

- **Context Isolation**: When a task requires many search, review, and file-reading steps that would otherwise pollute
  the main context window (e.g. PR reviews in `pr-review-loop`).
- **Specialization**: Spawning a specialized agent (e.g. "PR Reviewer", "Security Auditor", "Lint Fixer") to execute a
  narrow, focused task.
- **Parallel Work**: Running independent tasks concurrently (e.g. 3-agent ensemble review), subject to the dispatch
  concurrency policy in section 6 -- on a local model runtime this collapses to serial dispatch.

### 2. Review Loop Delegation

When `/pr-review-loop <PR_URL_OR_NUMBER>` is invoked, the harness uses a **2-tier subagent delegation architecture**
(holon-agentic-coder-ref-metadata#149; see
[`pr-review-loop` Step 0](skills/pr_review_loop/SKILL.md#step-0-entrypoint-delegation--spawn-the-background-loop-orchestrator-subagent))
so that long-running multi-iteration review loops never hijack the user's primary conversation thread:

- **Tier 1 (Main Interactive Agent -> Background Loop Orchestrator)**: The main orchestrator MUST NOT run the review
  loop inline. Instead, it immediately spawns 1 background **PR Review Loop Orchestrator** subagent via
  `invoke_subagent` (`TypeName: "self"`, `Model: "inherit"`, `Role: "#<N> - review loop orchestrator"`) and returns
  control to the user immediately. Multiple PR review loops across different PRs can run concurrently in isolated Tier 1
  orchestrator subagents without blocking the main orchestrator.
- **Tier 2 (`PR Review Loop Orchestrator` Subagent -> Per-Pass Reviewer & Resolver Subagents)**: The background
  `PR Review Loop Orchestrator` subagent owns the entire loop lifecycle across all iterations (up to
  `max_iterations: 25`). Per iteration, it spawns the isolated dry-run reviewer, the 3 parallel `pr-reviewer` ensemble
  subagents (serial on local runtimes per section 6), and 1 `pr-review-resolver` subagent when `CHANGES_REQUESTED`,
  tracks state in `.subagent/<repo>_pr<N>_state.json`, verifies CI checks, posts the final consensus review to GitHub
  upon `APPROVED`, runs Stage 5 `holon calibrate` for Holon flow PRs, and notifies the Tier 1 parent agent via
  `send_message` **only once** on terminal completion (`APPROVED` + calibrated) or a terminal stop
  (`MAX_ITERATIONS_REACHED` / `DIVERGING`).
- **Re-Entrancy Guard**: If the executing agent is already the spawned `PR Review Loop Orchestrator` subagent (or a slot
  orchestrator executing Stage 4), it proceeds directly to Step 1 of `pr-review-loop` without spawning a nested loop
  orchestrator.

### 3. Holon Flow Delegation (Slot Orchestrator)

Executing the 5-stage Holon flow (`holon flow <intent.json>`) runs containerised agents through Intent, Plan, Execute,
Stage 4 Review Loop, and Stage 5 Calibration, requiring between 15 minutes and several hours. To ensure the main
interactive session remains responsive:

- **Interactive Agent Delegation**: The [main orchestrator](#two-orchestrators) MUST NOT execute `holon flow` inline.
  Instead, it immediately spawns the card's [slot orchestrator](#two-orchestrators) via `invoke_subagent`
  (`TypeName: "self"`, `Role: "issue <N> - holon flow <slug>"`, `Model: "inherit"`) and returns control to the user
  immediately (see
  [holon-flow Step 0](skills/holon_flow/SKILL.md#step-0-entrypoint-delegation--spawn-the-slot-orchestrator)).
- **Subagent Flow Ownership**: The slot orchestrator launches the flow, starts its [watcher script](#watching) and ends
  its turn. When woken it reads the log and the checkpoint (`.holon/flow/checkpoint-<slug>.json`), applies the model
  fallback ladder on quota or session exhaustion, verifies PR creation and Stage 5 calibration inclusion in the PR diff,
  and reports to the parent via `send_message` to the main orchestrator only ready, stuck or needs a decision.
- **Re-Entrancy Guard**: If the executing agent is already the spawned slot orchestrator, it proceeds directly to flow
  execution without spawning another nested subagent.
- **Slot Cap & Merge Backfill**: up to the slot count (`slot_keeper_queue.DEFAULT_CAP`, see "Flow concurrency & merge
  backfill" in [AGENTS.md](../AGENTS.md)) flows may run at once, each in its own dedicated `flow-<slug>` worktree and
  honouring dependencies, solo-sweep rules, and disjoint touch sets. Once a target-repo PR merges, open slots take the
  next card in the pick order via `holon-flow`, within
  [the In progress limit](#finish-started-work-before-starting-more).
  - **Only live flows hold a slot (maintainer, 2026-11-26)**: only flows that are executing, reviewing or calibrating
    count toward the slot cap; check this on every progress report and after every merge. Multiple sessions share the
    workspace-wide exclusive-create claim registry under `.subagent/flows/` (each claim records session, PID, runtime,
    issue, slug, worktree, log path, and phase, is removed on exit, and is taken over when its PID is dead). Waiting
    wrappers (`phase: waiting`) do not count toward the cap, and timing-measurement flows (`--exclusive-host-slot` or
    timing acceptance) take an exclusive host slot with no other live engine. Use `run_holon_flow.py --list`,
    `--attach <slug>`, and `--stop <slug>` to inspect, tail, or cleanly stop any supervised flow across sessions.
  - **Park blocked flows**: a flow refused at Stage 3 admission on a touch-set overlap, or otherwise waiting on another
    flow's PR, does not hold a slot. Stop only that flow's own wrapper/poll loop, keep its worktree, branches and
    checkpoint, comment on its issue
    `parked <date>: blocked by <PR/flow> on <files>; resume from checkpoint when <condition>`, and end its subagent.
  - **Backfill** within the In progress limit with the next highest-priority ready issue whose touch set is disjoint
    from every live and parked flow — only when no resumable or recoverable existing issue can take the slot. Backfill
    launches select strictly from prioritised ecosystem-audit self-improvement issues (`P0`–`P2`), never from
    `OUT_OF_AUDIT_SCOPE` (`P3` deferred; maintainer, 2026-12-07).
  - **Unmet-acceptance cards top of column and picked up first (maintainer, 2026-12-15; decision `#1406`)**: any GitHub
    Project #2 card labelled `unmet-acceptance` MUST be placed at the very top of its column and picked up first ahead
    of all other queued, resumed, or new work (subject only to file-overlap and solo-ratchet constraints).
    `slot_keeper_holds.ordered` sorts `unmet-acceptance` entries ahead of both `resume` and `new` entries. A merged
    legacy single-card partial PR (`Refs #N`, `Partial:` line, not yet converted) puts its issue back as OPEN +
    `unmet-acceptance` at the top of `In progress` or `Ready` (maintainer, 2026-12-17), so the next free slot takes the
    remainder first. Since 2026-12-18 the label is a pure failure signal (a merged `Closes` PR that missed an acceptance
    criterion of its own card); deliberate slices are child cards and a parent with remaining slices never carries it,
    but its undelivered acceptance criteria rank beside `unmet-acceptance` cards in the pick order (see 7b). HAC home:
    `sandbox_executor/orchestration/slot_keeper.py` (`#1159`).
  - **Tick before `In review`** (maintainer, 2026-12-17; confirmed 2026-12-23 on hac#1406, superseding its 2026-12-15
    wording); engine home hac#1502: A card moves to `In review` when its flow reports the PR ready, even when only some
    acceptance criteria are met, provided every acceptance criterion has been verified against the PR diff (each met one
    ticked with a comment citing PR + head SHA), every unmet one is named with why this PR cannot meet it and where it
    will be delivered, and deliberate slices live on child cards (the parent keeps the full `## Acceptance`). `Done`
    still requires every acceptance criterion ticked and verified, the change merged to `main` and CI green. The issue
    body starts with a `## Pull request` section (full PR URL + head SHA, kept current); all acceptance criteria met
    means PR body `Closes #N`, otherwise the section says `Partial: N of M acceptance criteria met` with each unmet
    criterion's reason and delivery point, the PR body says `Refs #N` and repeats the reason, and the same text is
    posted as an issue comment (`check_ready_prs_in_review.py`). A deliberate slice runs on a child card whose PR says
    `Closes #<child>` and `Refs #<parent>`. Post-merge then only confirms the ticks.
  - **Finish more than you start (maintainer, 2026-11-27)**: always prioritise resuming and finishing existing
    in-flight, parked, or halted issues and PRs ahead of starting new issues. Never start a new issue while any existing
    in-flight, parked, or halted flow can be resumed, unblocked, or re-scoped into an open slot. When a Holon flow
    breaks mid-lifecycle, manually kick off its resume on its existing branch and PR (never a re-cut: a touch-set
    omission or stale branch is fixed by amending the intent; see "Never re-cut; amend the intent") until all 5 stages
    complete, until `holon-agentic-coder#886` makes the flow engine self-recover automatically. Finish what was started
    (maintainer, 2026-12-17): any card already worked on is picked up before an untouched card, in this order:
    `unmet-acceptance` cards and parent cards with undelivered acceptance criteria; resumable, parked or halted flows;
    cards with a launch-ready intent; cards with an earlier attempt (flow worktree, checkpoint, closed PR or drafted
    intent); then untouched cards; unblocking cards (see "Unblock the original card first") rank directly after
    `unmet-acceptance` cards, ahead of everything else. Never start a drafter for a new card while a launch-ready intent
    waits for a slot.
  - **Untouched critical/high harness issues (holon-agentic-coder-ref-metadata#233)**: monitor the age of untouched
    critical/high harness cards on Project #2 (cards untouched in `Ready`); launch any untouched critical harness issue
    older than 2 hours ahead of `holon-agentic-coder#813` slices, and cap `holon-agentic-coder#813` slices at 2 of 8
    slots while a critical or high flow or harness issue is ready.
  - **Resume from checkpoint**: once the blocker merges or releases the files, resume the parked flow with
    `--checkpoint` (never a fresh launch, which re-runs intent and plan and leaves duplicate `I-*` branches). Resuming
    takes the next free slot ahead of new issues.
  - **Run the launch-readiness overlap check before writing an intent (holon-agentic-coder-ref-metadata#270; CF-0133,
    CF-0140, CF-0142)**: every launch brief starts with
    `uv run python .agents/scripts/launch_readiness.py --repo apps/<repo> --files <files the issue cannot avoid>` (or
    `--intent <intent.json>` once drafted). Exit 1 lists each overlapping file with the open PR number or local flow
    slug holding it: queue the issue behind that PR or flow instead of briefing a launch. Exit 2 means `gh` failed;
    never brief on it. `run_holon_flow.py` repeats the check as `preflight:overlap` on every new launch. Once the intent
    is drafted, run it with `--intent <intent.json> --issue <repo>#<N>`: it also runs the wrapper's coverage check and
    checks static scope only: since holon-agentic-coder-ref-metadata#374 (maintainer, 2026-12-17) drafters never run the
    target's full suite, and a coverage file with no `full_suite` record passes (CF-0175, CF-0180 required one; the
    static checks and CI on the pull request replace it). `--full-suite` (or `HOLON_LAUNCH_FULL_SUITE=1`), used only on
    the maintainer's word, opts back in to the old record requirement and the prototype-patch refusals; no patch is
    looked for by default (since holon-agentic-coder-ref-metadata#406 drafters never write one), and one is read for the
    reserved-path, compatibility and budget checks only when `--prototype <patch>` names it. Readiness also refuses
    (`scope-path`) a scope path that is neither on `origin/main` nor a new file under a directory that exists there (a
    wrong path such as `tests/flow/x.py` for `apps/sandbox-executor/tests/flow/x.py`).
  - **Ledger rules CF-0134..CF-0141 point at the script (holon-agentic-coder-ref-metadata#270)**: the ledger is
    append-only, so these pointers live here instead of in the rows. Each rule is enforced by a named check that
    `run_holon_flow.py` runs on every launch or resume:
    - CF-0134 (resume must name the plan branch to retire): `plan_branch_pick_refusal` in `launch_readiness_resume.py`
      prints the newest complete plan branch on `--from-stage plan` and refuses without `--confirm-adopt-plan` or
      `--retire-plan <branch>`.
    - CF-0135 (an edited intent JSON is not on the I-branch): `intent_branch_scope_refusal` in
      `launch_readiness_resume.py` refuses with "re-cut from intent" when the JSON scope differs from the I-branch
      `intents.jsonl` row.
    - CF-0136 (file-shape changes and tests keyed on a file kind): `launch_advisories` in `launch_readiness_checks.py`
      lists the target's tests that read `__init__.py` files (advisory).
    - CF-0137 (maintainer-only acceptance items): `maintainer_only_acceptance_refusal` in `launch_readiness_checks.py`
      refuses an `--issue` launch whose unchecked acceptance names a maintainer-only path with no recorded maintainer
      instruction.
    - CF-0138 (public name under the HAC `flow` package): `launch_advisories` prints the `lazy_exports.json`
      regeneration advisory.
    - CF-0139 (pinned Prettier on the flow's plans and executions): `prettier_check_refusal` in
      `launch_readiness_resume.py` runs after Stage 2 and Stage 3 (`launch_readiness.py --check-prettier` runs it
      directly).
    - CF-0141 (network read in a PipelineEngine path): `launch_advisories` lists the `_FEATURE_WORKTREE_CWD_TESTS`
      entries from the target's `tests/conftest.py` (advisory).
    - Overlapping cards from the holon-agentic-coder-ref-metadata#270 table, looked up 2026-12-18:
      holon-agentic-coder-ref-metadata#237, #240, #244 and #267 and holon-agentic-coder#1222 and #859 are CLOSED
      (COMPLETED), their work delivered separately and referenced from holon-agentic-coder-ref-metadata#270;
      holon-agentic-coder-ref-metadata#268 was closed NOT_PLANNED as a duplicate of #270;
      holon-agentic-coder-ref-metadata#243 stays OPEN as its own parent card (its remaining slice is
      holon-agentic-coder-ref-metadata#461) and is linked here, not closed into #270.
  - **The opt-in prototype gate (holon-agentic-coder-ref-metadata#301; CF-0178, CF-0192, CF-0196, CF-0202; opt-in only
    since #406)**: with `--full-suite` and a patch passed as `--prototype <patch>`, `launch_readiness` applies it in
    memory at `--base` (default the coverage file's `full_suite.base_sha`, else `origin/main`; `--prototype <patch>`
    overrides the path) and refuses the launch, naming each file, when the patch (a) imports or reads a private
    (`_`-prefixed) name of a module outside the scope (holon-agentic-coder#1376: `delta_review._pull_request_base`), (b)
    adds a type-checker workaround (`vars(x)[...]`, `getattr`/`setattr` with a literal name, `cast`, `# type: ignore`)
    aimed at a module outside the scope (holon-coherence#315: `vars(checker)["scan_text"]` names
    `scripts/check_no_harness_references.py`), (c) changes a function (beyond its annotations) whose callers, direct or
    through a caller in the same file, sit outside the scope in a file that imports the changed module
    (holon-agentic-coder#1369: `calibration_follow_up.py`), or (d) leaves a file out of scope in an `out_of_scope` note
    saying a flow or pull request holds it (holon-agentic-coder#1379: `loop_iteration.py`); the holder is named. Fix
    (a)-(c) by scoping the file in, or by an intent assumption whose statement names the file's full path (for (c) also
    the changed file's full path with the helper name) and why it is unaffected. Never design around (d): wait for the
    holder, then scope the file in. Excluded files that are direct import neighbours of a changed file print as
    `Warning (prototype import neighbours)`: confirm each in an assumption before launch. HAC home: `holon intent-check`
    (ported with holon-agentic-coder#1372).
  - **Maintainer-reserved paths are refused automatically (holon-coherence#319; CF-0206)**: the paths the maintainer
    keeps for named issues live in one file, [reserved_paths.json](reserved_paths.json) (per `owner/name` repository,
    path globs with the issue refs that hold them; today the Coherence `scrubbing.py`, `hybrid_cache.py`, the
    `benchmark/` modules and their tests, for issues `holon-agentic-coder-ref-metadata#105` to `#109`).
    `launch_readiness.py` (with or without `--issue`) and the wrapper's `preflight:reserved-paths` step refuse an intent
    whose scope or prototype patch touches one, naming the path and its issues; `--allow-overlap` does not lift it.
    Drafter briefs point at the file instead of copying the list, and only the maintainer adds or releases an entry. HAC
    home: `holon intent-check` (holon-agentic-coder#1372), reading the list from each target's own configuration.
  - **Drafters never run the target's full test suite (holon-agentic-coder-ref-metadata#374; maintainer, 2026-12-17)**:
    they write the intent (with work_item) and targeted tests only, never a prototype worktree, `proto-*` branch or
    prototype patch (they read the target read-only from `origin/main` with `git show origin/main:<path>` and
    `git grep <pat> origin/main`; maintainer, 2026-12-17, #406); launch readiness runs --static-only; Stage 3 writes and
    tests the code, and CI on the pull request is the full-suite check (maintainer, 2026-12-26; standing drafter brief
    text, also in subagents.md). No flow runs the full suite, and every intent a drafter writes or amends carries the
    test constraint of [holon-flow.md](holon-flow.md#targeted-tests-are-the-default) word for word. This supersedes the
    full-suite requirement of CF-0122, CF-0175, CF-0178, CF-0196 and CF-0202 (those rows stay append-only history).
  - **Drafters enumerate callers and callees before launch (CF-0242)**: for every edited module the drafter lists its
    direct callers and callees inside the same package (`git grep <name> origin/main`) and adds each to scope or states
    in the intent why it stays unchanged; a halt for a file outside scope is resumed with an amended intent or parked,
    never re-cut, and is reported with the missing file named. HAC home: holon-agentic-coder#1514 and the plan-stage
    scope guard.
  - **Excluded-companion acks are narrow (CF-0244)**: `--ack-excluded-companions` never covers a test file that imports
    or exercises a scoped module's changed symbol, nor a generated manifest (for example `flow/lazy_exports.json`) that
    lists a scoped module; those go in scope. Every intent drafted before a new ledger rule is re-checked against it
    (CF-0242 caller/callee list included) before launch. HAC home: `holon admission-check` and the eligibility check of
    the slot-orchestrator program (holon-agentic-coder#1536); holon-agentic-coder#1514.
  - **New-module allowance and acceptance-to-scope (CF-0245)**: an intent that adds a new module declares a "(new)
    sibling modules allowed under <package>/" allowance so a review fix may add a module beside the scoped ones; an
    intent whose acceptance names another command's behaviour (for example a flow's structured exit) scopes that
    command's module or states in its assumptions why that module needs no change. A halt for such a file is resumed
    with an amended intent or parked, never re-cut. HAC home: holon-agentic-coder#1514 and `holon admission-check`.
  - **Budget overrides are named in the intent (CF-0243)**: when an intent edits a module that has an entry in the
    target's module budget file, the drafter states in the intent either that the override stays exactly as it is (and
    why the checker still passes) or that the maintainer's quoted instruction allows the change via
    `module_budget_change`; launch readiness reports any scoped module that carries an override. HAC home: launch
    readiness scope checks (budget-override advisory) in the target's intent scope check.
  - **Opt-in prototype full suites hold a shared suite slot (holon-agentic-coder-ref-metadata#319; CF-0199)**: only on
    the maintainer's word, never inside a flow (maintainer, 2026-12-26); no agent runs that suite: `suite_lock.py run`
    applies the test guard to its own command and refuses a whole run of a target repository whoever types it, so it
    serves runs that name their test files
    (`uv run python .agents/scripts/suite_lock.py run --workspace <worktree> -- uv run pytest <files>`). It takes one of
    the `HOLON_TEST_SLOTS` slots (default 2) under the target's git common dir, the same lease the engine's own
    full-suite runs take, so these runs and flows share one host-wide count per repository; it waits for a free slot
    (logging `tests:slot-wait`), hands the lease to the suite's pid, stops the run at `--timeout` (default 3600 s,
    exit 124) and releases only its own lease. A slot whose holder pid is dead on this host or whose lease has expired
    is recovered automatically, so never delete a slot directory by hand; the old scratchpad `suite.lock` is retired.
    HAC home: the engine's test-slot lease (`entrypoint/test_slots.py`), which the harness script mirrors until the
    drafter work moves into the target.
  - **Build briefs with the brief builder (holon-agentic-coder-ref-metadata#226; CF-0019, CF-0021, CF-0176, CF-0179)**:
    launch, resume, post-merge, review and audit briefs start from
    `uv run python .agents/scripts/make_brief.py <kind> [--pr N] [--repo owner/name] [--issue <repo>#<N>]` (launch also
    takes `--intent` and `--model`). It reads the PR state, head slug and flow worktree from `gh`, refuses a resume of a
    merged or queued PR and a post-merge brief for an unmerged one, lists the checks the wrapper runs itself (so a brief
    never repeats them as preconditions), states the runner-capacity rule, embeds the standing preamble verbatim and
    prints a clock-read time. Add only task-specific text below its output.
  - **Never re-cut; amend the intent (maintainer, 2026-12-18; CF-0241)**: A flow is never re-cut ("don't recut any
    intent from now on, amend the intent for all cards"). Every halt, park or refused resume continues on the flow's
    existing branch and PR. When the intent needs changing (scope, an excluded file the change needs, a missing field
    such as `module_budget_change`), the git-ignored intent is edited and the flow resumes with
    `holon flow ... --amend-intent`, launched through `run_holon_flow.py --checkpoint <checkpoint> --amend-intent`
    (holon-agentic-coder#1604). `--accept-resume-failure` values are used only with the maintainer's approval per flow.
    No orchestrator ever starts a new slug for a card that has a flow, and records no re-cut in the ledger because there
    is none.
  - **A PR replaced by maintainer decision (holon-agentic-coder#1316, CF-0115)**: should the maintainer nevertheless
    decide that a new PR replaces an open one, list the open flow PRs whose files overlap the new intent's scope first.
    Whenever a flow halts with an open PR, immediately revert it to draft (`gh pr ready --undo <PR>`) and comment that
    it is on hold, adding a reference to the superseding PR once opened (until the `holon` engine automates it in
    `holon-agentic-coder#1337`). The halted attempt's own PR is passed to the wrapper as
    `run_holon_flow.py --supersedes <PR>` (repeatable; forwarded to `holon flow --supersedes`, which Stage 3 admission
    logs and exempts from overlap); the replacement is not launched while the old PR holds the files without it. Any
    other overlapping PR is a real blocker: park as usual. Never supersede a PR another flow owns.
  - **Intent goal carries the invariant (maintainer, 2026-11-27)**: every intent written for a backfilled or new flow
    includes this sentence in its `goal`: "Code is self-explaining: no docstrings and no comments except '# why:'
    comments that record a reason the code cannot show." Before reporting a PR ready, scan its diff for docstrings and
    non-`# why:` comments.
  - **Flow-engine readiness (holon-agentic-coder#1235 item 2, from holon-agentic-coder#1227)**: a change to the flow
    engine runs the affected suite inside the review environment (CF-0006 rule) as a recorded command, and its result
    goes in the readiness note.

### 4. Generic Subagent Protocol (Any Coding Agent)

For any coding agent runner operating in this workspace (Antigravity/AGY, Claude Code, Codex, Pi, OpenCodeInterpreter):

- **Role**: Assign a clear 2-5 word job description (e.g. `PR Reviewer (Iteration 1)`).
- **Self-Contained Actionable Prompt**: Provide all necessary context, target branch names, repository paths under
  `apps/` (`apps/holon-agentic-coder` or `apps/holon-coherence`), explicit input parameters, and output format.
- **Target Artifacts**: Direct child agents to persist structured output to `.subagent/` (git ignored) or task
  artifacts.
- **Context Isolation**: Always spin off each iteration in a clean, fresh child context to prevent prompt degradation.
- **Worktree Ownership**: A delegated agent that mutates files must be given its own worktree and branch (named after
  that agent or its issue) and must work exclusively inside it. Never delegate two writers onto the same worktree, and
  never delegate work into a `main` worktree. Read-only reviewers and searchers need no worktree of their own.

### 5. Antigravity (AGY) Runtime Instructions

When executing within the **Antigravity (AGY)** environment:

- **Invocation Tool**: Use `invoke_subagent` to spawn child tasks.
- **Subagent Type**:
  - `TypeName: "self"`: Use for coding, fixing, reviewing, and testing tasks that require full tool access (file
    reading, file writing, terminal commands, web search). It inherits the parent agent's configuration and system
    prompts.
  - `TypeName: "research"`: Use for read-only codebase exploration and reference lookups.
  - `define_subagent`: Use when custom tool groupings or specialized system prompts are strictly required.
- **Model Configuration & Credit Fallback**: Default to `Model: "inherit"` to maintain model parity across parent and
  child sessions. On credit, quota, or session exhaustion, follow the canonical fallback ladder and No Cross-Runner
  Switch rules in [holon-flow.md](holon-flow.md#-sole-change-path-the-holon-flow) and [model-tiers.md](model-tiers.md)
  (for AGY `invoke_subagent`, pass its `Model` options as `--candidates`; never switch `--agent` across runners without
  the maintainer's go-ahead), continuing from the current stage/iteration without losing completed work.
- **Reactive Wakeup (Zero Polling)**: AGY resumes parent execution automatically upon child message arrival or task
  completion. **Never poll, sleep, or loop on task status.**

### 6. Dispatch Concurrency: Local vs Hosted Runtimes

Fanout is a property of the _work_, but whether it is safe is a property of the _runtime_. Every child inherits the
parent's model, so when that model is served locally all children contend for one inference backend on the operator's
own machine: requests queue or thrash, turns get dropped mid-generation (the child dies emitting reasoning with no
answer and no tool call), and a constrained host can be pushed into swap or crash outright.

**Classify the runtime before dispatching any fanout:**

| Runtime     | Detection                                                                                                                                                                                                                                                                                                                                            |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Local**   | The model is served on the operator's machine. In Pi, check `$PI_PROVIDER` / `$PI_MODEL` for a local server (`vmlx`, `ollama`, `llama.cpp` / `lmstudio` / `mlx`, or any provider whose base URL is `localhost` / `127.0.0.1`). For other agents, the configured model endpoint resolves to localhost, or the operator has stated the model is local. |
| **Hosted**  | The model is served by a remote API (Anthropic, OpenAI, Gemini, Antigravity, and similar).                                                                                                                                                                                                                                                           |
| **Unknown** | Ask the operator once, then honour that answer for the rest of the session. Never assume hosted.                                                                                                                                                                                                                                                     |

The rule:

- **Hosted runtime** -- dispatch independent children concurrently (the default in `pr-reviewer` and `pr-review-loop`);
  target-repo `holon-flow` executions run up to the slot cap (with issue backfill upon PR merge, within the In progress
  limit).
- **Local runtime** -- dispatch LLM-inference children **serially**: launch one child, wait for it to finish, then
  launch the next. Concurrency for LLM work is capped at 1. Serialising changes **only the launch schedule**:
  - Each pass still runs in its **own fresh child context**, with its own prompt, its own report file and its own vote.
    Reusing one child for "all three" votes is not a serial ensemble; it is a single review and can never produce a 3/3
    consensus verdict.
  - Children must not be handed each other's findings. Reviewer 2 and 3 are written blind to reviewer 1 exactly as in a
    parallel ensemble; the ordering is invisible to them.
  - The per-PR artifacts, trailer blocks, coordination ledger and resume state in `.subagent/` are unchanged.
  - Non-LLM work (builds, `uv sync`, test runs, image builds, shell verification) is not bound by this cap and may still
    run concurrently.
- **Attrition is expected on a local runtime, and it is retried serially.** When a child dies mid-turn (timeout, or the
  "reasoning but no answer" abort), relaunch that single pass on its own -- never "run another in parallel while the
  first is still up", which is what turns one flaky pass into a wedged machine. See principle 9 of
  [`pr-review-loop`](skills/pr_review_loop/SKILL.md).

### 6a. Monitoring & Completion

- Review the subagent's report upon reactive resumption.
- In multi-turn workflows, inspect output artifacts (e.g. `.subagent/<repo>_pr<N>_dry_run_review_iter_*.md`, namespaced
  per the `pr-review-loop` skill's artifact convention) and verify commits before proceeding to subsequent phases.

## Slot orchestrators and token measurement

Maintainer, 2026-12-29: "When the watcher returns each slot's orchestrator should respond to it or ignore it. You the
main thread should not do anything apart from managing the orchestrator. That way we can record the number of tokens
used by each orchestrator agent, as well as each slot execution token, review tokens, etc. The idea is to accurately
measure the tokens, time, (anything else I've missed?) so that we can accurately measure and optimise the whole holon
flow". Also: "Since you the main thread is doing work, you can't answer do execute the things that I want you to do
until the holon work is complete. This is really inefficient in terms of token usage as well as my time".

_Why_: before this, one conversation of about 360,000 tokens was woken at every stage change of eight flows. Engine
home: `hac#1850` (slot orchestrators), `hac#1792` (measurement), epic `hac#1773`.

### Two orchestrators

|                    | **Main orchestrator**                                                                    | **Slot orchestrator**                                                                 |
| :----------------- | :--------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ |
| Who it is          | The main conversation, which talks to the maintainer                                     | One background agent for one card                                                     |
| What it owns       | Card order, conflicts between slots, launches and relaunches, the maintainer's decisions | Its card from launch to merge: that flow, pull request and card only                  |
| What it does       | Decides and delegates, and stays free to answer                                          | Acts when its watcher wakes it and writes the notes on its card (stop, slow, by hand) |
| What it never does | Investigation, flow or pull request work inline                                          | Another card's work, card order, a launch nobody asked for, a maintainer's decision   |
| Model tier         | The session's own model                                                                  | Lowest                                                                                |
| How many           | One per main conversation                                                                | One per card in a slot                                                                |
| Reports to         | The maintainer                                                                           | The main orchestrator, and only **ready**, **stuck** or **needs a decision**          |

The main orchestrator decides a launch or relaunch; the card's slot orchestrator runs the command.

The **independent check** is neither of the two: a separate agent on a stronger tier than the slot orchestrator, counted
under the same slot. Watchers, drafters, reviewers and the PR review loop orchestrator are neither as well.

Names elsewhere: the "overall flow orchestrator" of `hac#1850` is the main orchestrator and its "per-slot orchestrator"
is the slot orchestrator. The engine's own program (`apps/slot-orchestrator` in `holon-agentic-coder`) is always called
**the slot-orchestrator program**; it is not an agent of this harness. "The coordinator failure ledger" is a file's name
and records failures of either orchestrator.

### Watching

Each slot orchestrator starts its own watcher script in the background and ends its turn. There is no polling and no
wake-up per stage: the script wakes it only when the flow process ends or has been silent for 30 minutes, because even
an ignored wake-up costs tokens. No committed script does both yet. The
[merge-queue watcher](pr-merging.md#merge-queue-watcher-maintainer-2026-12-10) still runs post-merge.

**State on 2026-12-29**: seven running flows have such an orchestrator, at about 45,000 tokens each to start. The
approved plan was one flow first, then the rest, but the main orchestrator had already attached all seven. The first
flow to end is the proof; **until then, handling the end of a flow is unproven**.

### What is measured

Measure the whole flow:

- **Tokens** by type (fresh input, cached, cache write, output), model and stage.
- **Time and waiting** by cause: CI, usage limit, another card, a human.
- **Outcome**: merged or not, review rounds, later bugs.
- **Waste**: stopped or repeated work.
- **Wake-ups**, and how many led to action.
- **Work outside the flow**: drafting, checks, post-merge.

Never report one total across models and token types.

**Recorded today**: `.holon/observability/turns.jsonl` in each flow worktree, one row per model turn. It is copied to
the git-ignored `todo/flow-baseline/` before the worktree is removed
([post-pr-merge](skills/post_pr_merge/SKILL.md#step-4-clean-up-pr-worktree--branches)).

**Gaps**: no cached tokens; no review round, reviewer or attempt; rows labelled only `turn`; calibration counts only the
coding stage.

**Example**, `hac#2296`, output tokens: plan 104,000; code 108,000; review 586,000 (6 rounds of 3 reviewers); other
turns 23,000. Review is 71%.

**Decision**: measure about 10 merged cards before optimising, then change one thing at a time, starting with review.

## Acceptance criteria are final at launch

Maintainer, 2026-12-26, for all cards and flows: of 12 recent pull requests 2 met every criterion at the first
independent check, and `holon-agentic-coder#2128` grew from 1 criterion to 11. The engine part is
`holon-agentic-coder#2200`.

Every drafter brief states all three:

- **(a) Real and checkable**: each acceptance criterion names the real command or entry point that shows it and at least
  one failure case. Vague wording such as "in every place" or "everywhere" is replaced by the list of places.
- **(b) Counterexamples first**: before the launch the drafter reads the merged code (`git show origin/main:<path>`,
  `git grep <pat> origin/main`), names the counterexamples an independent checker would try (other entry points and
  callers, resume and retry paths, empty and failing inputs) and writes them into the criteria then, on the card and in
  the intent.
- **(c) Final at launch**: the list is final when the flow starts. A finding of a later check gets its own card, except
  when the pull request makes something worse than on `main`, breaks a hard rule, or a criterion on the list is not met.
  A criterion may be made clearer afterwards, never wider.

Check: `launch_readiness.py` and the wrapper warn on a new launch (`Warning (acceptance-criteria)`) for each intent
criterion that names no command, path, test or failure case. They do not refuse yet, and resumes and amendments are not
checked. The warning is a floor: it does not show that (a) or (b) was done.

## A stoppage is picked up before any other work

Maintainer, 2026-12-29: "this shouldn't be limited to just quota stoppages but any stoppages in the flow. These should
be picked up as the first priority".

**What**: work that has stopped and that nobody handles comes before every other work: ahead of `unmet-acceptance`
cards, unblocking cards and new cards. **Why**: `hac#2185` had no start for 51 h although its blockers were merged, and
the main conversation stood still for 37 h after a usage limit.

- **See them**: `uv run python .agents/scripts/stoppages.py --once` (`--json` for scripts) lists each card In progress
  or Blocked with no live flow and no handler, a hung flow, a merge watcher that is down, a merge that nobody took from
  the queue for 2 minutes or finished within 30
  ([pr-merging.md](pr-merging.md#merge-queue-watcher-maintainer-2026-12-10)) and a board that cannot be read. An
  unreadable board alone wakes nobody before its deadline: one minute after the named reset of the GraphQL quota, else
  15 minutes after the first failed read. All other signs go on, also for a card the board never showed. Cards that wait
  for an open blocker, for the merge or for the maintainer are listed apart, and so is a faulty start of a merged card.
- **Take one**: `stoppages.py --take <card> --by <name>` before working on it. It holds for 30 minutes; the same name
  renews it, a second name is refused, and a stop after the take needs a new one. Whoever works on a card without a flow
  (a harness card, a draft, an independent check) takes it the same way and renews it.
- **A change by hand holds its card**: a card In progress that never had a flow counts as taken while a file in its
  worktree changed within the last 60 minutes. The worktree is named `<type>-<N>-<slug>`, or named once with
  `--take <card> --by <name> --worktree <path>`. Any trace of a flow of that card (log, registry entry, checkpoint, flow
  worktree) switches this off, so a flow that ended without a word is still listed. _Why_: `meta#692` and `hac#2336`
  were listed as stopped while an agent worked on them.
- **Not ours**: flows of another session (Hermes, a terminal) are recognised by their live claim and left out. A card
  whose flow ended unseen is marked once with `stoppages.py --foreign <card>`.
- **Date the note**: write the time into the `## Blocked` entry. A run that stopped after that time is listed again
  until the entry gets an update with its time. An entry without a time explains every stop except a killed flow.
- **A maintainer decision** has its own entry that starts `Blocked by the maintainer's decision on <what> since <time>`.
  Such a card is held and wakes nobody, whatever else the entry names. Strike the entry once the decision is there.
- **An ordered stop** (exit 143) is a stoppage until a comment on the card has a line `Ordered by: <name>`.
- **Woken**: `.agents/scripts/wake_orchestrator.py` runs once per machine and types one line, which names card and kind,
  into the main conversation while a stoppage is untaken. The line is not from the maintainer and approves nothing. The
  main orchestrator lists the stoppages and hands each to its slot orchestrator. Switch, log and limits are in the
  [run-247 skill](skills/run_247/SKILL.md#waking-the-main-conversation).

Check: `launch_readiness.py --intent` refuses every other card while a stoppage is untaken and admits the resume of the
stopped one, also after somebody has taken it. The launcher itself does not ask.

## Every flow stop is diagnosed

Maintainer, 2026-12-26: "when the flows finish the orchestrator should diagnose why it stopped in the cards / we should
also put a guard so it never happens again / we should also create a bug card which links the original card. / the bug
cards should say why it happend and what is being done to fix the issue".

**Why**: on 2026-12-26 seven flows stopped within one hour, and the first cause given for `hac#1845` was wrong because
nobody had read the log.

- **Diagnose at once**: for every stop the slot orchestrator reads the log and writes on the **original card** a comment
  that starts with `Flow stop` and has these lines: `Stopped:` (time from the log), `Cause:` (proven from the log or
  code, or marked likely), `Bug card:` (link), `Guard:` (the test or check that keeps it from happening again), `Now:`
  (what is done to go on).
- **One cause, one bug card** (`type:bug`): search first; a repeat is a comment on the existing card. The bug card links
  the original card and has the sections `Why it happened`, `What is being done` and `Acceptance`, with a criterion for
  a guard that reproduces the stop.
- **Done** only when the guard is in place and fails without the fix.
- **No bug card** for an ordered stop (exit 143) or a wait for a pending base.

Check (read-only): `slot_guard.py` raises `stopped, not diagnosed`, also while the flow runs again, and
`flow_progress.py` shows it, when the newest stop of a card in `.subagent/flow_runs.jsonl` has no newer `Flow stop`
comment whose `Bug card:` line links an existing issue (`.agents/scripts/flow_stops.py`; stops before the rule are not
checked). The bug card's sections and its guard are not checked by a script.

## Slow flows

Maintainer, 2026-12-26: every flow that is not finishing quickly is noted down and inspected by hand, by its slot
orchestrator. The time is what kills the efficiency of a flow, not the number of review rounds.

**Register**: `uv run python .agents/scripts/slow_watch.py` (`--watch` waits for the next new sign) writes new rows to
the git-ignored `.subagent/slow-flows.jsonl`. The committed, append-only copy is `.agents/ledger/slow-flows.jsonl`: from
an own worktree, `slow_watch.py --publish --repo-root <root checkout>` adds the missing rows for a pull request. Readers
see both files. _Why_: a watcher writing a tracked file in the root checkout blocks its fast-forward. A flow enters the
register at the first of these signs: 4 h since its first start; 60 min in review without new code on the branch;
stopped twice; no log line for 30 min; CI red three times.

- **Inspect at once, by hand**: the card's slot orchestrator reads the log, the last rounds and the real commits on the
  branch, not only the flow's own report (`hac#2179` and `hac#2183` reported "applied" for rounds in which no fix
  reached the branch).
- **Write it on the card**: a comment that starts with `Flow inspection` and holds `Cause:` and `Action:` (cut, repair,
  engine card, or "let it finish" with the reason). A cut says what stays and what moves to its own card. GitHub dates
  the comment, so no time is typed.
- **Again**: a new sign, or 4 more hours on a flow older than 4 h, calls for a new comment.
- **Same cause in two flows** is an engine fault: its own card, P1 or higher, ahead of new work.
- **The flow is not stopped** for the inspection. A cut is brought in at its next stop, on the same branch and pull
  request (`--amend-intent`).
- **A stopped flow with a saved resolver patch** may get that fix by hand before the restart, on the conditions in
  [holon-flow.md](holon-flow.md#putting-in-a-saved-resolver-patch-by-hand-until-hac2212-is-installed).
- **Status reports name slow flows first.**

Check (read-only towards flows): `flow_progress.py` and `unblock_cards_and_pr.py` mark a flow that has no such comment
(`slow flow, no recorded cause`, or `over the limit, no decision recorded` past 4 h). `flow_progress.py` lists marked
flows first and shows how each flow's time was spent. Flows on another host are not seen. The engine home for later is
delivery efficiency, `holon-agentic-coder#2029`.

## Push first

Maintainer, 2026-12-29: "look for `every` and change all mechanism to a push where you can"; a timed safety look at
GitHub was rejected too ("are you using polling again?"). _Why_: `hac#2308` was reported 2 min 25 s after its merge by a
4-minute timer, and timers use up the GraphQL quota that the flows need.

| Waiting for                                    | Event                                   | Command                                              |
| ---------------------------------------------- | --------------------------------------- | ---------------------------------------------------- |
| A merge                                        | `gh event listen` per open PR           | `merge_queue_watcher.py` (all), `wait_for.py merged` |
| CI, a new head or the end of one PR            | `gh event listen`                       | `wait_for.py ci <owner/repo> <pr> --sha <head>`      |
| CI on `main`, a new PR                         | repository webhook                      | `main_ci_wait.py <sha> --repo-root <root checkout>`  |
| A flow that starts or ends, a slot, slow signs | process end, change of the flow's files | `slot_guard.py`, `slow_watch.py --watch`             |

- **Events are lost while a connection is down**, so each command looks once when it attaches, attaches again or loses
  its listener. That look replaces the timed one.
- **A failure is named and never ends silently**: a listener that is refused, ends or does not attach within 60 s is
  logged and tried again with growing pauses (5 s to 5 min). `merge_queue_watcher.py --status` alarms when an open PR
  has had no attached listener for 3 minutes. No event says that GitHub answers again, so only a failed read has a
  timer.
- **A process end is no message**: whatever happens between that end and the next start is seen by nobody. A watcher
  that hands over several events keeps running and writes them to a file, as `merge_handover.py` does.
- **"Nothing happened for N minutes" has no event**: one deadline that each event moves on, read from local files.
- **Announce a PR you open**: `touch <root checkout>/.subagent/pull-announcements/<any new name>`. A flow's log and the
  webhook announce it too.
- **Webhooks**: `uv run python .agents/scripts/webhook_events.py --repo-root <root checkout>` forwards `pull_request`
  and `check_suite` of the three repositories to `.subagent/webhooks/events.jsonl` through `gh webhook forward`
  (`gh extension install cli/gh-webhook --pin v0.2.0`; local receiver, signature checked, no text of a payload is kept).
  Its hooks end with it, a second one is refused, and `--remove` clears what a killed run left. GitHub supports the
  forwarder for testing only, so `gh event listen` stays the way for merges and nothing depends on webhooks alone.
- **Killed outright** (SIGKILL), a program cannot end its listeners; the next one that starts ends them.
- **No event exists** for the project board (organisation webhooks need `admin:org_hook`), for the end of a usage limit
  and for signs that are the absence of something. [timed-waits.json](timed-waits.json) lists each script that still
  sleeps, with the reason; `tests/test_timed_waits.py` fails for one that is not listed.

## No flow and no slot slips through

Maintainer, 2026-12-26: "document what you are doing and why you are doing this". Each point states what and why. Engine
home for later: `holon-agentic-coder#2209` and `holon-agentic-coder#2029`.

1. **A start counts only at the first stage line**: the log shows `Entering stage:` after the last preflight step. A
   process id is not a start. _Why_: on 2026-12-26 the resume of `hac#2179` began at 13:12Z, was refused at 13:15Z
   because `main` was red, was reported as running, and was found only at 13:22Z, by chance.
2. **The guard compares board, processes and slots at each change** (a flow registers or ends) and when a deadline
   passes: `uv run python .agents/scripts/slot_guard.py` (read-only) reports a card In progress without a live flow, a
   preflight step open over 10 minutes or a wrapper with no stage after them (a `preflight:base-ci` wait is listed as
   waiting, not running, and alarms only past the larger of `HOLON_BASE_CI_PENDING_SECONDS` and
   `HOLON_BASE_CI_RED_WAIT_SECONDS` plus 450 s, both read from the guard's own environment), a live flow whose card is
   not In progress, fewer live flows than slots and a board it cannot read. It exits only for a new or repeated alarm
   (every 20 minutes), never for a line with a known reason. _Why_: the [slow-flow watch](#slow-flows) sees live flows
   and recently stopped logs, not the board, so a dead flow could vanish and nothing compared board and processes.
3. **A slot orchestrator reports every exit at once**, with the exact reason and who acts next; **the main orchestrator
   answers an alarm in the same turn**: resume, start the next card, or write on the card why it waits. _Why_: the guard
   only raises an alarm, it restarts nothing.
4. **An empty slot always has a written reason** (for example: `main` red with the run id, or the
   [In progress limit](#finish-started-work-before-starting-more)) **and the next cards in order**, in the status
   report; a waiting card carries a body line `Waits for: <reason>`, which the guard lists apart, struck when the wait
   ends. _Why_: the maintainer must see at once whether a place is empty on purpose.
5. **Red `main`**: look at once, rerun a flaky job, file or name the card, and resume the waiting flows on green. _Why_:
   one flaky test stopped three starts. The engine part is `holon-agentic-coder#2209` (a refused flow waits and starts
   by itself); points 1 and 3 can shrink once it is installed.
6. **The guard runs in every session**: the session start checklist starts it, and it is started again after each alarm
   (it exits to report) and after a compaction. _Why_: a guard that is not running reports nothing, and silence reads as
   "all is well".

## Small causes are fixed by hand

Maintainer, 2026-12-26: "small problems are supposed to be fixed - use hand written code if you have to". The order of
work is in the [delivery recovery plan](../docs/delivery-recovery-plan.md).

**What**: when a flow stops because of a small engine or test fault, the main orchestrator has it fixed at once by a
hand-written pull request in the target repository instead of a new flow, only when all of these hold:

- it is small and changes only the cause, in its own worktree;
- a test fails without it, and the whole-tree checks are run by name;
- no gate, budget or ratchet is loosened;
- an independent check has passed, and the maintainer merges;
- several small fixes go into one pull request, so that `main` moves once.

**On top of the card limit** (maintainer, 2026-12-26): these fixes do not count against the limit of cards In progress,
for at most 3 `holon-agentic-coder` pull requests of this kind at a time. The card of such a fix carries the `Hand edit`
note as a `## Hand edit` section in its body; never add that heading to a card that a flow delivers. `slot_guard.py` and
`check_board_invariants.py` (`wip-limit`) recognise the fix by it (`hand_fix_cards.py`); a fourth one counts.

**Why**: small faults were restarted around instead of fixed, so they stopped the next flow too.

**Every hand edit is noted** (own pull request, a commit put onto a flow's branch, or a restored branch), in a note that
starts with `Hand edit` and has the lines `What:` (commit, files), `Why by hand:` (why Holon could not do it itself),
`Not needed next time when:` (the concrete change) and `Card:` (link; search first, file one if there is none). In an
own pull request it is a section of the body, otherwise a comment on the original card. _Why_: a hand edit that is not
turned into an improvement will be needed again.

**Excuses are not a diagnosis**: a report says what is being done. A cause of lost time, slow CI included, is
improvement work of its own with priority, not a reason to report.

## The main orchestrator looks ahead

Maintainer, 2026-12-26: "flow getting in each other's way is why the orchestrator is so important".

**What**: before a pull request is offered for merge and after each merge, check which running flows then conflict
(`git merge-tree` of all heads against each other and against `main`; the script `merge_forecast.py` is coming), get the
solution prepared before the flow stops, and name the merge order in the status report.

**Why**: flows that change the same files ran side by side without a look at what a merge would do to the others.

## Report waiting maintainer decisions with a recommendation

Maintainer, 2027-01-01: "from now on tell me the decision that is waiting on me and give the recommendation for the
decision. after each turn if there's any decision waiting on me tell me."

- **When**: at the end of every turn in the main conversation whenever any decision or action is waiting on the
  maintainer—including ready non-draft `MERGEABLE`/`CLEAN` pull requests awaiting merge, cards blocked on a maintainer
  decision, `--accept-resume-failure` approvals, or open operational/design choices.
- **How**: end the reply with a concise **Waiting on you** section listing each waiting decision explicitly together
  with a concrete recommendation (what to pick or merge, and why in one sentence).
- **Live state only**: check live GitHub / `merge_handover.py --list` / board state before listing a PR or card as
  waiting on the maintainer; never echo waiting items from memory. If nothing is waiting on the maintainer, omit the
  section (or state none).

## Finish started work before starting more

Maintainer, 2026-12-24: "the delivery efficiency principals are we pick up unmet criteria first / we pick up work that
unblocks blocked work / we limit the number of in progress to the number of slots". Also: "we're supposed to finish more
than we started".

1. **Unmet acceptance criteria first**: `unmet-acceptance` cards, then parents with undelivered acceptance criteria.
2. **Then unblocking work**: cards that an original card in `Blocked` waits on. The rest of the pick order follows
   "Finish more than you start".
3. **In progress never exceeds the slot count** (`slot_keeper_queue.DEFAULT_CAP`, or the ordered number). At the limit
   no card enters `In progress`, not even an `unmet-acceptance` one: the next place that frees goes to it. Above the
   limit, only cards already `In progress` are worked. A slot idles when the limit is reached. Up to 3 hand fixes come
   on top (see "Small causes are fixed by hand").

- **What counts as In progress**: a card with a running flow, an open PR not yet `In review` (on hold included), or an
  active measurement or harness edit. A card with none of these leaves the column.
- **Parents** do not sit in `In progress`; see
  [pr-merging.md](pr-merging.md#parent-and-child-cards-for-slices-maintainer-2026-12-18).
- **Check**: `check_board_invariants.py` rules `wip-limit` (count above the cap, which `--cap` overrides, or an
  `unmet-acceptance` card waiting in `Ready` while a card started later is In progress) and `parent-in-progress`. Engine
  home: hac#2030 (epic hac#2029).

## Unblock the original card first

Maintainer, 2026-12-18: "there are many blocked cards. When things are blocked we should be creating new cards and put
all our effort into unblocking the original issue. We should also document why the original card was blocked. The
general principle is we should try to finish as many original cards without picking up other cards even though that may
seem more efficient use of LLM."

- **Document the block.** A blocked card gets a `## Blocked` section at the top of its body naming the exact blocker
  (PR, card, flow, file, decision or external state), why it blocks and what unblocks it. The section stays, struck
  through, after the block clears, for history. Check: `check_board_invariants.py` rule `blocked-card-explains-itself`
  flags an open card in `Blocked` without that section.
- **Create the unblocking card at once.** For every blocker that work can remove, create a NEW card (a child or
  sub-issue, or a linked card) and add a GitHub "blocked by" dependency from the original card to it.
- **Pick unblocking cards first.** They rank directly after `unmet-acceptance` cards and ahead of resumable flows,
  launch-ready intents and every new card; all available effort goes into them until the original card is unblocked.
- **Maintainer-only blockers.** A blocker only a maintainer can clear becomes a `type:task` card that names the
  decision, and is reported. HAC home: the slot-orchestrator program (`holon-agentic-coder#1535`, hac#2030) picks
  unblocking cards second.

### Dependencies on the issue and the pull request

Maintainer, 2026-12-25: "the dependencies and blocked by should be documented on the issue and the pr". A dependency is
recorded on both sides, the blocked one and the blocker, and on the issue and its open PR. Every update lands in the
same step as the event that causes it (blocker found, PR opened, paused, resumed, merged or closed).

- **Blocked issue**: `## Blocked` at the top of the body, one entry per blocker,
  `Blocked by <issue URL> (PR <PR URL>) since <date -u>: <reason>. Unblocks: <what>.`, plus the GitHub "blocked by"
  relation to the blocker's issue.
- **Blocker issue**: `## Dependencies` at the end of the body with a `Blocks:` line naming every issue it blocks.
- **Every open PR of either**: this block at the end of the PR body, with both lines; a side with no entry reads
  `nothing`.

```markdown
<!-- dependencies:start -->

## Dependencies

Blocked by: https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/2126 (hac#2099): its amendment must merge
Blocks: nothing

<!-- dependencies:end -->
```

Keep each `Blocked by:` and `Blocks:` entry on one line, repeat the line for a second entry, and put the reason after
the first colon following the references. The blocker side of the same example: issue hac#2099 carries `## Dependencies`
with `Blocks: hac#2054 (and PR #2111)`, and PR #2126 carries
`Blocks: https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/2054 (hac#2054, with PR #2111)`.

- **Clearing**: strike the entry through and add `Cleared <date -u>: <how>`; never delete it. Once nothing live remains
  on a PR line, add a line reading `nothing`. A merge strikes the entry on every issue and PR it unblocks, and the
  merged blocker's `Blocks:` entry.
- **A blocker without an issue** (a maintainer decision, external state) has a `## Blocked` entry and a `Blocked by:`
  line in words; it becomes a `type:task` card as above.
- **Check**: `check_board_invariants.py` rule `dependencies-on-issue-and-pr` flags a missing, one-sided or stale record
  on open cards and open PRs. The engine replaces a PR body on review start and drops this block
  (`holon-agentic-coder#2145`), so whoever resumes or finishes a flow checks the block and restores it.

### 7. Skill Subagents and Delegation (maintainer rules)

- **Harness operations run through their skills in subagents, never inline** (maintainer, 2026-11-23): flows
  (`holon-flow`), conflict resolution (`resolve-conflict`), review loops and calibration (`pr-review-loop`). A quick
  manual check does not excuse skipping the skill. When a resolve-conflict subagent escalates a code conflict, spawn a
  new one a tier up with the decision in its prompt; the main orchestrator only decides and delegates.
- **Name every subagent**: description `#<PR> - <what>` (or `issue <N> - <what>` before a PR exists), and set its name
  field too (`pr<PR>-<what>` or `issue<N>-<what>`, letters, digits, `_` and `-` only).
- **Keep the main orchestrator for coordination** (maintainer, 2026-11-24, narrowed 2026-12-29): the
  [main orchestrator](#two-orchestrators) only manages slot orchestrators and answers the maintainer. Every
  investigation, measurement, edit and test goes to a background agent on the lowest tier that fits.

### 7a. Merges never hold flow slots (maintainer, 2026-12-10)

Waiting on merges is never a reason to hold flow slots (CF-0182).

- An open PR matters only when its files overlap the touch set of a particular issue; that issue alone waits. Every
  other issue the [In progress limit](#finish-started-work-before-starting-more) admits is drafted and launched straight
  away.
- A big issue is split into the largest separately mergeable slice with the highest risk-adjusted EV per slot-hour
  (sweeps per 7c for uniform mechanical work) and that slice is launched; it is never skipped.
- Watching for merged PRs and running post-merge are side jobs and never hold a launch.
- Start the merge-queue watcher at session start and restart it whenever it stops; it runs post-merge per batch as PRs
  merge ([pr-merging.md](pr-merging.md#merge-queue-watcher-maintainer-2026-12-10)). Never report a PR as ready or
  waiting for merge from memory without reading live `gh pr list` or `merge_handover.py --list` first (`CF-0380`).
- Keep a drafter running only while the In progress limit admits another card and fewer than 3 drafted intents wait,
  following the pick order; never draft to keep a slot or the local LLM busy. Tell it to split big issues rather than
  skip them.
- Drafters and intent-amending drafters run on the middle tier ([model-tiers.md](model-tiers.md#harness-roles)); an
  amendment of an intent that halted on scope runs one tier up. Brief each drafter for one intent, so its context stays
  small; run several drafters side by side when more intents are needed.
- **Compatibility plan in every intent that introduces something new (maintainer, 2026-12-10)**: an intent whose goal
  adds a new tool, gate, check, dependency, workflow job, flag, schema, format, script or field, or whose scope adds a
  new workflow, `check_*` script or hook, states its compatibility plan in its assumptions or constraints: what runs
  side by side with what it replaces, how both are checked, and the condition that retires the old one in a later slice
  ("retires nothing" when nothing is replaced). `launch_readiness.py --intent` refuses an intent without one
  (`Refused (compatibility)`); the wrapper preflight step is holon-agentic-coder-ref-metadata#324. See
  [instructions.md](instructions.md).
- Automatic check: tracked by holon-agentic-coder-ref-metadata#303 (flag fewer live flows than the slot cap with no
  drafter running; to be narrowed to flows the In progress limit admits).

### 7b. How drafters slice self-improvement work (maintainer, 2026-12-10)

Drafters maximise risk-adjusted expected value per slot-hour; entropy and risk are constraints to keep low, not the
objective (maintainer, 2026-12-10). Metric and signal definitions are in
[self-improvement-audit.md](self-improvement-audit.md#how-issues-are-sized): `risk_adjusted_ev_per_slot_hour` = sum over
merged flows of actual EV x 1[merged without re-cut] / total slot-hours (wrapper start to PR ready, including halted,
resumed and re-cut attempts and merge-queue wait). Entropy (outcome spread) and risk (P x cost of a bad outcome) are
tracked separately; neither is assumed to imply the other.

- Self-improvement work is ambitious: on finding a specific improvement (e.g. the shallow-wrapper count), think big and
  complete it in at most 2 turns using large increments (e.g. 256 -> under 100, then -> 0). Fall back to multiple
  smaller turns only if large increments prove too hard. Size each issue to one such improvement, not to an aspect
  score.
- Pick the largest slice whose risk-adjusted EV per slot-hour is highest, bounded only by file overlap with running
  flows and open PRs, hard budgets (module budgets, file-size and complexity gates) and the ratchet-file solo rule. The
  old "at most 3 files per slice" drafting habit does not apply.
- Fewer, bigger PRs: every extra PR costs a CI run on the merged head, a post-merge pass and conflict exposure for every
  later PR. The merge cost to measure is the maintainer's ready-to-merge wait (about 1 h per PR, independent of size);
  the merge queue is disabled (2026-12-14), so there is no queue wait or queue CI time. On 2026-12-10 slices of 8-14
  files landed 1-3 EV below prediction while flows of 20-43 files landed 2-5 above, and one improvement became about 13
  PRs.
- Sizing policy (audit of 718 flow PRs, `docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md`, holon-agentic-coder#899):
  spread and concerns predict risk more than file count; delivered change per slot-hour rises with size; actual EV per
  PR does not vary with size.
  - **Cap concerns, not files.** A concern is one kind of change: one improvement applied uniformly (inlining wrappers,
    adding types, one bug fix). One concern per slice.
  - **A uniform mechanical change is one concern however many directories it spans**: never split it by directory or
    package; run it as a sweep (7c), one solo PR up to about 150 files.
  - **Directory/package spread is a risk proxy for heterogeneous changes only:** a slice mixing kinds of change keeps to
    at most 2 non-test source directories and one package; with more than 2 concerns, 14 or fewer files and 1,000 or
    fewer lines, or split by concern.
  - **Never split a uniform mechanical improvement just to raise EV per slot-hour.** The calibrator scores EV per PR on
    a capped scale, so splitting inflates EV per slot-hour (Goodhart); this holds until EV is scored in proportion to
    the improvement delivered (holon-agentic-coder#900).
  - **Review stop rule:** a PR past 4 total review iterations halts and is re-scoped instead of iterating (EV per
    slot-hour falls from 14.7 to 6.1 at 4 or more iterations; review-loop non-convergence is the top halt cause; engine
    cap tracked by holon-agentic-coder#1379).
  - **Halt-rate ceiling:** watch a rolling 20-PR halt rate per size band (small <15, medium 15-30, large >30 files);
    above 0.25 in a band, shrink that band's concern cap.
  - **Tokens are a budget to use fully**, not a cost to save: no scoring formula may prefer a slice for using less
    quota.
- Keep risk low without shrinking the slice: one concern per intent (low entropy), mechanical and uniform changes
  grouped, files no running flow or open PR touches.
- Whole-tree ratchet files go in a final solo slice.
- Each intent records its predicted EV, file count, concerns and estimated P(clean finish), so the audit can calibrate
  them against the outcome (holon-agentic-coder#899 fits the size -> EV/risk curve and replaces these estimates with a
  planner rule).
- **Forward test F3 vs F4:** drafters record both scores per intent before launch: F3 = (E[V] - lambda x RISK - mu x
  ENTROPY) / (slot-hours + queue hours), lambda = mean slot-hours lost per bad outcome x portfolio EV per slot-hour
  (about 95), mu = 1; F4 = E[V] x P(clean) / (slot-hours + queue hours + w_m x maintainer merges), w_m = 1. They tie in
  the backtest; judge on paired regret over at least 30 flows.
- **Slices are child cards (maintainer, 2026-12-18; card tree = intent tree)**: when a drafter cuts a slice that does
  not cover the whole acceptance of its issue, it creates the child card in the same step (never pre-splits
  speculatively): a sub-issue of the parent
  (`gh api repos/<o>/<r>/issues/<parent>/sub_issues -f sub_issue_id=<child id>`) holding only the slice's acceptance
  criteria copied verbatim, the parent's `type:` and `priority:` labels and Priority field, on Project #2; annotates
  each of those acceptance criteria on the parent `(slice: <repo>#<child>)`; writes the intent with the child as its
  issue and `Closes #<child>` plus `Refs #<parent>` for the PR; and gives any acceptance criterion no PR can meet its
  own `type:task` child. The parent is never launched and is drafted from next while it has undelivered acceptance
  criteria and no child in flight. Rule and checks:
  [pr-merging.md](pr-merging.md#parent-and-child-cards-for-slices-maintainer-2026-12-18).
- Automatic check: tracked by holon-agentic-coder-ref-metadata#304 (flag an improvement that has taken more than 2
  attempts without large increments).

### 7c. Sweep windows for uniform mechanical improvements (maintainer, 2026-12-10)

Maintainer decision 2026-12-10 ("yes sweeping change"): a uniform mechanical improvement runs as a SWEEP, one solo PR,
not as many slices. Why: CI runners (macOS) and maintainer merges are the bottleneck, not slots; EV is scored per PR on
a capped scale, so splitting inflates EV; the 718-PR audit tied risk to mixed concerns and non-converging review, not
size.

- **When to open one:** the improvement is one concern applied by one rule everywhere (inline wrappers, add types,
  rename a symbol, swap an API) and CI on its PR passes the full suite (maintainer, 2026-12-26).
- **Drain:** stop launching new flows whose touch set hits the affected package; let running flows and their open PRs
  finish (never stop a running flow); then launch the whole remaining improvement as one solo flow on fresh
  `origin/main`.
- **Fill other slots:** while the window drains and the sweep runs, other slots take disjoint work (the other repository
  or other packages) only within [the In progress limit](#finish-started-work-before-starting-more), and only on cards
  that advance an original card.
- **Cap:** about 150 files, only when all hold: the change is uniform, CI on the PR passes the full suite, and the PR
  body states the rule applied so reviewers check a pattern, not every line. Otherwise fall back to 7b limits.
- **Behavioural changes stay small:** one concern; when mixed, 14 or fewer files and 1,000 or fewer lines.
- **Module splits:** 2-3 modules per PR, since each split needs its own design.
- **Record:** each sweep records predicted EV, file count, P(clean) and slot-hours (including the drain wait), so
  holon-agentic-coder#899 can compare sweeps with slices.

### 8. Coordinator failure ledger

`.agents/ledger/coordinator-failures.jsonl` records the coordinator's own mistakes (maintainer, 2026-11-27); the target
repositories' ledgers stay for flows and never reference harness paths. It is append-only, one JSON object per line;
corrections are new lines with `supersedes`. Fields: `id` (`CF-0001`...), `created_at` (ISO UTC), `session_date`,
`category` (brief, readiness-check, overlap-scheduling, intent-scope, measurement, conflict-handling, bookkeeping,
verification), `failure`, `my_part`, `cost`, `rule`, `refs`. Append an entry for every halt, park, wasted run, false
readiness or wrong brief before moving on. Check every brief, readiness check and launch against its rules. Validate
with `uv run python .agents/scripts/check_failure_ledger.py`.

After every subagent returns, run `uv run python .agents/scripts/check_main_worktrees.py`; a non-zero exit is a
coordinator failure to record in the ledger and report at once. The git-safety rules are enforced by a hook and a PATH
wrapper (see [worktrees-and-git.md](worktrees-and-git.md#-enforcement-not-briefs)).
