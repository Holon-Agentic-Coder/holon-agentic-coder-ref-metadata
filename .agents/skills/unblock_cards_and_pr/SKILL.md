---
name: unblock-cards-and-pr
description: >-
  Reports the status of every card in the Blocked column of Project #2 and of every open pull request in
  holon-agentic-coder, holon-coherence and the harness, with one sentence on why each is blocked and one sentence on
  what unblocks it. Read-only: it never changes cards, pull requests or flows. Activate whenever the user asks what is
  happening with blocked cards, whether all pull requests are being worked on, what is waiting on them, or how to
  unblock cards or pull requests.
---

# Unblock Cards and PRs Skill (`unblock-cards-and-pr`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** Collecting is mechanical: run the script directly, or in a dedicated subagent on the
> lowest tier from [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a model name here.

## Report only

The main orchestrator does not collect this inline: it hands the skill to a background agent. A slot orchestrator does
not run it, because it owns one card ([two orchestrators](../../coordination.md#two-orchestrators)).

Never change a card, an issue, a pull request, a flow, a branch or a file. Do not resume, launch, stop, comment, label,
tick or merge anything. When a step is needed, name it in the answer and stop there.

## 1. Collect the facts

Run [unblock_cards_and_pr.py](./scripts/unblock_cards_and_pr.py) from the harness root:

```bash
uv run python .agents/skills/unblock_cards_and_pr/scripts/unblock_cards_and_pr.py
```

| Flag          | Description                                                   | Default               |
| :------------ | :------------------------------------------------------------ | :-------------------- |
| `--repo-root` | Harness checkout that holds `apps/`, `todo/` and `.subagent/` | The script's own root |
| `--json`      | Print the same facts as JSON                                  | `false`               |

It calls no model. It reads Project #2 (every page), the open pull requests of the three repositories, the flow state
files and logs under this harness, and the live processes of this host. Exit code 2 means a GitHub read failed: say that
the status could not be collected, never that nothing is blocked. Flows on another host are not seen.

## 2. Answer with two tables

Titles: **Blocked cards** and **Pull requests being worked on**. Columns of both:

| Card or PR | State | Why it is blocked | What unblocks it |
| :--------- | :---- | :---------------- | :--------------- |

- **Card or PR**: `hac#N`, `coh#N` or `meta#N`. A pull request is a full link.
- **State**: for a card, its priority and what holds it; for a pull request, draft or ready, CI, mergeability, and the
  live flow with stage and model, or "no live flow".
- **Why it is blocked**: exactly one sentence.
- **What unblocks it**: exactly one sentence that names who acts, the maintainer, an agent, or nobody because it only
  waits, and the concrete step.
- A pull request that is not blocked says so in the third column and names its next step in the fourth.
- Highest priority first.

After the tables:

- **Slow flows** (named first, before the tables' other rows): each flow the facts mark "slow flow, no recorded cause"
  or "over the limit, no decision recorded", with its card; leave the heading out when there is none. See
  [coordination.md](../../coordination.md#slow-flows).
- **Mismatches**: the script's mismatch list in plain words; leave the heading out when the list is empty.
- A live flow with no open pull request yet gets its own row in the second table, with "no PR yet" as its state.
- **Waiting on you**: what only the maintainer can do, such as a decision or a merge, each merge as a full pull request
  link. A pull request is offered for merge only when its facts say "ready to merge: yes". Write "Nothing." when there
  is nothing.

### What "ready to merge" means

- `holon-agentic-coder` and `holon-coherence`: approved by the consensus review at the head, calibrated, not draft,
  every check passed, MERGEABLE and CLEAN.
- Harness repository (no flow, no calibration): not draft, every check passed and MERGEABLE, with no unresolved review
  conversation. Its branch protection requires conversations to be resolved, so GitHub shows merge state BLOCKED until
  they are; that is an agent's step, not the maintainer's. A harness pull request that is ready only waits for the
  merge.
- A note above the tables (no flow state found) goes into the answer as written.

## Writing rules

- Plain language. Say "acceptance criteria", never "boxes".
- The sentences come only from the collected facts. When the cause is not in them, read the card, the pull request or
  the flow log named in the facts before writing. If it is still unknown, write "cause not recorded".
- A blocked section can carry older notes. Prefer the open "blocked by" issues and the newest dated line, and say so
  when the two disagree.
