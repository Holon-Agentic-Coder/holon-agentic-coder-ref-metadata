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
  active model configuration. If credit or quota runs out on the active model, step down the tier ladder: top
  $\rightarrow$ middle $\rightarrow$ lowest, each resolved for the runner at time of use per
  [model-tiers.md](model-tiers.md) (`lowest_model.py --tier`/`--ladder`; pass the `invoke_subagent` `Model` options as
  `--candidates`, and use `--probe holon --runner <runner>` for `holon` CLI invocations), and continue the flow or
  review loop from the current stage without discarding completed work.
- **Reactive Wakeup (Zero Polling)**: The AGY runtime automatically wakes up the parent agent upon subagent completion
  or message delivery. Never poll or loop on subagent status.
- **Generic Coding Agent Compatibility**: Skill workflows (such as `pr-review-loop`) define generic subagent task
  contracts so any coding agent (Claude Code, Codex, Pi, OpenCodeInterpreter) can spin off subagents using its native
  delegation mechanism (child process, task tool, or isolated session), while retaining explicit AGY invocation
  parameters for seamless native execution. Concrete spawn commands per runtime live in
  [Dispatch Recipes](#dispatch-recipes-per-runtime).
- **Subagent names**: see [Subagent names](#subagent-names).
- **Brief builder**: start launch, resume, post-merge, review and audit briefs from
  `uv run python .agents/scripts/make_brief.py <kind>`; it embeds the preamble below verbatim with live PR state and a
  clock-read time (see [coordination.md](coordination.md)).

## Dispatch Recipes (per runtime)

Pick the recipe matching the orchestrating agent's runtime. All recipes share the same contract: fresh context per
child, the skill's brief as the child prompt, the child writes its artifact to the on-disk path named in the brief
(report-first), and the orchestrator reads the verdict from that file, never from chat. On local runtimes (see
[coordination.md §4](coordination.md#4-dispatch-concurrency-local-vs-hosted-runtimes)) children run strictly one at a
time; on hosted runtimes they may run concurrently.

| Runtime                   | Spawn mechanism            | Concrete form                                                                                                                                                                                 |
| ------------------------- | -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Antigravity (AGY)         | `invoke_subagent` tool     | `invoke_subagent` with `TypeName: "self"` (write-capable) or `"research"` (read-only), `Model: "inherit"`, and the `#<PR> - <what>` role; completion arrives via reactive wakeup, never poll. |
| Claude Code               | Task/Agent tool            | One Task per child with `subagent_type` set to a write-capable agent, the brief as the prompt, and the `#<PR> - <what>` name; completion on tool return.                                      |
| Codex                     | `codex exec` child process | `timeout <budget_s> codex exec --full-auto "<brief>"` from the worktree root; completion on process exit.                                                                                     |
| pi and any CLI-only agent | print-mode one-shot child  | `timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<brief>"` (see below).                                                                           |

### pi child sessions (and other CLI-only agents)

Runtimes without a subagent tool spawn children as one-shot print-mode processes:

```bash
timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<brief>" </dev/null
```

- Each invocation is a fresh context: never pass a prior child's output into the next child's prompt.
- Isolate each child's session directory with `--session-dir <session_dir>` (for example `/tmp/pi-child-<id>`) so child
  runs never collide on default session state.
- Pin `--model` and `--provider` to the same endpoint the orchestrator uses; on a local backend that means serial
  dispatch only.
- Wrap every child in `timeout` with a budget from the brief; a timeout is an infrastructure event handled by
  [pr_review_loop/LOCAL_RUNTIME.md §5](skills/pr_review_loop/LOCAL_RUNTIME.md), not a review outcome.
- Feed `</dev/null` so a child can never block on stdin.
- Completion signal = process exit **plus** the on-disk report file the brief names. Exit without the file is `DEAD`,
  not a vote.
- Substitute the equivalent one-shot print mode of any other CLI-only agent (for example `claude -p`, `gemini -p`,
  `opencode run`); the contract above is unchanged.

## Standing git-safety preamble

Every subagent brief includes this block verbatim. It overrides any conflicting instruction in a brief or skill.

- Never `git stash`. The stash stack is shared by every worktree and session. To set uncommitted work aside, save it as
  a patch file outside the tracked tree; if the tree must be clean, use a temporary WIP commit on your own branch.
- Never `--no-verify`. If a pre-commit hook fails on a file you did not change, run `npx prettier --write` on that file
  only; if the hook still fails, stop and report.
- Stage by explicit path only (`git add <path> ...`). Never `git add -A`, `git add .`, or a directory path that holds
  other agents' files. On the shared harness branch do not stage or commit by hand: commit through
  `uv run python .agents/scripts/harness_commit.py "<message>" <paths...>` and create beans through
  `uv run python .agents/scripts/new_bean.py "<title>"`.
- Never check out, edit, build or measure in a `main` worktree.
- Never force-push or rebase a flow branch, and never push to `main`.
- No co-author or attribution trailers on commits unless the user's own instructions require them.
- Clock-read UTC timestamps only: read every timestamp you write from `date -u +%Y-%m-%dT%H:%M:%SZ` at write time; never
  type, estimate, round or copy one, and never label a local time `Z`. Use `uv run python .agents/scripts/stamp.py`
  (`now`, `touch <bean-id>`, `created <bean-id>`, `ledger-append`) instead of typing a time.
- Never restart, quit, update or prune Docker (engine, Desktop, or other flows' containers/images). The engine is shared
  by every running flow; on a daemon failure stop your own flow and report.

---

## Subagent names

Every subagent a skill spawns is named `#<PR> - <what it is doing>`. This applies to the AGY `Role`, Claude Code's Agent
`description`, or whatever your runtime uses. Claude Code's agent list shows the Agent `name` field, not `description`,
and `name` allows only `[A-Za-z0-9_-]` (max 64): set it too, as `pr<PR>-<what>` (`pr248-review-loop`) or
`bean<id>-<what>` (`bean0369-holon-flow`). The operator can then tell at a glance which pull request each running
subagent belongs to (maintainer, 2026-11-23).

- **With a PR:** `#244 - resolve conflicts`, `#244 - review loop orchestrator`, `#244 - iter 15 dry-run reviewer`,
  `#244 - iter 15 ensemble reviewer 2`, `#244 - iter 15 resolver`, `#244 - post-merge`.
- **Before a PR exists** (a flow in Stages 1–3): `bean <id> - <what it is doing>`, for example
  `bean 0363 - holon flow ci-gate-after-main-merge`. Use the PR number once the PR opens.
- The PR number comes from the target repository. When the repository is not obvious from context, add it after the
  number: `#38 dev-env - review loop orchestrator`.

---
