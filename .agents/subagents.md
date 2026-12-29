# Subagent Invocation & AGY Runtime

How to delegate to subagents and the Antigravity runtime. Moved verbatim from `AGENTS.md`.

---

## 🤖 Subagent Invocation & AGY Runtime

Subagent delegation in this ecosystem is primarily targeted towards the **Antigravity (AGY)** runtime:

- **Invocation Tool**: Use the `invoke_subagent` tool to spawn child tasks, isolated review passes, and resolution
  passes.
- **Subagent Type**: Specify `TypeName: "self"` to inherit the full suite of parent capabilities, tools (file viewing,
  editing, command execution), instructions, and credentials. Use `TypeName: "research"` for read-only exploratory
  research.
- **Model Selection & Automatic Credit Fallback**: Set `Model: "inherit"` by default to inherit the parent agent's
  active model configuration. On credit or quota exhaustion, follow the canonical fallback ladder and No Cross-Runner
  Switch rules in [holon-flow.md](holon-flow.md#-sole-change-path-the-holon-flow) and [model-tiers.md](model-tiers.md),
  continuing the flow or review loop from the current stage without discarding completed work.
- **Reactive Wakeup (Zero Polling)**: The AGY runtime automatically wakes up the parent agent upon subagent completion
  or message delivery. Never poll or loop on subagent status.
- **Generic Coding Agent Compatibility**: Skill workflows (such as `pr-review-loop`) define generic subagent task
  contracts so any coding agent (Claude Code, Codex, Pi, OpenCodeInterpreter) can spin off subagents using its native
  delegation mechanism (child process, task tool, or isolated session), while retaining explicit AGY invocation
  parameters for seamless native execution. Concrete spawn commands per runtime live in
  [Dispatch Recipes](#dispatch-recipes-per-runtime).
- **Drafter brief**: every drafter brief states: Drafters never run the target's full test suite: they write the intent
  (with work_item) and targeted tests only, never a prototype worktree, `proto-*` branch or prototype patch: read the
  target read-only from `origin/main` (`git show origin/main:<path>`, `git grep <pat> origin/main`) and scope exact
  repo-root-relative paths that exist there; launch readiness runs --static-only; Stage 3 writes and tests the code, and
  CI on the PR is the full-suite check (maintainer, 2026-12-17; meta#374; 2026-12-26). No flow runs the full suite, so
  every intent you write or amend carries in `constraints`: "The plan and every step name only the test files the change
  affects; no step runs the complete unit test task, because CI on the pull request runs it." When it cuts a slice
  smaller than its issue's acceptance, it also creates the child card (sub-issue of the parent, only the slice's
  acceptance criteria verbatim, parent's labels and Priority, on Project #2), annotates the parent's acceptance criteria
  `(slice: <repo>#<child>)`, and writes the intent for the child with `Closes #<child>` and `Refs #<parent>`; never a
  pre-split (maintainer, 2026-12-18; coordination.md 7b). Acceptance criteria are real, checkable and
  [final at launch](coordination.md#acceptance-criteria-are-final-at-launch) (maintainer, 2026-12-26).
- **Flow launch brief**: a start counts as running only when the log shows the first stage line (`Entering stage:`)
  after the last preflight step; report every exit at once with the exact reason and who acts next (maintainer,
  2026-12-26; [why](coordination.md#no-flow-and-no-slot-slips-through)). This brief goes to the slot orchestrator (next
  point).
- **Slot orchestrator brief**: you are the slot orchestrator of one card, not the main orchestrator. You own its flow,
  pull request and card from launch to merge. You never touch another card, set card order or take a maintainer's
  decision. Start your watcher script and end your turn; never poll. Report to the main orchestrator only ready, stuck
  or needs a decision ([two orchestrators](coordination.md#two-orchestrators), maintainer, 2026-12-29).
- **Hand edits**: a slot orchestrator that changes a target by hand writes the `Hand edit` note at once
  ([rule](coordination.md#small-causes-are-fixed-by-hand)).
- **Subagent names**: see [Subagent names](#subagent-names).
- **Flow stops**: on every stop the slot orchestrator writes the `Flow stop` comment on the original card and its bug
  card at once ([rule](coordination.md#every-flow-stop-is-diagnosed)).
- **Brief builder**: start launch, resume, post-merge, review and audit briefs from
  `uv run python .agents/scripts/make_brief.py <kind>`; it embeds the preamble below verbatim with live PR state and a
  clock-read time (see [coordination.md](coordination.md)).

## Dispatch Recipes (per runtime)

Pick the recipe matching the orchestrating agent's runtime. All recipes share the same contract: fresh context per
child, the skill's brief as the child prompt, the child writes its artifact to the on-disk path named in the brief
(report-first), and the spawning agent reads the verdict from that file, never from chat. On local runtimes (see
[coordination.md §6](coordination.md#6-dispatch-concurrency-local-vs-hosted-runtimes)) children run strictly one at a
time; on hosted runtimes they may run concurrently.

| Runtime                                          | Spawn mechanism            | Concrete form                                                                                                                                                                                 |
| ------------------------------------------------ | -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Antigravity (AGY)                                | `invoke_subagent` tool     | `invoke_subagent` with `TypeName: "self"` (write-capable) or `"research"` (read-only), `Model: "inherit"`, and the `#<PR> - <what>` role; completion arrives via reactive wakeup, never poll. |
| Claude Code                                      | Task/Agent tool            | One Task per child with `subagent_type` set to a write-capable agent, the brief as the prompt, and the `#<PR> - <what>` name; completion on tool return.                                      |
| Codex                                            | `codex exec` child process | `timeout <budget_s> codex exec --full-auto "<brief>"` from the worktree root; completion on process exit.                                                                                     |
| pi (pi-subagents extension installed)            | native `subagent` tool     | `subagent({ agent: "worker", task: "<brief>" })` — async child, native wake-up, per-child `model`/`:level` (see below).                                                                       |
| pi without the extension, and any CLI-only agent | print-mode one-shot child  | `timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<brief>"` (see below).                                                                           |

### pi native subagent tool (`pi-subagents` extension — assumed installed)

Every pi runtime in this ecosystem is expected to carry the `pi-subagents` extension: `pi list` shows
`npm:pi-subagents`. When it is missing, install it with `pi install npm:pi-subagents` and restart pi before delegating.
With the extension the session exposes the native `subagent` tool:

- **Roster**: builtin agents cover the harness roles — `worker` (mechanical and script-driven work, cleanup, installs,
  post-merge), `delegate` (lightweight, inherits the parent model), `scout` (read-only recon), `reviewer`,
  `evidence-auditor`, `oracle` (advice); external-CLI agents (`claude-code`, `codex-exec`, `cursor-agent`) appear when
  those CLIs are installed and authenticated.
- **Tier and model**: resolve the tier per [model-tiers.md](model-tiers.md) and pass the resolved model as the launch
  `model` (an optional `:level` suffix sets the child's thinking). When the probe cannot rank (exit 1), omit `model` so
  the child inherits the active model and say so in the report — a failed probe is never grounds for running inline.
- **Async and wake-up**: launches detach by default and pi wakes the parent natively on completion — never sleep, poll,
  or `bg_wait` for a natively woken child; a one-shot `subagent({ action: "status", id })` check is allowed.
- **Context**: `context: "fresh"` is the default; `"fork"` only when the child needs the parent's history (a forked
  child reuses the parent's prompt cache).
- **Briefs**: every task carries the standing git-safety preamble verbatim and names the artifact path the child writes
  (report-first, as everywhere else).

### pi print-mode children (fallback for runtimes without a subagent tool)

Runtimes without a subagent tool spawn children as one-shot print-mode processes:

```bash
timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<brief>" </dev/null
```

- Each invocation is a fresh context: never pass a prior child's output into the next child's prompt.
- Isolate each child's session directory with `--session-dir <session_dir>` (for example `/tmp/pi-child-<id>`) so child
  runs never collide on default session state.
- Pin `--model` and `--provider` to the same endpoint the spawning agent uses; on a local backend that means serial
  dispatch only.
- Wrap every child in `timeout` with a budget from the brief; a timeout is an infrastructure event handled by
  [pr_review_loop/LOCAL_RUNTIME.md §5](skills/pr_review_loop/LOCAL_RUNTIME.md), not a review outcome.
- Feed `</dev/null` so a child can never block on stdin.
- Completion signal = process exit **plus** the on-disk report file the brief names. Exit without the file is `DEAD`,
  not a vote.
- Substitute the equivalent one-shot print mode of any other CLI-only agent (for example `claude -p`, `gemini -p`,
  `opencode run`); the contract above is unchanged.
- A `claude -p` child started from a shell outside a Claude Code session of this repository does not read
  `.claude/settings.json`: export `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=${CLAUDE_CODE_EXPERIMENTAL_CODE_MODE:-1}` first
  (`0` switches code mode off). Agent-tool subagents inherit it from the session settings. The `run_247` limit probe
  (`claude -p "reply ok"`) is excluded: it only checks that the account answers.

## Standing git-safety preamble

Every subagent brief includes this block verbatim. It overrides any conflicting instruction in a brief or skill.

- Never `git stash`. The stash stack is shared by every worktree and session. To set uncommitted work aside, save it as
  a patch file outside the tracked tree; if the tree must be clean, use a temporary WIP commit on your own branch.
- Never `--no-verify`. If a pre-commit hook fails on a file you did not change, run `npx prettier --write` on that file
  only; if the hook still fails, stop and report.
- Stage by explicit path only (`git add <path> ...`). Never `git add -A`, `git add .`, or a directory path that holds
  other agents' files. On the shared harness branch do not stage or commit by hand: commit through
  `uv run python .agents/scripts/harness_commit.py "<message>" <paths...>`.
- Never check out, edit, build or measure in a `main` worktree.
- A scratch clone of a local repository is made only with `git clone --no-hardlinks` (or `--shared`), never linked with
  `cp -l`. A plain local clone hard-links the shared objects, and containers can then no longer open them
  (`unable to open loose object ... Permission denied`); proven 2026-12-26, after it had stopped several flows.
- Never force-push or rebase a flow branch, and never push to `main`.
- No co-author or attribution trailers on commits unless the user's own instructions require them.
- Clock-read UTC timestamps only: read every timestamp you write from `date -u +%Y-%m-%dT%H:%M:%SZ` at write time; never
  type, estimate, round or copy one, and never label a local time `Z`. Use `uv run python .agents/scripts/stamp.py`
  (`now`, `ledger-append`) instead of typing a time.
- Never edit harness files (`.agents/`, `AGENTS.md`, scripts) in the shared checkout; harness changes go through your
  own worktree, branch and `harness_commit.py`. Report a cap, launch or readiness refusal; never patch the wrapper or a
  check to get past it.
- Never restart, quit, update or prune Docker (engine, Desktop, or other flows' containers/images). The engine is shared
  by every running flow; on a daemon failure stop your own flow and report.

---

## Subagent names

Every subagent a skill spawns is named `#<PR> - <what it is doing>`. This applies to the AGY `Role`, Claude Code's Agent
`description`, or whatever your runtime uses. Claude Code's agent list shows the Agent `name` field, not `description`,
and `name` allows only `[A-Za-z0-9_-]` (max 64): set it too, as `pr<PR>-<what>` (`pr248-review-loop`) or
`issue<N>-<what>` (`issue369-holon-flow`). The operator can then tell at a glance which pull request each running
subagent belongs to (maintainer, 2026-11-23).

- **With a PR:** `#244 - resolve conflicts`, `#244 - review loop orchestrator`, `#244 - iter 15 dry-run reviewer`,
  `#244 - iter 15 ensemble reviewer 2`, `#244 - iter 15 resolver`, `#244 - post-merge`.
- **Before a PR exists** (a flow in Stages 1–3): `issue <repo>#<N> - <what it is doing>`, for example
  `holon-agentic-coder#1138 - holon flow ci-gate-after-main-merge`. Use the PR number once the PR opens.
- The PR number comes from the target repository. When the repository is not obvious from context, add it after the
  number: `#38 dev-env - review loop orchestrator`.

---
