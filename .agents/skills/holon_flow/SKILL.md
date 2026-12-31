---
name: holon-flow
description:
  Automates executing the full 5-stage Holon flow (intent -> plan -> execute -> review -> calibrate) inside an
  autonomous background subagent with automatic model fallback, checkpoint resumption, PR verification, and calibration
  inclusion. Activate this skill whenever the user asks to run holon flow, execute a GitHub issue through the flow, run
  a flow in the background, or invoke `/holon-flow`.
---

# Autonomous Holon Flow Driver Skill (`holon-flow`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill orchestrates the end-to-end execution of the 5-stage Holon development lifecycle across target repositories
(`holon-agentic-coder` and `holon-coherence`). To avoid hijacking the user's primary interactive session for the
multi-hour containerised lifecycle, **the flow is executed inside a dedicated background subagent**.

---

## 📐 Architecture & Principles

1. **Background Subagent Execution (Issue Flow Delegation)**: Running `holon flow` across all 5 stages takes between 15
   minutes and several hours depending on plan complexity and review iterations. The main orchestrator **MUST NOT
   execute the flow inline**. Instead, it delegates to the card's
   [slot orchestrator](../../coordination.md#two-orchestrators) (`invoke_subagent` with `TypeName: "self"`,
   `Role: "<repo>#<N> - holon flow <slug>"` (named per
   [subagents.md, "Subagent names"](../../subagents.md#subagent-names)), `Model` = the lowest tier per
   `.agents/model-tiers.md`) and immediately returns control to the user. Flows up to the slot cap may run at once (each
   in its own `flow-<slug>` worktree), with automatic backfill, within
   [the In progress limit](../../coordination.md#finish-started-work-before-starting-more), by picking up the next card
   in the pick order from `Ready` on GitHub Project #2 (`Holon Ecosystem`, `PVT_kwDOD5xIM84Bvutc`) once a PR merges per
   `post-pr-merge`.
2. **Sole Change Path Invariant**: Every target codebase change (`holon-agentic-coder` or `holon-coherence`) MUST
   traverse the 5 containerised stages:
   - **Stage 1 (Intent)**: `I-{ts}-{slug}/_` branch created and logged to `holon-knowledge/ledger/intents.jsonl`.
   - **Stage 2 (Plan)**: `P-{ts}-{agent}-{model}/_` branch, plan markdown (`plans/P-*.md`), EV estimation, logged to
     `plans.jsonl`.
   - **Stage 3 (Execute)**: `E-{ts}-{agent}-{model}/_` branch, implementation code, tests, logged to `executions.jsonl`.
   - **Stage 4 (Review Loop & Resolver)**: In-container review ensemble and native Stage 4 resolver converging on
     unanimous 3/3 consensus approval posted to the PR.
   - **Stage 5 (Calibration)**: `/calibrated` audit branch created, calibration report (`plans/P-*_calibration.md`)
     generated, and calibration commit fast-forwarded or merged into the PR branch so it is included in the PR diff.
3. **Canonical `holon flow` Runner**: Changes to target codebases MUST always be executed using the unified
   `holon flow <intent.json>` runner directly (or with `--from-stage` / `--checkpoint` when resuming). Never use ad-hoc
   wrapper scripts (such as `holon-stage.sh`) and never run disconnected manual stage commands.
4. **Canonical `--target-worktree` Flag**: Following holon-agentic-coder#1062, the CLI accepts strictly
   `--target-worktree <path>` (defaulting to `apps/holon-agentic-coder/main` or `apps/holon-coherence/main`). Naming the
   `main` worktree is valid and selects the repository and base branch, but **the flow never runs in the `main`
   worktree**: stages 4 and 5 check out the execution branch and commit calibration and ledger rows in the target
   worktree, and `main` must stay on `main`, identical to `origin/main`. The flow runs in a dedicated `flow-<slug>`
   worktree cut from `origin/main`. `scripts/run_holon_flow.py` creates it
   (`git worktree add --no-track -b flow-<slug> ../flow-<slug> origin/main`) and passes it as `--target-worktree`; when
   invoking `holon flow` directly, do the same. Remove the worktree after the PR merges. Legacy `--repo-dir` is
   completely removed and must never be passed. The wrapper prints the resolved target repository at launch and refuses
   before Stage 1 when none of the intent's existing scope files (entries not marked `(new)`) is present there; pass
   `--target-worktree apps/holon-coherence/main` for a Coherence intent.
5. **Wait Out a Named Reset, Then the Fallback Ladder (maintainer rule, 2026-11-11)**: If any stage or subagent
   encounters model credit exhaustion, session limits, rate limits, or HTTP 429 errors (`You've hit your session limit`,
   `insufficient_quota`, `RESOURCE_EXHAUSTED`), **do not stop or block**:
   - **When the error names its reset time** (e.g. `resets 5:40pm (Australia/Melbourne)` or a relative
     `Resets in 51m58s` as Antigravity prints; a daily or weekly window), **wait until about one minute after that reset
     and resume automatically from the checkpoint on the same agent and model**. `scripts/run_holon_flow.py` does this
     itself (`parse_limit_reset` / `wait_for_limit_reset`), logging it before it sleeps; a hand-driven stage follows the
     same rule. Never report such a stop as terminal and never wait for a human to type "continue".
   - **A parent or subagent that receives a quota failure naming a reset schedules the resume at once** (`schedule` with
     the reset plus one minute) in the same turn, before doing anything else; it never waits for the user to say
     "continue" (maintainer, 2026-11-24).
   - **When no reset time is named** (true credit exhaustion), follow the canonical fallback ladder and No Cross-Runner
     Switch rules in [holon-flow.md](../../holon-flow.md#-sole-change-path-the-holon-flow) and
     [model-tiers.md](../../model-tiers.md): step down the active runner's ladder and continue from the current
     checkpoint; when that runner's ladder is exhausted, `scripts/run_holon_flow.py` stops and reports so the maintainer
     decides whether to switch runner (never switch `--agent` on your own). A reset written without minutes
     (`resets 10am (UTC)`) counts as a named reset, so the flow waits for it.
   - **A model that thinks longer before it streams (Fable today) needs `HOLON_TURN_STALL_SECONDS=600`** (2026-11-23):
     launch `run_holon_flow.py` with it for such a model. With the default 90 s every reviewer was cut ("review stall
     budget of 90 s exceeded").
6. **PR Creation & Calibration Report Inclusion**:
   - Once Stage 3 pushes the `E-.../_` execution branch, the PR is opened via `gh pr create` targeting `main`.
   - Stage 5 Calibration creates the `/calibrated` audit branch. The calibration report (`plans/P-*_calibration.md`)
     **MUST ALSO be included in the PR** (by fast-forwarding or merging the calibration commit into the PR head branch
     and pushing to `origin`) so it appears in the PR diff.
7. **Canonical 3-Ledger Conflict Resolution**: Target repositories maintain strictly three ledgers under
   `holon-knowledge/ledger/` (`intents.jsonl`, `plans.jsonl`, `executions.jsonl`). When concurrent PR merges cause
   ledger conflicts against `origin/main`, do not run test suites: keep main's ledger file exactly as on main, in main's
   order, append only the branch's own rows (ordered by `created_at` among themselves), never move or re-sort a row
   already on main, then commit and push.
8. **Human-Only Merge Boundary (holon-agentic-coder-ref-metadata#130 / Rule 8)**: Agents MUST NEVER merge a PR that
   targets `main` (`gh pr merge` is strictly forbidden). The subagent completes when Stage 5 calibration is included in
   the PR, confirms the PR is clean and mergeable, and reports to the main orchestrator that the PR is ready for human
   merge.

---

## 🛠️ Step-by-Step Execution Guide

### Step 0: Entrypoint Delegation — Spawn the Slot Orchestrator

Before executing any flow commands, evaluate the **Re-Entrancy Guard**:

- **Re-Entrancy Guard**: If the currently executing agent is _already_ the spawned `<repo>#<N> - holon flow <slug>`
  subagent, **DO NOT spawn another nested subagent**. Proceed directly to
  [Step 1: Validate Prerequisites & Parameters](#step-1-validate-prerequisites--parameters).
- **Main Orchestrator Delegation**: When the user (or parent session) requests running a flow (e.g.
  `/holon-flow <intent.json>`):
  1. Parse the GitHub issue (`--issue <repo>#<N>`), intent file path, target worktree, and optional `--agent` and
     `--model`.
  2. Immediately spawn the card's single background [slot orchestrator](../../coordination.md#two-orchestrators), via
     `invoke_subagent` and return control to the user in the same turn:

     ```json
     {
       "TypeName": "self",
       "Role": "<repo>#<N> - holon flow <slug>",
       "Model": "<lowest-tier model, probed per .agents/model-tiers.md>",
       "Prompt": "You are the slot orchestrator (not the main orchestrator) for issue `<repo>#<N>` and intent `<intent_path>` (target_worktree: `<target_worktree>`, agent: `<agent>`, model: `<model>`). Execute `.agents/skills/holon_flow/SKILL.md`. You own this flow, its pull request and card only, from launch to merge; never touch another card, set card order or take a maintainer decision. Because you are already the spawned slot orchestrator, pass the Step 0 re-entrancy guard and proceed directly to Step 1. Drive the entire 5-stage Holon flow lifecycle (Intent -> Plan -> Execute -> Review Loop -> Calibration). Ensure PR creation, handle model fallback ladders on quota errors, verify that the calibration report is committed and pushed into the PR diff, check mergeability against target branch, and record state in `.subagent/flow_<slug>_state.json`. After launching, start your own watcher script in the background and end your turn; never poll and never wake per stage. You are woken when the flow process ends or has been silent for 30 minutes. Send no intermediate messages; call `send_message` to the main orchestrator only to report ready (PR approved, calibrated, awaiting human merge), stuck or needs a decision."
     }
     ```

---

### Step 1: Validate Prerequisites & Parameters

Inside the background subagent, perform pre-flight verification:

1. **Verify Global `holon` Binary**: Ensure `holon` is available in `PATH` (`which holon` $\rightarrow$
   `~/.local/bin/holon`).
2. **Verify Docker Daemon**: Ensure Docker is running (`docker info`).
3. **Verify Intent JSON**: Read and parse `<intent_path>`. Ensure `slug`, `goal`, and `description` are present, and
   that the `goal` contains this sentence verbatim: "Code is self-explaining: no docstrings and no comments except '#
   why:' comments that record a reason the code cannot show." (self-explaining-code invariant, maintainer, 2026-11-27);
   add it if missing. For self-doc or comment-removal intents, also instruct the planner to preserve every non-obvious
   rationale as `# why:` and record counts of reasons kept as `# why:` vs deleted as shown by code in execution notes
   and the PR body. Give the intent a descriptive `slug` of up to 32 characters (lowercase, hyphen-separated); the
   wrapper and engine reject longer root slugs (`CF-0104`), and since the short branch names of PR #206 two levels of
   nested child intents with 32-character slugs fit GitHub's 255-character ref limit (see `.agents/rules.md`, "Git ref
   names are limited to 255 characters"). Never write harness issue refs (`<repo>#<N>`) or harness paths (`todo/`,
   `.agents/`) anywhere in the intent (`CF-0100`). When editing a `.py` file with `< 40` lines of headroom against
   `holon-config/hygiene/module_budgets.json` (or `< 120` lines against `900` for `tests/`), declare a `(new)` sibling
   helper module in `scope` (`CF-0101`, `CF-0150`). Before putting any numeric ratchet threshold in an intent goal,
   compute and record the exact post-expansion baseline on `origin/main` in `assumptions` or `constraints` (`CF-0102`).
4. **Verify Target Worktree**: Ensure `--target-worktree` is a dedicated `flow-<slug>` worktree (never the `main`
   worktree itself) that exists and is a clean git repository. Create it from `origin/main` first if it does not exist.
   **Never edit, copy, or rewrite `todo/intent-*.json` files** as a slot orchestrator (never create
   `todo/intent-modified-*` or `todo/intent-truncated-*` copies or alter `"slug"`), and **never add `intent-<id>-`
   prefixes to `flow-<slug>` worktree names** (holon-agentic-coder-ref-metadata#194).
5. **Intent check (holon-agentic-coder#1206, PR #348)**: with the target worktree at current `origin/main`, run
   `holon intent-check <intent_path> --target-worktree <target_worktree>`. Add each companion file it lists as missing
   to the intent's scope (files only, never directories), or record in the issue why not. Proposed companions and
   warnings are advisory.
6. **Determine Runner & Model**:
   - Default agent: `antigravity-agent` per the canonical default runner rule in
     [holon-flow.md](../../holon-flow.md#-sole-change-path-the-holon-flow) and the "Default Holon coding model" hard
     rule in [AGENTS.md](../../../AGENTS.md); pass `--agent claude-agent` only when requested or authorised.
   - Model: follow [holon-flow.md](../../holon-flow.md#-sole-change-path-the-holon-flow) and
     [model-tiers.md](../../model-tiers.md)
     (`lowest_model.py --probe holon --runner <runner> --tier top --ladder --check-available` for rankable runners; the
     `AGENTS.md` default coding model rule when the probe exits 1 on `antigravity-agent`'s codenamed models).

---

### Step 2: Execute the 5-Stage Flow

Execute the flow using the canonical `holon flow` CLI runner or the companion Python wrapper:

```bash
# Direct CLI execution
holon flow <intent_path> \
  --target-worktree <target_worktree> \
  --agent <agent> \
  --model <model>
```

Or using the automated companion wrapper (GitHub Issue + Project #2 workflow):

```bash
# Target GitHub Issues + Project #2 workflow (`Ready -> In progress -> In review`):
uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py <intent_path> \
  --issue <repo>#<N> \
  --target-worktree <target_worktree> \
  --agent <agent> \
  --model <model>
```

Issue-only launch (meta#465; no intent path, `--issue` only) is refused since 2026-12-26: the intent Stage 1 builds from
an issue lacks the required test constraint. Write an intent file for every new launch.

```bash
uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py \
  --issue <repo>#<N> \
  --target-worktree <target_worktree> \
  --agent <agent> \
  --model <model>
```

The wrapper skips the checks that need an intent file (coverage delegation to `holon launch-check`, hygiene, scope and
overlap preflight) with a log line, claims the flow under the provisional slug `issue-<repo>-<N>`, and after a clean
exit finds the real slug from the flow checkpoint whose `work_item` is the issue number; with none found it exits 1
rather than skip PR and calibration verification. A hand-written intent file is for partial slices and amendments; a
resume (`--checkpoint`, `--from-stage`, `--amend-intent`) always takes the intent path.

### Targeted test flags

| Flag                       | Stage   | Effect in the engine (`holon flow`)                                        |
| -------------------------- | ------- | -------------------------------------------------------------------------- |
| `--targeted-execute-tests` | execute | Runs only the tests the plan names plus those importing changed modules    |
| `--targeted-review-tests`  | review  | Runs only the tests the findings name plus those importing changed modules |

**No flow runs the full test suite in any stage** (maintainer, 2026-12-26). The wrapper passes both flags to
`holon flow` on every launch and resume, also when you leave them out, and logs it. A new intent must carry in
`constraints`: "The plan and every step name only the test files the change affects; no step runs the complete unit test
task, because CI on the pull request runs it." The wrapper refuses a new launch without it (so write an intent file; an
issue-only launch is refused) and only warns on a resume. Add it to every amended intent too. CI on the pull request is
the only full run: a PR is ready only when the ubuntu unit test step ran and passed at the head, or at an earlier head
with the same code. An empty or `not_measured` selection is a halt. See
[holon-flow.md](../../holon-flow.md#targeted-tests-are-the-default).

```bash
uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py <intent_path> \
  --issue <repo>#<N> \
  --target-worktree <target_worktree> \
  --agent <agent> \
  --model <model> \
  --targeted-execute-tests \
  --targeted-review-tests
```

A direct `holon flow` command must carry both flags itself. Without them a new flow takes the engine's default
(targeted) and a resume keeps the mode of its checkpoint, which can be the full suite for an older flow.

### GitHub Issue & Project #2 Lifecycle (`Ready -> In progress -> In review`)

1. **Pick up work from the top of `Ready`**: Select the highest-priority disjoint card from Project #2
   (`Holon Ecosystem`, `PVT_kwDOD5xIM84Bvutc`) in status `Ready` (`Priority=P0` first, then `P1`/`P2`, highest
   `Predicted EV`) with no active `Host`/`Lease Until` claim and no scope overlap against open PRs or `In progress` /
   `In review` cards (compiled via `.agents/scripts/gh_card_intent.py`).
2. **Claim and move to `In progress`**: Set Project #2 `Status = In progress`, `Host = <hostname>`, and `Lease Until`
   before launching the flow (`slot_keeper.py` does this on launch; by hand:
   `uv run python .agents/scripts/flow_card.py claim <repo>#<N>`); read the acceptance checklist (`## Acceptance` /
   `- [ ]` items) directly from the GitHub issue body (`gh issue view <N> --repo <owner/repo> --json title,body,state`).
3. **Move to `In review` when PR opens**: Once Stage 3/4 opens the PR, transition Project #2 `Status = In review` (or
   `Blocked` with a comment on halt), (`slot_keeper.py` does this when the flow exits; by hand:
   `flow_card.py review|block <repo>#<N>`), leaving `Done` for `post-pr-merge` after the human maintainer merges the PR.
   A card moves to `In review` when its flow reports the PR ready, even when only some acceptance criteria are met,
   provided every acceptance criterion has been verified against the PR diff (each met one ticked with a comment citing
   PR + head SHA), every unmet one is named with why this PR cannot meet it and where it will be delivered, and
   deliberate slices live on child cards (the parent keeps the full `## Acceptance`). `Done` still requires every
   acceptance criterion ticked and verified, the change merged to `main` and CI green. Put a `## Pull request` section
   (URL + head SHA) at the top of the issue body; `Closes #N` when every acceptance criterion is met, else `Refs #N`
   with `Partial: N of M acceptance criteria met` and a reason and delivery point per unmet one, also posted as an issue
   comment. A deliberate slice runs with `--issue <child>`: the PR says `Closes #<child>` and `Refs #<parent>`, and the
   parent needs no `## Pull request` section.

Build the slot orchestrator's launch or resume brief with `uv run python .agents/scripts/make_brief.py launch|resume`
(see [coordination.md](../../coordination.md)); it lists the checks below so a brief never repeats them as
preconditions. On a fresh launch, verify coverage of every acceptance criterion from the linked GitHub issue (pass
`--issue <repo>#<N>`). `scripts/intent_coverage.py` extracts Acceptance, Check, Common acceptance, Gaps to close, Next
step and Done when items (headings match case-insensitively by prefix at any level from `##` to `####`, so
`### Acceptance Criteria` counts, and a section ends at the next heading of the same or higher level) and requires each
to be covered by an intent `acceptance_criteria` item (normalised fuzzy match, code spans verbatim), mapped in
`todo/intent-coverage-<id>-<slug>.json` (so slices of one issue keep separate files) (`{issue_item: intent_item}` with
match scores recorded in `"scores"` and per-item `"ledger"` rows via `intent_coverage.py --write`; the intent item must
exist verbatim and share at least two content tokens at or above `EXPLICIT_MATCH_THRESHOLD` on multi-token items — a
one-token match is refused), or explicitly excluded in the same file:
`{"excluded": {issue_item: {"reason": "delivered by PR #N" | "out of scope: <why>", "pr": N, "intent": "todo/intent-..."}}}`.
An exclusion must name an existing sibling intent file, a verified merged PR (`delivered by PR #N`), or (legacy)
`out of scope: <why>`; a "delivered by PR #N" claim is checked merged via `gh` (skipped with a warning when offline), a
named sibling intent must exist in `todo/`, and every exclusion is listed in the launch log. A claim may cite a merged
PR of any managed repository as `delivered by hac#N`, `coh#N` or `meta#N` (checked in that repository; a bare `PR #N`
still means the default target repository). An acceptance criterion already ticked `[x]` on the issue, in the body or a
comment, counts as delivered: it needs no coverage entry and is left out of the counts below. An unticked acceptance
criterion that only a measurement or a maintainer decision can meet is excluded with `needs maintainer decision: <what>`
or `post-merge measurement: <what>`; the check then requires an issue comment containing that phrase and prints that the
PR must say `Refs`, never `Closes`. An intent covering fewer than half of the issue's unticked acceptance items is
refused unless every remaining sibling intent is queued in `todo/slot-queue.json`. Never map an already-delivered or
out-of-scope item to an unrelated criterion; exclude it. An uncovered item exits 2 and lists it; fix the intent or the
file, never bypass. `intent_coverage.py` requires `--issue` on both launch and `--resume`, and `post-pr-merge` blocks
closing the issue until every acceptance item has a merged PR. Never write harness paths into any target-repo intent.

Drafters never run the target's full suite (meta#374) and never build a prototype worktree, `proto-*` branch or patch
(they read `origin/main` read-only): launch readiness defaults to static-only and CI on the pull request is the
full-suite check (maintainer, 2026-12-26). `--full-suite` and `HOLON_LAUNCH_FULL_SUITE=1` are used only on the
maintainer's word, and only then is the record below required. The coverage file then records the full-suite run on the
intent's base (ledger CF-0175):
`{"full_suite": {"base_sha": "<origin/main sha>", "exit_code": 0, "passed": <count>, "failed": 0}}`. With `--issue` and
the opt-in, a new launch whose file has no such record, a pending one, or a non-zero exit code or failure count is
refused (exit 2, `intent_coverage.full_suite_refusal`); a pending full suite means wait, never launch. That opt-in full
suite is the maintainer's own `uv run task test` in their own shell. No agent runs it: the test guard refuses it, and
`suite_lock.py run` applies the same refusal to its own command. `suite_lock.py run` serves runs that name their test
files: `uv run python .agents/scripts/suite_lock.py run --workspace <worktree> -- uv run pytest <files>`. It takes one
of the target's `HOLON_TEST_SLOTS` slots (the engine's own test lease under the git common dir), and the run has the git
guard's `.agents/bin` removed from its PATH (the `uv` test guard in `.agents/uv-shim` stays), so fixtures that run
`git add -A` in temp repos pass without any maintainer bypass. Never delete a slot by hand (dead or expired holders are
recovered automatically).

The wrapper owns the flow log: every launch and resume appends to `todo/flow-<slug>.log` (truncated slug; directory
override `HOLON_FLOW_LOG_DIR`) under a UTC-stamped `===== LAUNCH` or `===== RESUME` header, with every wrapper and
engine line UTC-stamped and ANSI-free. No redirect is needed; a redirect or a `| tee -a` into the same file is detected
and not duplicated (the wrapper then echoes nothing to that stream), but never truncate it with `>` or a bare `tee`. Dry
runs write no log.

#### Claude credentials are built in

For `--agent claude-agent`, `scripts/run_holon_flow.py` builds the container credentials itself (`scripts/flow_env.py`):
it reads the long-lived OAuth token from `CLAUDE_CODE_OAUTH_TOKEN`, then the legacy file
`~/.holon/secrets/claude-oauth-token` if it still exists, then the OS keychain entry (service `holon`, account
`claude-oauth-token`), which is where the engine keeps it since pull request #271, wraps it in `HOLON_AGENT_SETTINGS`
with the echo padding, and sets `HOLON_TOKEN_REDUCE=0` and `PYTHONUNBUFFERED=1` for the flow process. It also switches
on Claude Code's experimental code mode (`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`, in the flow process and in the settings
`env` the containers read); export `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=0` before launching to switch it off. The token
is never printed. Nothing needs exporting by hand, and an already-set `HOLON_AGENT_SETTINGS` is left alone. When no
credentials can be found the runner stops before dispatch with a message naming what is missing, instead of letting
every Stage 4 reviewer exit with code 1 and no reason.

#### Monitoring Stage Progress

When its watcher script wakes it, the subagent reads the output and the checkpoint file at
`<target_worktree>/.holon/flow/checkpoint-<slug>.json`; the stages leave:

1. **Stage 1 (Intent)**: Verifies `I-.../_` branch creation and `intents.jsonl` entry.
2. **Stage 2 (Plan)**: Verifies `P-.../_` branch, `plans/P-*.md`, and predicted EV in `plans.jsonl`.
3. **Stage 3 (Execute)**: Verifies `E-.../_` branch, code implementation, and `executions.jsonl`.
4. **Stage 4 (Review Loop & Resolver)**: In-container ensemble review passes and native resolver runs.
5. **Stage 5 (Calibration)**: `/calibrated` branch generated and `plans/P-*_calibration.md` written.

---

### Step 3: Handle Failures & Apply Model Fallback Ladder

If `holon flow` exits with an error:

1. **Quota / Credit / Session Limit Errors**: If the exiting run's own failure (the `-> Error:` of its Holon Flow
   Summary, never earlier quota lines the engine already stepped past) contains `session limit`, `insufficient_quota`,
   `RESOURCE_EXHAUSTED`, or HTTP 429. A Stage 4 `Resolver pre-push test failed` halt is a code halt: the wrapper reports
   it as such (`halt_kind: code` in the state file) and never retries it on another model.
   - Find the next model down the active runner's ladder per
     [holon-flow.md](../../holon-flow.md#-sole-change-path-the-holon-flow) and [model-tiers.md](../../model-tiers.md).
   - Never switch `--agent` across runners without the maintainer's go-ahead; report the exhausted ladder instead.
   - Resume the flow using the saved checkpoint:

     ```bash
     holon flow <intent_path> \
       --target-worktree <target_worktree> \
       --agent <agent> \
       --model <new_model> \
       --checkpoint <target_worktree>/.holon/flow/checkpoint-<slug>.json
     ```

2. **Stage Timeout or Transient Blocker**: Once the underlying issue is resolved, resume from the interrupted stage:

   ```bash
   holon flow <intent_path> \
     --target-worktree <target_worktree> \
     --agent <agent> \
     --model <model> \
     --from-stage <stage>
   ```

   The review loop stops at 4 iterations by default and halts for a re-scope. A resume never raises the cap to push past
   that halt: a flow halted at the cap is resumed on its existing branch and PR only if the launcher can extend it,
   otherwise PARKED with its PR kept as an on-hold draft and reported; never re-cut (maintainer, 2026-12-18; amend the
   intent and resume with `--amend-intent`). Pass `--max-review-iterations <n>` on a resume only when the checkpoint
   already recorded more iterations than the default, so the resumed loop keeps the cap it started under.

   To let the engine amend the intent of a flow in place of a re-cut, add `--amend-intent` to the resume; the launcher
   forwards it to `holon flow` after `--checkpoint`, records the run as a resume and refuses it (exit 2, before any slot
   claim) when `--checkpoint` is missing.

   Pass `--max-concurrent-flows <n>` to forward the engine's slot-lease cap unchanged to every `holon flow` launch and
   resume. Without the flag the launcher forwards `HOLON_FLOW_CAP`, else `DEFAULT_CAP` (`slot_keeper_queue.py`), to
   hosted and local runs alike, and admits launches against the same number.

---

### Step 4: Verify Pull Request & Stage 5 Calibration Inclusion

Once the flow finishes:

1. **Locate or Open PR**: Check if an open PR exists for the flow execution branch:

   ```bash
   gh pr list --repo <target_repo> --head "<execution_branch>/_"
   ```

   If not open, create the PR autonomously:

   ```bash
   gh pr create --repo <target_repo> --base main --head "<execution_branch>/_" \
     --title "<slug>: implementation" \
     --body "Automated Pull Request produced by Holon flow."
   ```

2. **Verify Calibration Report in PR Diff**: Verify that `plans/P-*_calibration.md` appears in the PR diff:

   ```bash
   gh pr diff <pr_number> --name-only | grep "_calibration.md"
   ```

   If the calibration report is committed on `<execution_branch>/calibrated` but not yet merged into the PR branch
   `<execution_branch>/_`, fast-forward or merge it:

   ```bash
   git -C <target_worktree> fetch origin
   git -C <target_worktree> checkout "<execution_branch>/_"
   git -C <target_worktree> merge --ff-only "<execution_branch>/calibrated"
   git -C <target_worktree> push origin "<execution_branch>/_"
   ```

3. **Verify Target Mergeability & Clean State**:

   ```bash
   gh pr view <pr_number> --json mergeable,mergeStateStatus
   ```

   **A flow is not finished while its PR conflicts with the target branch (maintainer, 2026-11-23).** If
   `mergeable == "CONFLICTING"` or `mergeStateStatus == "DIRTY"` at the end of the flow, including when the flow itself
   printed "completed successfully", do not report it as terminal. Rerun the flow:
   1. Resolve the conflict through the `resolve-conflict` skill in its own subagent (merge `origin/<target>`; never a
      rebase or force-push; ledger and KB conflicts mechanically; a code conflict that needs a decision goes back to the
      parent, which delegates a higher-tier resolve-conflict subagent). Push.
   2. Rerun the flow from the checkpoint, launched from the harness root, choosing the stage by what the merge did:
      - **Mechanical merge, PR's own diff unchanged** (ledger/KB only): rerun with
        `.agents/skills/holon_flow/scripts/run_holon_flow.py --from-stage calibrate`. Stage 5's merged-head gate
        compares the PR-own fingerprint with the one recorded at approval: when they match it keeps the approval, waits
        for CI on the merged head and redoes calibration; when they differ, or CI fails, it withdraws the consensus and
        restarts Stage 4 itself. **Do not use `--from-stage review` here**: it re-enters the review loop and dispatches
        the reviewers again even though nothing of the PR changed (seen on PR #258, 2026-11-23). Better still, for a
        ledger-only conflict skip step 1 and let the rerun's own conflict gate do the merge: it resolves ledgers itself
        and records the carry-over row.
      - **The PR's own diff changed** (a resolved code conflict), or the approval predates the fingerprint (it was
        recorded by an engine older than PR #254, so the checkpoint's consensus has no `approval_fingerprint`): rerun
        with `--from-stage review`; one fresh review records a fingerprinted approval, and later merges carry it over.
   3. Check mergeability again and repeat until the PR is `MERGEABLE` and `CLEAN` with green CI and the calibration
      report in the diff. If the target branch keeps moving, keep going; report only a conflict you cannot get resolved,
      never "ready" for a conflicting PR.

---

### Forbidden flags and budget changes are refused by the wrapper

`scripts/flow_gates.py` is checked by `run_holon_flow.py` before any work starts (exit 2).

- `--skip-review` is always refused and never forwarded.
- `--skip-preflight` and `--allow-overlap` are refused unless the maintainer authorised them: the environment variable
  `HOLON_MAINTAINER_AUTH` must equal the token in `~/.config/holon-maintainer/auth-token`, a file outside this
  repository that only the maintainer creates. Agents never create, read out or export that token.
- An intent whose scope lists `module_budgets.json` is refused unless it carries a non-empty `module_budget_change`
  field holding the maintainer's quoted instruction. The wrapper never injects the field.

### Stage 3 overlap refusals are parked, not waited out (maintainer, 2026-11-26)

When Stage 3 admission refuses a plan because its touch set overlaps another flow in flight (or the flow otherwise waits
on another flow's PR), the flow does not hold a slot. Never add `--allow-overlap`. Run the wrapper with
`--no-wait-on-overlap` so it stops on the refusal, then park the flow: keep its worktree, branches and checkpoint,
comment on its issue `parked <date>: blocked by <PR/flow> on <files>; resume from checkpoint when <condition>`, stop
only this flow's own processes, and end the subagent. Report the parked flow to the parent at once so the slot is
reused. Resume only from the checkpoint (`--checkpoint`) once the blocker merges or releases the files; never relaunch
without `--checkpoint`, which re-runs intent and plan and leaves duplicate `I-*` branches. Any other refusal (no touch
set declared, discovery unavailable) also stops and is reported.

A flow is never re-cut (maintainer, 2026-12-18; [holon-flow.md](../../holon-flow.md#never-re-cut-amend-the-intent)).
Every halt (scope omission, failed or stale plan, review fix needing more files, conflict, transient failure) is resumed
on the existing branch and PR: when the intent needs changing, edit the git-ignored intent and resume with
`holon flow ... --amend-intent`; `--accept-resume-failure` values need the maintainer's approval per flow. If the engine
refuses the amended resume, PARK the flow with its PR kept as an on-hold draft, report it and file an engine issue
(`holon-agentic-coder#1514`); never re-cut. Immediately on halt, revert that halted PR to draft
(`gh pr ready --undo <PR>`) and post an on-hold comment referencing the PR that replaces it, if a maintainer decision
ever replaces it (maintainer, 2026-12-07; engine automation tracked in `holon-agentic-coder#1337`). Once such a PR is
ready to merge (approved, calibrated, CI green, MERGEABLE/CLEAN, not draft), whoever reports it ready also posts a
"Ready to merge" comment naming the head SHA and stating it supersedes the earlier on-hold comment; keep the on-hold
comment for history (maintainer, 2026-12-09).

Every park, halt, resume and finished PR updates the dependency records on the issue and on the PR body, both sides, in
the same step; a review start replaces the PR body, so restore the `## Dependencies` block afterwards
([rule](../../coordination.md#dependencies-on-the-issue-and-the-pull-request)).

Pre-flight (step `preflight:overlap`, holon-agentic-coder-ref-metadata#270) refuses (exit 2, before any worktree is
made) a new launch whose intent scope (or `touch_set`) shares a file with an open pull request in the target repository
or with a local `apps/<repo>/flow-*` worktree (its latest plan branch Touch Set, else its diff against `origin/main`),
naming the PR number or flow slug per file. Ledger, `plans/`, `executions/` and `holon-knowledge/` files are ignored;
the flow's own slug and PRs, PRs passed with `--supersedes`, and flows whose PRs are all merged or closed are skipped. A
`gh` failure fails closed. Resumes (`--checkpoint`, `--from-stage`) and an authorised `--allow-overlap` skip it. Run the
same check by hand with
`uv run python .agents/scripts/launch_readiness.py --repo apps/<repo> --intent <intent.json> --issue <repo>#<N>` (exit 1
on overlap or when the wrapper's coverage or full-suite check refuses, or when a scope path is not on `origin/main` (or
a new file under an existing directory), or when a patch passed with `--prototype` reaches outside the scope, each line
naming the check; 0 clear; 2 when `gh` fails). The opt-in prototype checks are described in
[coordination.md](../../coordination.md) (holon-agentic-coder-ref-metadata#301).

Base CI: a new launch, and a resume that enters at Stage 1, 2 or 3, neither waits for nor refuses on a pending or red
base. The launcher logs one line and the engine requires a green base before Stage 3 (`holon-agentic-coder#1939`); a
`base_ci` verdict from `holon launch-check` is ignored for the same reason. Pre-flight (step `preflight:base-ci`) still
refuses (exit 2, before any worktree is made) where the engine does not gate or the repair exemption needs authorising:
a resume that enters at review or calibrate, and a launch or resume with `--repairs-base`. A resume waits for a red
base: the launcher logs the failing check and its run every few minutes and starts by itself when the base, or a newer
head of it, is green. A base still red after 3600 s (override: `HOLON_BASE_CI_RED_WAIT_SECONDS`, the engine's variable;
0 refuses at once) is refused naming the check and its run, a base still pending after 1200 s (override:
`HOLON_BASE_CI_PENDING_SECONDS`) is refused too, and CI it cannot read at the start fails closed. A base that changes
between pending and red is waited for up to the larger limit, never both added. Retries after a network failure share
that wait and every GitHub call ends after 30 s, so the step takes at most the larger limit plus 450 s (4050 s by
default). A repair flow never waits for a red base: a `--repairs-base` start is judged at once and needs an open
critical issue on a green base too, and a resume whose checkpoint carries the repair mark starts without this check. An
intent that declares `repairs_base: true` without `--repairs-base` and without a marked checkpoint is refused at once,
whatever the base CI says, because the engine would copy the mark into the checkpoint. The base is the intent's
`target_branch` (a decomposed child's parent plan branch), else `main`; a `--target-worktree` alone does not change it.
Only the repair flow starts Stage 3 on a red base: pass `--repairs-base <issue>` naming the open `critical` issue for
the red base (`--main-red-fix` is a hidden deprecated alias kept for resumes of flows launched before the rename). A
flow the engine refuses at Stage 3 resumes from its checkpoint once the base is green.

Flow branch (step `preflight:flow-branch`, before the resume checks and again after a base wait): the launcher fetches
the flow branch. A branch that is only behind origin is fast-forwarded; one that moved on both sides is refused naming
both heads; one that is behind while the worktree has uncommitted changes is refused and left as it is. Untracked and
git-ignored files stay; the resume is refused, naming the file, only when the fast-forward would overwrite one. A
worktree with a detached head (unless it is at the tip of the flow branch, where the engine re-attaches it) or on a
branch of another flow is refused with the reason; at review and calibrate the plan branch is refused too, while a child
branch of a split flow is accepted.

Resume checks (step `preflight:resume`): a plan or execution branch named in the checkpoint but missing on origin is
refused first, with its backup ref and the command that restores it. Before Stage 3 the launcher fetches main; a failed
fetch is a refusal. A plan that is behind `origin/main` goes on by itself when no commit on main since the plan touches
a file of the plan or intent (standing approval of the maintainer, 2026-12-24); the launcher logs every commit it
checked. The files are the touch set the engine recorded for the plan, every path in the plan's Touch Set section, the
file lists of the intent and the checkpoint, and the files the branch changed. When main changed one of them, it refuses
(`plan-tip-ancestry`) and names the file and commit; when the engine recorded no touch set and a Touch Set line names no
file for certain, it refuses and names the line. With `--amend-intent`, an intent that leaves out a field the checkpoint
records is refused naming it, and an amendment that changes a replanning field and also narrows the scope is refused
here, before any wait, naming the paths (the rule of the engine's `_flow_amend_in_place.py`). `--retire-plan` acts only
after every other launcher check has passed: it backs up the local and the origin tip of every named branch, deletes
them on origin all together or not at all, and only then locally.

Pre-flight also runs `preflight:launch-cap` (refusing exit 2 when 8 live flows are already running, CF-0187) and
`preflight:quota` (`scripts/flow_quota.py`, exit 2, skipped on `--dry-run`, `--skip-preflight`,
`--from-stage calibrate`, or non-quota flows such as `pi-agent` with `HOLON_LOCAL_LLM=1`): it checks any active quota
marker under `~/.holon/quota-markers/` first and refuses without probing until the reset passes, else runs a one-turn
runner probe (`holon doctor --json`) and refuses on quota exhaustion while recording the marker. During a flow,
`limit-wait` waits only when the reset is within `HOLON_LIMIT_WAIT_MAX_SECONDS` (default 60 min); longer resets record
the marker and exit 3 asking for the maintainer's runner decision.

### Push notifications (ntfy.sh)

`scripts/run_holon_flow.py` sends **one** push notification, and only when calibration is done: the flow exited cleanly
and its checkpoint records Stage 5 as completed (`white_check_mark`, through `scripts/notify_ntfy.py`). A flow that
stops, fails or waits on a usage limit sends nothing, and neither does the limit watcher. The one other message is "Main
conversation is gone" from `.agents/scripts/wake_orchestrator.py`: one fixed text per lost main conversation, with no
card, repository or path (see the run-247 skill). The topic is read from `HOLON_NTFY_TOPIC` or
`~/.holon/secrets/ntfy-topic` (mode 600, never committed or printed in reports; anyone who knows it can read the
messages). With no topic configured it silently does nothing. Messages stay on the ntfy server for a while, so they
carry only the intent slug and the PR number (no URL or repository name). Send a manual one with
`uv run python .agents/skills/holon_flow/scripts/notify_ntfy.py "Title" "Message" --priority high`; use it after any
hand-run `holon calibrate` that the maintainer is waiting on, and only once calibration has finished.

### Step 5: Terminal Completion & Notification

0. **Wrapper gate and state file**: `run_holon_flow.py` itself exits non-zero when the flow exits 0 but the PR is
   missing, the calibration report is absent from the PR diff, or the PR is CONFLICTING/DIRTY, and waits (bounded, 45
   min, via `gh pr checks`) for pending checks before reporting success. Once `verify` passes on an open PR,
   `verify:batch-readiness` (`scripts/flow_batch_readiness.py`) checks for other ready open PRs in the same target and,
   when at least one exists, runs `pr_readiness.check_batch` in a scratch worktree to append the `BATCH READY:` or
   `batch not ready:` row to `.agents/ledger/batch-readiness.jsonl` and record `batch_readiness_verdict` in the state
   file (skipping when no other ready PR exists). It writes `.subagent/flow_<slug>_state.json` itself at the end
   (status, PR number/url, stage reached, consensus, calibration EV when logged, merge state, next action, `log_path`,
   and `steps`: wrapper step timings with UTC start/end and elapsed seconds for pre-flight and its worktree,
   prerequisites and auth-env parts, each `holon-run`, each engine stage, overlap and limit waits, and verify; the same
   start/end lines are in the log); the slot orchestrator only reads it and may add fields. A merged PR is a clean
   finish. Dry runs skip all of this. A "spend limit" message is a quota error: with no reset time the wrapper steps
   down the ladder, with a named reset it waits (within the 60-minute `limit-wait` bound).
1. **Write State Artifact**: Record completion summary to `.subagent/flow_<slug>_state.json`:

   ```json
   {
     "slug": "<slug>",
     "status": "COMPLETED",
     "pr_number": 138,
     "pr_url": "https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/138",
     "predicted_ev": 78.5,
     "actual_ev": 82.1,
     "delta_ev": "+3.6",
     "calibration_report": "plans/P-1794049540-antigravity-agent-gemini-3.8-flash-medium_calibration.md",
     "next_action": "awaiting_human_merge"
   }
   ```

2. **Notify the main orchestrator**: Call `send_message` to the parent conversation ID to report ready (below), stuck or
   needs a decision:

   ```text
   Holon Flow for '<slug>' has completed all 5 stages.
   - PR: https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/<pr_number>
   - Consensus: APPROVED
   - Calibration: Included in PR diff (EV predicted: <pred>, actual: <act>, delta: <delta>)
   - Merge State: Clean & Mergeable
   - Next Action: Ready for human maintainer merge.
   ```
