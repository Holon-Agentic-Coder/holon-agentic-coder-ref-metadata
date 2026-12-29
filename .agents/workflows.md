# Agent Workflows & Task Lifecycle

This document describes the workflow protocols you must follow when executing a task or coordinating code updates.

**Who does what** ([two orchestrators](coordination.md#two-orchestrators)): the main orchestrator picks and orders cards
and never does a task's work inline; a slot orchestrator takes only the card in its brief through this cycle to merge.

---

## 🔄 Task Lifecycle (GitHub Issues + Project #2)

All work is tracked as GitHub Issues on [Project #2](https://github.com/orgs/Holon-Agentic-Coder/projects/2). The board
column is the single source of truth for workflow status: `Ready`, `In progress`, `In review`, `Blocked`, `Done`.

- **Issue refs** are written `hac#<N>`, `coh#<N>` or `meta#<N>` (for example `hac#880`; maintainer, 2026-12-17)
  everywhere an issue is named: briefs, intents' harness-side notes, subagent names and harness commit messages. Short
  forms: `hac` = Holon-Agentic-Coder/holon-agentic-coder, `coh` = Holon-Agentic-Coder/holon-coherence, `meta` =
  Holon-Agentic-Coder/holon-agentic-coder-ref-metadata (this harness repo). Tools and scripts that parse refs (for
  example `--issue holon-agentic-coder#N` for `run_holon_flow.py`, `gh --repo` arguments) keep the full form until they
  accept the short one. Launch flags stay `--issue <repo>#<N>` in the full form. Never put an issue ref into a target
  repository's files, commits or PR text beyond the `Closes #N` link GitHub needs.
- **Creating an issue**: `gh issue create --repo Holon-Agentic-Coder/<repo> --title "<title>" --body-file <file>`, then
  add it to Project #2 (`gh project item-add 2 --owner Holon-Agentic-Coder --url <issue-url>`) and set its Status and
  Priority field in the same step, never leaving an item without them. The body carries the evidence, the proposed
  change and a `## Acceptance` checklist of `- [ ]` items; the issue labels hold metadata only (priority, type, area,
  component), never a status. Each criterion names the real command or entry point and at least one failure case, and
  lists the places instead of "everywhere"; the list is
  [final at launch](coordination.md#acceptance-criteria-are-final-at-launch).
- **Reading an issue**: `gh issue view <N> --repo Holon-Agentic-Coder/<repo> --json title,body,state,labels`. The
  helpers `.agents/scripts/gh_card_intent.py`, `gh_card_parse.py` and `gh_cross_host_checkpoint.py` parse the card and
  acceptance checklist and carry a flow's checkpoint between hosts.
- **Notes**: launch, progress and parked notes are issue comments (`gh issue comment <N> --repo ... --body "<text>"`);
  GitHub stamps them, so no timestamp is typed.
- **Status**: move the card between Project #2 columns with `gh project item-edit`; `In progress` when work starts. A
  card moves to `In review` when its flow reports the PR ready, even when only some acceptance criteria are met,
  provided every acceptance criterion has been verified against the PR diff (each met one ticked with a comment citing
  PR + head SHA), every unmet one is named with why this PR cannot meet it and where it will be delivered, and
  deliberate slices live on child cards (the parent keeps the full `## Acceptance`). `Done` still requires every
  acceptance criterion ticked and verified, the change merged to `main` and CI green. The issue body then starts with a
  `## Pull request` section (URL + head SHA), with either `Closes #N` (all acceptance criteria met) or `Refs #N` plus
  `Partial: N of M acceptance criteria met` naming each unmet one; a deliberate slice is a child card whose PR says
  `Closes #<child>` and `Refs #<parent>` (see
  [pr-merging.md](pr-merging.md#parent-and-child-cards-for-slices-maintainer-2026-12-18)). Before `Done`, a comment-only
  criterion is copied into the body's `## Acceptance`, or marked `- [x] ~~<text>~~ superseded by <decision/PR>`. The
  issue state (`OPEN`/`CLOSED`) must agree with the column.
- **Timestamps**: when a harness file needs one, run `uv run python .agents/scripts/stamp.py now`; ledger rows are added
  with `uv run python .agents/scripts/stamp.py ledger-append <category> ...`. Never type a time.
- **Committing harness files**: commit only through
  `uv run python .agents/scripts/harness_commit.py "<message>" <paths...>`. It takes an exclusive lock
  (`.git/harness-commit.lock`), waits for an empty index, formats Markdown with prettier, stages only the named files,
  validates the staged blobs (audits, failure ledger; never the working tree), commits, and pushes (pull --rebase on
  rejection). It refuses `main`, directories and an empty path list, and unstages on every failure.

### 1. Task Acquisition

- Look at the `Ready` column of Project #2. Select a card, honouring `unmet-acceptance` first; a parent card (full
  acceptance, sub-issues) is never launched itself: take its child, or have the drafter cut the next child from its
  undelivered acceptance criteria.
- If no card matches the user's request, create a new issue (see above) and add it to the board.
- Move the card to `In progress`.

## ❓ Questions Upfront, Then Unattended

Once the operator has specified a task, agent work is **autonomous by default**. Stopping to ask "shall I continue?"
mid-task is a defect, not courtesy: the operator has already authorised the work and is paying for the round trip.

1. **Surface every unknown before starting, in one batch.** Before touching anything, write out all the decisions the
   task leaves open that you would otherwise have to guess or ask about later -- scope, which repo/branch, acceptance
   criteria, destructive actions, fallback behaviour, what to do if a gate fails. Ask them together, once, at the start.
   If a question can be answered by reading the repository, reading a ledger, or running a probe, **do not ask it**:
   measure it.
2. **Then run to a terminal state without checkpoints.** Do not pause for approval between steps of an authorised task,
   do not summarise and wait at an intermediate stage, and do not end a turn on a confirmation question when the next
   action is already authorised. Report at the end, or when genuinely blocked.
3. **Decide the unanticipated conservatively, log it, keep moving.** When something unforeseen appears mid-task, choose
   the conservative option, record the decision and its rationale, and state it in the final report. A question that
   arises after work has started is answered this way, not by interrupting the operator.
4. **The standing exceptions stay absolute.** Merging a PR (human-only, [pr-merging.md](pr-merging.md)), destructive or
   irreversible actions (force-pushing a shared branch, deleting worktrees or branches before a merge is confirmed,
   writing to a `main` worktree, spending real money or quota beyond the task's scope), and any newly discovered scope
   beyond what was asked. Those stop and ask; nothing else does.
5. **Local-runtime serial dispatch is not a blocker to ask about.** On a local model runtime, run delegable children one
   at a time and keep going; do not stop and ask whether to relaunch a child.

`holon-agentic-coder#952` ports the same contract into the flow itself, so the sandboxed role agents inherit it: the
Intent stage asks everything once, and an intent with unresolved questions is not executable.

---

### 2. Implementation Cycle (The Holon Flow)

Changes to target codebases are authored by the flow, not by hand. Run the five stages in order; each stage produces the
branch and ledger record the next one consumes (see invariant 8 in [rules.md](rules.md)).

- **Intent**: Write the intent JSON (`description`, `goal`, `slug`, optional `target_branch`) and run
  `./holon intent <file>` to open the `I-.../_` branch and append to `holon-knowledge/ledger/intents.jsonl`. Encode the
  sandbox constraints the executor must respect inside `goal`, plus this sentence: "Code is self-explaining: no
  docstrings and no comments except '# why:' comments that record a reason the code cannot show." Request repeated test
  runs only when the change must measure performance, with an explicit N, each run under pytest-xdist (invariant 19 in
  [rules.md](rules.md)).
- **Plan**: Run `./holon plan <intent_branch> --agent <agent> --model <model>`; review the generated `plans/P-*.md` and
  the predicted metrics recorded in `plans.jsonl` before proceeding.
- **Execute**: Run `./holon execute <plan_branch> --agent <agent> --model <model>`. Verify the pushed `E-...` branch is
  a real descendant of the plan branch (`git log --format='%H %P'`) and that the codebase tree survived -- an
  `executions.jsonl` `status: success` does not prove it.
- **Review**: Run the `pr-review-loop` skill until the ensemble reaches consensus approval. Never merge (see the
  Human-Only rule below).
- **Calibrate**: Run `holon calibrate <execution_branch>` to commit predicted-versus-actual deltas. This is a
  **pre-merge** stage: merging consumes the `E-...` branch it reads (holon-agentic-coder#933). Push the dedicated
  `/calibrated` branch, and for Pull Requests, also merge/fast-forward the calibration commit into the PR head branch
  and push so that the calibration report is included in the PR diff and lands on `main` when merged.
- **Document**: Add a comment on the GitHub issue explaining how the task was resolved, including the intent, plan, and
  execution branch names.
- **Post-merge** (on detecting the human's merge of a target repository PR; harness PRs are exempt): close the delivered
  issue(s) with a summary, move their cards to `Done`, and recommend the next set of concurrently runnable issues
  (disjoint touch sets, dependencies honoured) to the maintainer. See the Post-Merge Protocol in
  [pr-merging.md](pr-merging.md).

**Always drive changes with `holon flow <intent.json>` directly.** `holon flow` is the mandatory orchestrator for the
entire 5-stage lifecycle. Never use ad-hoc wrapper scripts (such as `holon-stage.sh`) or disconnected manual stage
commands when executing tasks. When resuming an in-flight pipeline after fixing a blocker, turn timeout, or falling back
across model tiers, use `holon flow <intent.json> --from-stage <stage>` or `--checkpoint <checkpoint.json>`.

- **Model Ladder & Quota Fallback**: follow the canonical default runner, active-runner fallback ladder, and No
  Cross-Runner Switch rules in [holon-flow.md](holon-flow.md#-sole-change-path-the-holon-flow) and
  [model-tiers.md](model-tiers.md); continue from the current stage/checkpoint without restarting completed stages, and
  ask the maintainer before switching `--agent` across runners.
- **Ledger-Only Conflicts Do Not Require Test Runs**: When merging or rebasing `origin/main` into a Holon flow branch
  and the conflict is confined entirely to `holon-knowledge/ledger/*.jsonl`, running test suites is not required. Keep
  main's ledger file exactly as on main, in main's order, and append only the branch's own rows (ordered by `created_at`
  among themselves); never move or re-sort a row already on main. Verify all lines parse as valid JSON, commit, and push
  directly.
- **Mandatory Target-Branch Conflict Resolution Before Review Approval & Calibration**: Before posting an `APPROVED`
  consensus review to GitHub or running `holon calibrate`, always check
  `gh pr view <pr> --json mergeable,mergeStateStatus`. If the PR is `CONFLICTING` or `DIRTY` against `origin/main`,
  immediately fetch `origin/main`, merge it into the execution branch, resolve the conflicts (ledgers: main's rows
  unchanged, the branch's own rows appended), commit, and push to `origin`. Never post approval or calibrate while a PR
  is conflicting.

### 3. Task Completion

- Change the status field to `completed`.
- **Format Before Commit (Harness vs Nested Target Worktrees)**:
  - **In the harness (`holon-agentic-coder-ref-metadata`)**: Format all markdown files by running
    `npx prettier --write "**/*.md"`.
  - **In nested target worktrees (`apps/<project>/<branch>/`)**: Prettier resolves configuration upward and will
    erroneously find the parent harness's `.prettierrc.json` (`printWidth: 100`, `proseWrap: always`), which target
    repositories do not carry. A repo-wide `prettier --write "**/*.md"` in a nested worktree reflows unrelated documents
    and breaks CI hygiene checks. Inside nested target worktrees:
    1. Format **only the changed files**: `npx prettier --write <changed_files>`.
    2. Scope Prettier to the target repository's own configuration if it defines one, or pass `--no-config` if it does
       not.
    3. Always verify with `git diff --stat` before committing that no unintended files were touched.
- Commit the changes on your own feature branch/worktree (creating one is allowed autonomously; never commit in a `main`
  worktree).
- Squash all branch commits relative to the `main` branch into a single commit, rule 4 exemptions excepted: a branch the
  Holon flow or a review loop drives keeps one commit per pass and is never squashed.
- **Dependencies**: when you open, pause, resume or close a PR, update the dependency records on the issue and the PR,
  both sides, in the same step ([coordination.md](coordination.md#dependencies-on-the-issue-and-the-pull-request)).
- **Pushing your own feature branch is allowed autonomously** (see step 5 below). Never push `main`, never push a branch
  another agent owns, and never push from a `main` worktree.

---

## 📥 Target Repositories Setup (Git Worktree)

To work with codebase repositories within this metadata repository, you must clone them as Git bare repositories and
check out branches as Git worktrees. This allows running multiple tasks on different branches simultaneously under a
clean directory structure.

### 1. `holon-agentic-coder` (Primary Fractal Intent Evolution Engine)

1. **Clone the repository as bare** into the hidden `.git` folder of the `apps/holon-agentic-coder` directory:
   ```bash
   git clone --bare git@github.com:Holon-Agentic-Coder/holon-agentic-coder.git apps/holon-agentic-coder/.git
   ```
2. **Navigate into the git database directory and configure fetch refspec**:
   ```bash
   cd apps/holon-agentic-coder/.git
   git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"
   git fetch origin
   ```
3. **Set up worktrees for your branches**:
   - **For the `main` branch** (checked out to `apps/holon-agentic-coder/main`): This is the primary active branch
     tracking `origin/main`.
     ```bash
     git worktree add ../main main
     ```
   - **For a specific feature branch `{branch_name}`** (checked out to `apps/holon-agentic-coder/{branch_name}`): All
     development and feature changes must be created in their own dedicated worktree off `origin/main` with
     `--no-track`:
     ```bash
     git worktree add --no-track -b {branch_name} ../{branch_name} origin/main
     ```

### 2. `holon-coherence` (Optimization Gateway & Wire Telemetry)

1. **Clone the repository as bare** into the hidden `.git` folder of the `apps/holon-coherence` directory:
   ```bash
   git clone --bare git@github.com:Holon-Agentic-Coder/holon-coherence.git apps/holon-coherence/.git
   ```
2. **Navigate into the git database directory and configure fetch refspec**:
   ```bash
   cd apps/holon-coherence/.git
   git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"
   git fetch origin
   ```
3. **Set up worktrees for your branches**:
   - **For the `main` branch** (checked out to `apps/holon-coherence/main`): This is the baseline active branch.
     ```bash
     git worktree add ../main main
     ```
   - **For a specific feature branch `{branch_name}`** (checked out to `apps/holon-coherence/{branch_name}`): All
     development and feature changes must be created in their own dedicated worktree off `origin/main` with
     `--no-track`:
     ```bash
     git worktree add --no-track -b {branch_name} ../{branch_name} origin/main
     ```

---

## 🌿 Git & Commit Guidelines

To maintain clean repository history, follow this Git workflow:

1. **Branching & Worktree Isolation (One Worktree Per Agent)**:
   - **Every agent works in its own worktree, and works exclusively there.** Give the worktree and branch your agent or
     issue identifier so concurrent agents never share a directory or a branch (e.g.
     `apps/holon-coherence/fix-27-host-local-llm-routing` for branch `fix/27-host-local-llm-routing`). Never edit,
     commit to, or reuse another agent's worktree or branch. Name it by whichever of these applies:
     - The checkout tracks a **Holon flow (`holon flow`)**: The worktree is named `apps/<project>/flow-<slug>`. It is
       provisioned at the start of the flow (holon-agentic-coder#1071) and **persists across all 5 stages** (Intent
       $\rightarrow$ Plan $\rightarrow$ Execute $\rightarrow$ PR Review Loop $\rightarrow$ Calibrate). Opening a PR does
       NOT rename or recreate the worktree; the review loop and calibration reuse `flow-<slug>` directly.
     - A **standalone PR review** is triggered where **no local worktree exists**: If an ad-hoc review (`/pr-reviewer`,
       `/pr-review-loop`) targets an existing remote PR and no local worktree is checked out for that branch, provision
       `apps/<project>/pr<N>-<slug>`. If a local worktree (`flow-<slug>`) is already checked out, reuse it directly
       instead of creating a redundant checkout.
     - **No Holon flow branch** is involved: the directory carries the **GitHub issue number**,
       `apps/<project>/<type>-<N>-<slug>` for branch `<type>/<N>-<slug>`. Open the issue first if the work is not
       tracked yet.
     - The worktree is **temporary**: make the name state its purpose in full,
       `apps/<project>/<purpose>-<subject>-<qualifier>` (e.g. `verify-pr61-agent-output-redaction`,
       `repro-0028-proxy-port-conflict`). Opaque names (`tmp`, `wip`, `scratch`, `test1`, or letter suffixes such as
       `resolve-a` / `calib-b`) are prohibited, because `git worktree list` exposes only path, commit and refname and a
       cleanup pass cannot attribute what it cannot read. Remove it when the purpose is done.
   - **Never develop or make code changes directly on the `main` worktree in `apps/holon-agentic-coder` or `main`
     worktree in `apps/holon-coherence`.** Those checkouts are the **user's playground**: no edits, staging, commits,
     stashes, resets, cleans, checkouts, builds, stray files, or local-state mutation of any kind (including `.venv/`,
     caches, and generated artifacts).
   - **A flow never runs in the `main` worktree, even when its target is `main`.** Naming `main` selects the repository
     and base branch only; run `holon flow` in a dedicated `flow-<slug>` worktree cut from `origin/main` (the
     `holon-flow` skill's script creates it). Keep `main` on `main`, identical to `origin/main`, and build images from a
     separate worktree.
   - **Autonomous branch creation is allowed.** Do not wait to be asked: create the worktree and branch yourself, then
     work exclusively inside it. Inside your own worktree you have full latitude to edit, commit, squash, test, and
     rebuild images.
   - For `apps/holon-agentic-coder/`, a dedicated Git worktree (e.g. `apps/holon-agentic-coder/feat-<name>` branched off
     `origin/main`) is where you build images, inspect code, run verification, and operate the harness. It is **not** a
     surface for authoring changes: every `holon-agentic-coder` source change is produced by the Holon flow (invariant 8
     in [rules.md](rules.md) and the Sole Change Path in [holon-flow.md](holon-flow.md)), so hand-authoring or
     hand-committing that repository's source from a worktree stays prohibited.
   - **Sole Change Path — Holon Flow is the Only Option**: `holon flow <intent.json>` is not merely a preferred option;
     it is the **sole and exclusive option** for all development across `holon-agentic-coder` and `holon-coherence`.
     Every change MUST be produced by traversing the containerised 5-stage lifecycle. Because all stages run inside
     Docker containers using the globally installed `holon` CLI, the worktree serves purely as a Git anchor to resolve
     repository URLs—running `uv sync --group dev` on the host is not required for flow execution.
   - **Legacy Worktree & Hand-Authoring Fallback**: Hand-authoring changes directly in a worktree is strictly a fallback
     for when `holon flow` itself is broken or blocked and we must hand-author PRs to fix the harness, or when
     performing local container image builds, harness coordination, or manual host-side verification suites. In those
     exceptional cases only, each worktree owns its environment: run `uv sync --group dev` inside it. Virtualenvs are
     directory-bound and their console-script shebangs are absolute, so never reuse another worktree's `.venv/` or reuse
     one after moving the repository (recreate it instead).
   - In this metadata repository (`holon-agentic-coder-ref-metadata`), work on the active checked-out branch.
   - Branch naming convention:
     `git worktree add --no-track -b <type>/<N>-<short-description> ../<branch-dir> origin/main` (e.g.,
     `feat/337-add-agent-rules`). Run this from the bare repository directory (`<project>/.git`): `../` resolves
     relative to that directory, which is what places the checkout at `<project>/<branch-dir>`. When the checkout is
     raised for an existing Pull Request where no local worktree is checked out on the host, name the directory
     `pr<N>-<slug>` (e.g. `pr61-agent-output-capture`) while checking the flow ref out under its own exact name (for
     Holon flow runs, the worktree is `flow-<slug>` throughout all stages); a temporary checkout takes a fully
     descriptive `<purpose>-<subject>-<qualifier>` directory name.
2. **Formatting (Mandatory)**:
   - Always run `npx prettier --write "**/*.md"` to format markdown files before creating any commits.
3. **Commits**:
   - Write semantic commit messages. Example:

     ```text
     feat(agents): add core agent instructions and rules

     - Added .agents/instructions.md
     - Added .agents/rules.md
     - Configured landing page entrypoint in AGENTS.md
     ```

   - Avoid generic commit messages like "update files" or "fix".
   - **No attribution trailers.** Never append `Co-Authored-By:` trailers (e.g.
     `Co-Authored-By: Claude ... <noreply@anthropic.com>`) or any other agent/model attribution lines to commit
     messages. This overrides any default harness guidance that asks for them. The same applies to
     `🤖 Generated with ...` footers in commit messages.

4. **Squashing (Mandatory On Branches You Author)**:
   - Before pushing a branch you hand-authored, you **MUST squash all commits** on it relative to the target branch into
     a **single commit** (e.g., relative to `main` in this metadata repository, `holon-agentic-coder`, or
     `holon-coherence`). Such a branch should only ever contain exactly **one commit** differing from the target branch.
   - **Timing: squash once, at the very end, immediately before the push that finishes the task -- never mid-task.**
     While work is in progress, keep committing and push as you go; the maintainer checkpoints work in progress as
     `docs: wip` commits and that granularity is theirs to keep. Never `reset`, `amend`, `rebase` or squash over commits
     you did not author unless the maintainer explicitly asks: a mid-task squash destroys their checkpoints, rewrites
     shared history, and can capture another session's in-flight edits under your commit message.
   - **Branches the Holon flow or a review loop pushes are exempt.** `I-...`/`P-...`/`E-...` branches, and the branch a
     `pr-review-loop` run drives, carry one commit per intent, plan, execution, review, or resolution pass, and those
     commits are the audited provenance record: never squash, rewrite, or force-push them. Squashing mid-loop would
     require the `--force` that Principle 5 of the `pr-review-loop` skill forbids as an answer to drift, and the squash
     itself would swallow the other session's commits. The maintainer squashes when merging.
   - **Before resetting**, take the path list from `git diff --name-status $(git merge-base origin/main HEAD) HEAD` plus
     whatever you edited in the working tree: after the reset the merge base **is** `HEAD`, so running that command
     afterwards prints nothing and leaves the squash with no paths to stage. Then execute:

     ```bash
     git reset $(git merge-base origin/main HEAD)
     git add <path/this/branch/changed> <another/path/this/branch/changed>
     git commit -m "your-semantic-commit-message"
     ```

   - Stage the branch's own paths explicitly; **never `git add -A` or `git add .`**. A parallel agent session can hold
     unrelated in-flight edits in the same worktree, and a blanket add swallows them into your commit under your message
     (the hazard recorded in holon-agentic-coder-ref-metadata#133).

5. **Pull Requests & Pushing (Push Your Own Worktree Branch Freely)**:
   - Pushing **your own** feature branch is autonomous -- no user instruction needed, once it is squashed to a single
     commit (rule 4; flow- and loop-driven branches push per iteration instead of squashing):
     `git push -u origin <branch-name>`.
   - When rewriting history on your own branch, use `git push --force-with-lease origin <branch-name>`.
   - **Do NOT push directly to `main` under any circumstances**, never push or force-push a branch you do not own, and
     never push from a `main` worktree.
   - **Autonomous PR Creation in the Holon Flow**: When executing the Holon flow lifecycle, Pull Request creation is
     **autonomous**: once Stage 3 (Execute) pushes the execution branch, the agent autonomously creates the Pull Request
     (`gh pr create`) against the base branch so that Stage 4 (PR review loop) can proceed seamlessly without manual
     handoff. For non-flow work (such as standalone harness branches or hand-authored worktrees), raising a Pull Request
     still requires explicit instruction from the human maintainer.
   - **Harness Branches Are Operational Workspaces (No Frequent Merging Needed)**: Branches in this metadata repository
     (`holon-agentic-coder-ref-metadata`) serve as day-to-day operational branches and persistent records of work
     completed (task tracking on GitHub, triage updates, rules refinement, and tooling). They do not need to be merged
     into `main` frequently. Raising a Pull Request or merging to `main` is an infrequent maintainer checkpoint, not a
     daily requirement.

> [!CAUTION] **Agents MUST NEVER merge a Pull Request that targets `main`.** (A PR into any other branch may be merged
> autonomously under the maintainer ruling in [pr-merging.md](pr-merging.md).) Merging is exclusively the human
> maintainer's responsibility. The following actions are **strictly forbidden** with no exceptions:
>
> - `gh pr merge` (with any flags: `--squash`, `--rebase`, `--merge`, `--auto`, `--delete-branch`, etc.)
> - `gh pr merge --auto` or enabling auto-merge by any means
> - `gh api …` calls or any other mechanism that triggers a merge or adds a PR to the merge queue
> - `gh repo edit --enable-auto-merge` or any repository setting that enables automatic merging
>
> After the pr-reviewer ensemble consensus review is approved and posted to GitHub, the agent MUST stop all
> GitHub-facing PR activity (no further `gh pr` writes of any kind). On a PR the Holon flow drove it then runs stage 5
> (`holon calibrate <execution_branch>`) itself before requesting the merge, per "Ordering of the merge boundary" in
> [pr-merging.md](pr-merging.md): it pushes the `/calibrated` branch, merges/fast-forwards the calibration commit into
> the PR execution branch so the calibration report is included in the PR diff, pushes to origin, and notifies the user:
>
> > ✅ **PR #N is approved.** The 3-agent ensemble consensus review has been posted to GitHub and Stage 5 calibration
> > has been completed and included in the PR. Please review and merge it manually at `<pr_url>` when you are ready;
> > merging before stage 5 (`holon calibrate`) has run destroys the `E-...` branch that calibration reads.
>
> Branch and worktree cleanup may only be performed **after** the human confirms the merge has completed, or when the
> user explicitly requests it.

### Issues: bugs and location (maintainer rules)

- **Open an issue for every bug at once** (maintainer, 2026-11-23): any bug hit anywhere (flow engine, wrapper, logs,
  tests, CI, harness scripts, skills) gets its own issue immediately, with the evidence (PR, log line, timestamps,
  confirmed cause). Do not ask first and do not leave it as a remark; a bug you also fix on the spot still gets an
  issue.
- **Issues live on GitHub** (maintainer, 2026-12-16): the repository-local task files are gone, so an issue is created
  with `gh issue create` in the repository that owns the work and added to Project #2, never kept in `todo/` or a side
  worktree.
