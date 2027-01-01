---
name: post-pr-merge
description: >-
  Automates the complete post-merge lifecycle after a Pull Request merges to main (fast-forwarding main worktree,
  running install-holon/install-coherence, verifying every GitHub Issue acceptance criterion against the merged diff,
  closing the linked GitHub Issue and moving its Project #2 card to Done, pruning worktree/branches, and picking up the
  next Ready card). Activate this skill whenever the user announces a PR has been merged, or requests post-PR merge
  automation.
---

# Post-PR Merge Skill (`post-pr-merge`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here. Name the subagent `#<N> - post-merge` (see
> [subagents.md, "Subagent names"](../../subagents.md#subagent-names)).

> [!NOTE] **Normally invoked by the merge-queue watcher** (`.agents/scripts/merge_queue_watcher.py`), once per batch of
> PRs merged since its last poll, without waiting for the maintainer or the main orchestrator (see
> [pr-merging.md](../../pr-merging.md#merge-queue-watcher-maintainer-2026-12-10)). Under the watcher: close an issue
> only when every Acceptance item is delivered (note multi-slice issues instead), and prune with `--no-sweep`.

This skill orchestrates the end-to-end post-merge lifecycle across the Holon ecosystem (`holon-agentic-coder`,
`holon-coherence`, and `holon-agentic-coder-ref-metadata`) once a Pull Request is merged into `main`.

Who runs it ([two orchestrators](../../coordination.md#two-orchestrators)): the merge watcher's post-merge subagent,
which is neither orchestrator, or the card's slot orchestrator for its own card. The main orchestrator never runs these
steps inline.

---

## 📐 Architecture & Principles

1. **Human-Only Merge Invariant**: Agents never merge PRs that target `main` (`gh pr merge` is strictly forbidden for
   them; see [pr-merging.md](../../pr-merging.md) for PRs into other branches). This skill activates **only after** the
   human maintainer merges the Pull Request on GitHub.
2. **Deterministic Post-Merge Sequence**:
   - **Step 1: Verify the Merge**: Confirm that the PR is merged; no worktree moves yet.
   - **Step 1b: Verify Main CI on the Merged Head (`main_ci_check.py`)**: Wait for the push-to-main workflows on the
     last merged head; when red, bisect over the sweep to the breaking PR, log a critical issue and hold new launches on
     that repository.
   - **Step 2: Fast-Forward `main` and Install (`install-holon` / `install-coherence`)**: Only while no flow lives,
     fast-forward the `apps/<repo>/main` worktree and directly after it rebuild the Docker images via Buildx Bake and
     reinstall the CLI tools to `~/.local/bin/`, so subsequent flows run against latest code. Otherwise postpone both.
   - **Step 2b: List and Resync Stale Open PRs**: Re-check every open PR into `main` against the merged result and
     resync the ones the merge left stale.
   - **Step 3: Verify GitHub Issue Acceptance Criteria & Close Issue**: Inspect the linked GitHub Issue's acceptance
     checklist (`gh issue view <N> --repo <owner>/<repo> --json body,state`) against the merged PR diff
     (`gh pr diff <N> --repo <owner>/<repo>`). Tick off every criterion verified by the merged diff; if ALL acceptance
     items are satisfied, close the GitHub Issue with a resolution comment naming the PR, merge SHA, and verified
     criteria. If ANY acceptance criterion remains unticked, keep the issue open (or reopen it if auto-closed by
     `Closes #N`) and queue follow-up slices. Acceptance criteria in issue comments count too (see Step 3).
   - **Step 4: Clean Up PR Worktree, Flow Branches & Stale Plans (`clean-workspace`)**: Remove the merged PR's worktree,
     its earlier attempts and its flow branches (local and remote), delete what other flows of closed cards left behind,
     and prune stale tracking refs.
   - **Step 5: Update GitHub Project #2**: Move the delivered card (`PVT_kwDOD5xIM84Bvutc`) to `Done` and clear `Host` /
     `Lease Until` ONLY once every acceptance criterion on the linked GitHub Issue is verified and closed (if any item
     remains, return the card to `Ready` with `Host`/`Lease Until` cleared and queue follow-up PRs), then pick up the
     next card from the top of the `Ready` column.
   - **Step 6: Commit Harness State, Recommend & Backfill Next Task**: Commit any updated harness files to the current
     operational harness branch, report next priority cards from Project #2 `Ready`, and automatically launch the next
     highest-priority ready issue via `holon-flow` while a slot is free.

---

## 🛠️ Step-by-Step Execution Guide

### Step 1: Verify PR Merge State

Verify that the target PR is actually merged using the GitHub CLI:

```bash
gh pr view <pr_number_or_url> --repo <owner>/<repo> --json state,mergedAt,mergeCommit
uv run python .agents/scripts/pr_readiness.py <pr_number_or_url> --repo <owner/repo> --record
```

Record the output of `pr_readiness.py --record` (head SHA, Stage 5 calibration presence, and merge-time CI check state)
in the issue's resolution comment in Step 3. If `state != "MERGED"`, halt and inform the user that the PR is still open.

When invoked by `merge-queue-watcher`, send an immediate one-line intake message to the main orchestrator right after
`merge_handover.py --take` (or `--take-all`), **before** waiting on `main` CI in Step 1b:

```text
merge intake: <repo>#<N> (<sha>) taken; verifying main CI and post-merge
```

The `main` worktree of the target stays as it is until Step 2: the installed `holon` runs out of it, so its new code and
the installation belong together.

---

### Step 1b: Verify Main CI on the Merged Head (holon-agentic-coder-ref-metadata#249)

A sweep of PRs each green on its own base can still leave `main` red (2026-12-05: coherence #111 + #115, HAC #579 +
#581). Check the push-to-main CI on the merged head before anything else builds on it. Pass every PR merged in this
sweep, one `--pr` each:

```bash
uv run python .agents/scripts/main_ci_check.py --repo <owner>/<repo> --pr <N> [--pr <M> ...]
```

The script waits (bounded, `--timeout` seconds per commit, default 900) for the check runs on the last merged commit.

- `MAIN GREEN` (exit 0): carry on.
- `MAIN RED` (exit 1): it compares the sweep's base and each merge commit in merge order, names the first PR whose merge
  commit is red (or says `origin/main was already red`), and files one `critical` bug issue (`gh issue create`, added to
  Project #2) with the failing jobs and the breaking commit. It never logs a duplicate: when an open `critical` issue
  names the repository and every failing job (or the open issue carrying the same breaking commit), or the issue given
  with `--known-issue <repo>#<N>`, it comments the new evidence (head, failing jobs, sweep) on that issue and reports it
  instead. Copy its `HOLD LAUNCHES: <repo>` line into the report: the main orchestrator launches no new flow on that
  repository until the issue is fixed, and Step 6 does not backfill on it. The engine refuses Stage 3 on a red `main`,
  and `run_holon_flow.py` refuses resumes that enter at review or calibrate, except for the repair flow
  (`--repairs-base <repo>#<N>`). Still finish Steps 2 to 5 and report the new issue in Step 6.
- `main CI not confirmed` (exit 2): the head is still pending at the deadline. Never report it green; re-run the check
  before Step 6 and report the pending state if it persists.
- `MAIN CI CAPACITY-CANCELLED` (exit 2, printed at once, no wait): a job on the head completed as `cancelled` before it
  got a runner (no runner, zero steps). It is not a code failure and no issue is logged. The line names each job with
  its workflow run and job id and the `gh run rerun <run> --repo <owner>/<repo> --failed` command; run that, then re-run
  the check. Never report the head green until the re-run passes.
- `WARN: no BATCH READY verdict recorded for sweep ...`: a sweep of two or more PRs has no `ready` row on the same heads
  in `.agents/ledger/batch-readiness.jsonl`. Copy the line into the report; the sweep's combined check is unaudited.

---

### Step 1c: Required Status Checks on `main` (holon-agentic-coder-ref-metadata#299)

`main` of each target repository must carry an active `required_status_checks` ruleset rule, or a PR can reach `main`
while a check is still running or red. Run once per post-merge run:

```bash
uv run python .agents/scripts/check_required_checks.py
```

- `REQUIRED CHECKS OK` (exit 0) for both repositories: carry on.
- `REQUIRED CHECKS MISSING` (exit 1): copy the line into the report. Do not halt the post-merge run and never edit a
  ruleset from this skill; the maintainer owns rulesets. The merge queue is disabled (maintainer, 2026-12-14; see
  [pr-merging.md](../../pr-merging.md#merge-queue-disabled-maintainer-2026-12-14)), so a missing check blocks the
  maintainer's direct merge rather than a queue.

---

### Step 1d: One ty Version Across Repos (holon-agentic-coder#1383)

The harness, `holon-agentic-coder` and `holon-coherence` pin the same exact `ty` version (maintainer, 2026-12-10). A
merge is when a target's pin can change, so run once per post-merge run:

```bash
uv run python .agents/scripts/check_ty_pins.py
```

It reads the harness `pyproject.toml` and each target's freshly fetched `origin/main:pyproject.toml` through
`git -C apps/<repo>/.git`, never a main worktree checkout.

- `TY PIN OK` and `TY NOT YET ADOPTED` (exit 0): carry on. A repo without `ty` yet is still on the side-by-side path of
  the compatibility principle and does not fail.
- `TY PINS DIFFER`, `TY PIN NOT EXACT`, `TY PIN AMBIGUOUS` or `TY PIN UNREADABLE` (exit 1): copy the line into the
  report and log an issue to realign the pins through a flow (or a harness commit for the harness pin). Do not halt the
  post-merge run.

---

### Step 1d2: Ready-PR Drift Check

Each pass run `uv run python .agents/scripts/check_ready_prs_in_review.py --json` (read-only, report-only): it exits 1
for each ready-to-merge PR whose issue is not `In review`, lacks a `## Pull request` section naming the PR URL, or (with
`Refs` or an unticked acceptance criterion) lacks a `Partial:` line with a reason per unmet one (a parent linked by
`Refs` is skipped); report the findings to the main orchestrator.

The rule it checks (maintainer, 2026-12-17; confirmed 2026-12-23 on hac#1406, superseding its 2026-12-15 wording): A
card moves to `In review` when its flow reports the PR ready, even when only some acceptance criteria are met, provided
every acceptance criterion has been verified against the PR diff (each met one ticked with a comment citing PR + head
SHA), every unmet one is named with why this PR cannot meet it and where it will be delivered, and deliberate slices
live on child cards (the parent keeps the full `## Acceptance`). `Done` still requires every acceptance criterion ticked
and verified, the change merged to `main` and CI green.

### Step 1e: Promote Pending Ledger Fragments (holon-agentic-coder-ref-metadata#359)

The scheduled `promote-ledger.yml` of each target needs a `HOLON_LEDGER_BOT_TOKEN` secret and skips without it, so
pending fragments piled up. Promotion therefore also runs here, once per batch and target, with the operator's own `gh`
login (so the promotion PR gets CI). The scheduled workflow stays beside it:

```bash
uv run python .agents/scripts/ledger_promotion.py [--repo <owner>/<repo>] [--dry-run] [--force]
```

It mirrors the workflow's safeguards: it skips when an open `holon-ledger-promote/*` PR exists or `origin/main` has no
pending fragment; runs `holon ledger promote --json` in a throwaway detached worktree off `origin/main` (never a main
worktree), so held fragments stay pending and the default root-intent threshold applies (`--force` bypasses it); fails
closed when any changed path (a rename counts under both names) lies outside `holon-knowledge/ledger/`; otherwise it
commits those ledger paths only, pushes `holon-ledger-promote/<utc-timestamp>` and opens a PR into `main` with `gh`. It
never pushes to `main`, merges or enables auto-merge. `--dry-run` reports what would be promoted and changes nothing.
Row order is the engine's job: `holon ledger promote` inserts each late row by `created_at` and never moves an existing
row (hac#1513, hac#1519), so the script does no ordering of its own. Copy each `LEDGER PROMOTION <repo>: ...` line into
the report; `failed` is an alert, not a halt.

---

### Step 2: Fast-Forward `main` and Install, Only While No Flow Lives

The installed `holon` runs out of `apps/holon-agentic-coder/main`. A fast-forward or an installation under a live flow
gives that flow another engine or other images, so both happen together, after the CI check of Step 1b, and only while
no flow, wrapper, lease or container lives on this host. `sync_main.py` checks that; `&&` keeps the installer from
starting when it refuses. Never run the two commands separately and never leave out `--no-sync`: the line has already
moved the worktree.

The `main` worktree must already be on `main` and clean: flows run in their own `flow-<slug>` worktree and never leave
it elsewhere. If it is on another branch or has tracked changes, do not paper over it: report it, because something ran
in the `main` worktree.

Run `uv run python .agents/scripts/check_main_worktrees.py` before the fast-forward and again after it; a non-zero exit
means something ran in a `main` worktree (including a created or changed git-ignored `.venv` or tool cache), so report
it and record it in the failure ledger instead of continuing. Do not pass `--accept-tool-state` here; the main
orchestrator re-baselines with it only after the violation is in the ledger.

Run the one line that fits the batch, **once per batch** and not once per PR. For a harness merge, after `main` CI
passes in Step 1b, fast-forward the clean root checkout (`git pull --ff-only origin main`) so live watchers pick up the
updated scripts, and skip the target install lines below.

Only `holon-agentic-coder` merged:

```bash
uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main && uv run python .agents/skills/install_holon/scripts/install_holon.py --holon-only --no-sync
```

Only `holon-coherence` merged:

```bash
uv run python .agents/scripts/sync_main.py apps/holon-coherence/main && uv run python .agents/skills/install_coherence/scripts/install_coherence.py --no-sync
```

Both merged:

```bash
uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main apps/holon-coherence/main && uv run python .agents/skills/install_holon/scripts/install_holon.py --all --no-sync
```

- **Exit 4, `POSTPONED`**: something named in the line still uses `holon`. Nothing was installed. Do not stop the flow,
  do not fast-forward by hand and do not install. Carry on with the other steps and copy the `POSTPONED` line into the
  report, so that the main orchestrator can decide whether new launches wait for the installation. Do not report the
  queue entry with `--done`, also when Step 4 calls a deferred cleanup complete.
  - **Who runs the line again**: whoever took the entry from the queue (the merge watcher, or the card's slot
    orchestrator), when nothing named lives any more; then Step 2b, then `--done`.
  - **Note it**: when all other steps are finished, run
    `uv run python .agents/scripts/merge_handover.py --postpone <repo>#<N>`. The entry then stays quiet while a flow
    lives and is a stoppage (`merge-untaken`) as soon as none does. The command refuses when no flow lives: then run the
    line at once. If the line answers 4 again, it names a leftover container or a launch that has just begun: report it.
  - Without that note, or 30 minutes after it when it cannot be read whether a flow lives, the open entry is a stoppage
    too, and other cards are not launched until somebody handles it. That person takes it with
    `uv run python .agents/scripts/stoppages.py --take <repo>#<N> --by <name>` and renews it every 30 minutes until the
    line has run.
- **Any other non-zero exit**: report it. `main` can then be ahead of the installed engine (the installer failed, or the
  second of two worktrees did), so say so and run the same line again once the cause is gone.

The installers rebuild the images of the merged range (all 8 role images `holon/base`, `holon/orchestrator` and
`holon/agent-*`, or `holon-coherence:latest`) and reinstall the tool editable from the `main` worktree. They serialize
on `holon-install.lock` (a concurrent caller waits and reuses the build if images already match `origin/main`), and skip
the image rebuild, logging which images were skipped and why, when the merged range touches no image input (`--force`
overrides).

Never `git pull` here: concurrent fetches in the same worktree rewrite its `FETCH_HEAD` between the pull's fetch and its
merge ("Cannot fast-forward to multiple branches"). `sync_main.py` fetches `main` into `origin/main` without writing
`FETCH_HEAD` (retrying on ref-lock contention), then runs `git merge --ff-only origin/main`.

Afterwards verify that `git -C apps/<repo>/main rev-parse HEAD` is `mergeCommit.oid` of the last merged PR or a later
commit, and verify the installed tools:

```bash
holon --version
holon-coherence -h
```

---

### Step 2b: List and Resync the Open PRs the Merge Left Stale (holon-agentic-coder#861)

A PR can stay `MERGEABLE`/`CLEAN` with green CI from its old base and still turn `main` red once merged. Run once per
merged target repository per batch, after Step 2 (so the installed `holon` is current; when Step 2 is postponed, wait
with it). Set `OLD_BASE` to the parent of the batch's first merge commit on that repository (`<mergeCommit>^`):

```bash
REPO=holon-agentic-coder
GIT_DIR_OF_REPO=apps/$REPO/.git
git -C "$GIT_DIR_OF_REPO" fetch --no-write-fetch-head origin +refs/heads/main:refs/remotes/origin/main
gh pr list --repo Holon-Agentic-Coder/$REPO --state open --base main --limit 100 \
  --json number,headRefOid,isDraft,mergeable > todo/open-prs-$REPO.json
PR_ARGS=()
for pr in $(jq -r '.[].number' todo/open-prs-$REPO.json); do
  git -C "$GIT_DIR_OF_REPO" fetch --no-write-fetch-head origin "refs/pull/$pr/head"
  PR_ARGS+=(--pr "$pr:$(jq -r --argjson n "$pr" '.[] | select(.number == $n) | .headRefOid' todo/open-prs-$REPO.json)")
done
holon recheck-budget-prs --target-worktree "$GIT_DIR_OF_REPO" "${PR_ARGS[@]}"
git -C "$GIT_DIR_OF_REPO" diff --name-only "$OLD_BASE" origin/main -- holon-config/hygiene \
  '*pyproject.toml' '*ruff.toml' '*.pre-commit-config.yaml' '*.prettierrc*' '*.prettierignore'
```

`recheck-budget-prs` reads fetched refs only (no checkout, no restart, no comment) and measures the module budget of
each head merged with `origin/main`. Never pass it `--old-base` here: a PR can exceed a budget after a merge that
changed no hygiene configuration. It exits 1 when any PR is not `clean`; that is a finding, not a failed run. It is slow
(about a minute per open PR on `holon-agentic-coder`), so give the command a long timeout.

List every stale PR in the report with its number, its reason and the action taken. Draft PRs are listed too. Never
touch the branch of a PR whose flow is still running.

- `conflict`, or `mergeable` is `CONFLICTING`: resync with the [`resolve-conflict`](../resolve_conflict/SKILL.md) skill
  in its own lowest-tier subagent, then re-run the flow from review.
- `stale_budget`: merging `main` alone does not fix it. Re-run the flow from review on its existing branch and PR (amend
  the intent when it must change), and do not report the PR ready until the re-check says `clean`.
- The `git diff` above prints a path (hygiene or lint configuration changed) and the PR is `clean`: its CI ran against
  the old configuration. Resync with `gh pr update-branch <N> --repo Holon-Agentic-Coder/$REPO` (a merge commit, never
  `--rebase`) and wait for CI on the new head; a head that was reported ready is reported again with the new SHA.
- `error`: the PR was not checked. Report the detail; never count it as clean.

Under the merge-queue watcher, only list: it never comments, re-runs or updates a PR, so the main orchestrator has the
slot orchestrator of each such PR do the resync.

---

### Step 3: Verify Acceptance Criteria & Close Linked GitHub Issue

Locate the GitHub Issue linked to the merged PR (from PR body `Closes #N`, intent `issue_number`, or Project #2
`Flow Branch`), and inspect its body and merged diff before closing:

```bash
gh issue view <issue_number> --repo <owner>/<repo> --json number,title,state,body,url
gh pr diff <pr_number> --repo <owner>/<repo> --name-only
gh pr diff <pr_number> --repo <owner>/<repo>
```

1. **Verify EVERY Acceptance Criterion Against the Merged Diff**:
   - Read the issue comments as well (`gh issue view <N> --repo <owner>/<repo> --json comments`): every `- [ ]` /
     `N. [ ]` item in a comment is an acceptance criterion. Tick it by editing the comment
     (`gh api -X PATCH repos/<owner>/<repo>/issues/comments/<id>`, appending the evidence) or mark it
     `- [x] ~~<text>~~ superseded by <decision/PR>`; copy a comment-added criterion into the body's `## Acceptance`. A
     closed issue never keeps an unticked comment acceptance criterion (`check_board_invariants.py`
     `closed-issue-comment-acceptance`).
   - Check every `- [ ]` item under `## Acceptance` (or `### Acceptance Criteria`) in the GitHub Issue body directly
     against the merged PR diff and `pr_readiness.py --record` output.
   - Update the issue body (`gh issue edit <issue_number> --repo <owner>/<repo> --body ...`) to check `- [x]` ONLY for
     items strictly delivered by the merged diff (citing the PR `#N` and commit SHA), leaving any unverified or
     out-of-slice item as `- [ ]`.
   - **Child card (a sub-issue; PR says `Closes #<child>` and `Refs #<parent>`)**: verify and close the child as below
     (it goes to `Done`), then on the parent: tick each acceptance criterion annotated `(slice: <repo>#<child>)` that
     the merged diff delivers, with a resolution comment citing child, PR and merge commit; leave the parent OPEN
     without `unmet-acceptance`; close it (resolution comment) only when every acceptance criterion is ticked and every
     child is closed; never reopen a parent because a slice merged.
2. **Close Only When 100% Delivered — Otherwise Reopen / Keep Open**:
   - **All acceptance criteria `- [x]`**: post a resolution comment summarizing key deliverables, verification/tests,
     Stage 5 calibration status, and merge SHA (`<short_commit_sha>`), then close the issue
     (`gh issue close <issue_number> --repo <owner>/<repo> --comment ...`).
   - **Any acceptance criterion still `- [ ]`**: DO NOT leave the issue closed. If GitHub auto-closed it via
     `Closes #N`, immediately reopen it (`gh issue reopen <issue_number> --repo <owner>/<repo>`), post a progress
     comment listing delivered vs remaining acceptance items, and ensure follow-up PR slices are queued in `Ready`. For
     a merged legacy single-card partial PR (`Refs #N`, `Partial: N of M acceptance criteria met` (legacy `boxes met`)
     in the issue's `## Pull request` section) always keep the issue OPEN (reopen if auto-closed) and label it
     `unmet-acceptance` (`gh issue edit <N> --add-label unmet-acceptance`).
3. **Dependency records**: strike the entry on every issue and PR this merge unblocks, and the merged card's `Blocks:`
   entry, in the same step ([rule](../../coordination.md#dependencies-on-the-issue-and-the-pull-request)).
4. **Closure check and quoted figures**:
   - Run
     `uv run python .agents/skills/holon_flow/scripts/intent_coverage.py --issue <repo>#<N> --check-closure --pr <N> --slug <slug>`
     and close the issue only when all criteria pass; update `.agents/invariants.yml` in the same commit if the issue is
     listed under an entry's `issues`.
   - A figure quoted in any resolution or comment (a count, a score, a duration) comes from the flow's own execution or
     calibration record, or from the audit snapshot; never a fresh run in a `main` worktree. When no record holds the
     figure, measure it in a throwaway clone in the scratch directory
     (`git clone --no-hardlinks apps/<repo>/main <scratch>/measure-<name>`), never in a worktree. The command guard
     (`.agents/scripts/git_guard.py`) refuses `python`, `uv run`, `pytest`, `make` or a repository script whose working
     directory, `--project` or script path is inside `apps/<repo>/main`.

---

### Step 4: Clean Up PR Worktree & Branches

Two scripts of this repository do the whole step. **Never write a script of your own for it, and never type the git
commands by hand**: on 2026-12-29 a hand-written cleanup, most likely by rewriting the shared git configuration, stopped
three running flows; it also deleted the branches of an open card and went on after its backups had failed
(`holon-agentic-coder-ref-metadata#692`).

Both scripts (`post_merge_prune.py` in 4a, `clean_workspace.py --git-only` in 4b) keep these rules themselves:

- **No cleanup while a flow lives.** With a live or unreadable entry for that repository in `.subagent/flows/` they
  delete nothing there, print `CLEANUP DEFERRED`, exit 3 and add the command to `todo/flow-baseline/cleanup-pending.md`.
- **No backup, no deletion.** Unmerged commits go into a verified bundle, uncommitted files and the checkpoint are
  copied to `todo/stale-worktree-backups/` and the token and time record to `todo/flow-baseline/`
  ([why](../../coordination.md#slot-orchestrators-and-token-measurement)). `BACKUP FAILED` names what was kept.
- **An open card keeps everything**, whatever its checkpoint or pull request says. An issue state that cannot be read
  counts as open.

When no flow is live, first run the commands noted in `todo/flow-baseline/cleanup-pending.md` and remove the line of
each one that no longer ends with exit 3.

_Note: the scripts never touch `apps/<repo>/main`; neither do you._

#### 4a. The merged flow's branches and earlier attempts (holon-agentic-coder-ref-metadata#252)

The squash merge leaves the flow's own branches behind. Delete them with the prune script, never by hand (the 12-PR wave
#518 to #548 skipped the hand commands and left 95 branches behind, CF-0119). Pass every PR merged in this sweep on that
repository, one `--pr` each:

```bash
uv run python .agents/scripts/post_merge_prune.py --repo apps/<repo> --pr <N> [--pr <M> ...] [--supersedes <S> ...] --close-superseded [--no-sweep] [--dry-run]
```

Pass `--no-sweep` whenever any other flow, slot orchestrator or audit is live in the workspace (the usual case): the run
then removes only the merged PRs' own flow files and review artifacts in the real harness root and leaves every other
`todo/` file and `.subagent` archive alone (holon-agentic-coder-ref-metadata#286). Never point the script at a scratch
harness root to get that effect; it also switches off the scoped cleanup. The workspace-wide sweep belongs to the
`clean-workspace` skill.

For each `MERGED`/`CLOSED` PR it takes the `I-<ts>-<slug>/` prefix from the head ref and, scoped strictly to that
prefix, removes the intent's worktrees and `flow-<slug>`, then deletes its `_`, `P-.../_`, `E-.../_` and `calibrated`
branches locally and on origin. Earlier attempts — matched by `base_slug` (same slug with or without a `-vN` suffix and
an older intent timestamp), `--supersedes <S>`, `Supersedes #S` / `--supersedes` in the PR body, checkpoint
`superseded_pull_requests`, or `<!-- holon-pr-superseded-by:#<M> -->` on an open PR, including renamed `-v2` slugs — are
deleted the same way. Deprecated and superseded PRs must be closed immediately when deprecated or replaced (maintainer,
2026-12-20); as a safety net during post-merge, because Step 1 already verified the superseding PR is `MERGED`,
`--close-superseded` closes any remaining confirmed superseded open PRs via
`gh pr close <S> --comment "Superseded by merged PR #<M>"` (never `gh pr merge`) before bundling and pruning them. It
refuses an intent held by a live `holon-flow-run-<slug>.lock` `flock`, a live flow process, a parked or active
checkpoint, or an unclosed open PR, and leaves it in place; an unclosed superseded-attempt open PR does not block
pruning the merged PR's own branches or running `clean_transients`. It finishes with `fetch --prune` and re-lists local
refs, origin heads and worktrees.

It also prunes plain head branches and drafter worktrees (holon-agentic-coder-ref-metadata#402): for every `MERGED` PR
in the batch, including one whose head is not a flow branch such as `holon-ledger-promote/<stamp>`, it deletes the head
branch locally and on origin, only when the branch tip equals the PR's `headRefOid`; it keeps `main`, `master`, any
protected branch and any branch backing a live worktree, and reports each as `HEAD KEPT`. It removes leftover `proto-*`
and `prototype-*` worktrees of the repo whose issue number is closed or whose slug is a merged flow's slug, and
`pr<N>-*` review worktrees of the merged PRs, after the same backup, and keeps any worktree a live process names.

After the branches, the same run cleans the harness `todo/` and `.subagent/` for every PR whose intents were not refused
(maintainer, 2026-12-05; holon-agentic-coder-ref-metadata#262), through the guarded cleanup in `clean_workspace.py`:

- the flow's own `todo/` files: `flow-<slug>.log` and its `.log.attemptN` files for the merged intent and its earlier
  attempts, and, only when the issue is closed, `intent-<id>-<slug>.json` and `intent-coverage-<id>*.json`; an issue
  that stays open (more slices to run) keeps both;
- without `--no-sweep` only: every other stale transient `todo/` file the guarded sweep already allows and the expired
  `.subagent` archives of other PRs (also skipped when any intent was refused);
- the PR's `.subagent/<repo>_pr<N>_*` review artifacts and `.subagent/flow_<slug>_state.json`, archived into
  `.subagent/<repo>_pr<N>_archive/`.

It never removes a file a live or parked flow or a held run lock references, a file modified within
`--todo-recent-hours` (default 24), a file of an issue that is still open, audit reports and baselines, the backup
directories (`stale-worktree-backups/`, `post-merge-backups/`) or `local-llm-eval_*` files. Copy its `TODO REMOVED`,
`TODO KEPT`, `SUBAGENT REMOVED`, `SUBAGENT KEPT` and `SWEEP:` lines (`SWEEP: skipped (--no-sweep)`,
`SWEEP: skipped (an intent was refused)` or `SWEEP: <n> file(s)`) into the post-merge report; a `could not remove` line
fails the run like a `REMAINING` ref.

- `PRUNED CLEAN` (exit 0): carry on.
- `CLEANUP DEFERRED` (exit 3): a flow is live, so the cleanup waits. Copy the line into the report and carry on with
  Step 5; the post-merge counts as complete, with the cleanup noted for later, unless Step 2 is postponed.
- `KEPT` (does not change the exit code): the card is open, so its worktrees and branches stay. Report it.
- `BACKUP FAILED` or `FETCH FAILED` (exit 1): nothing of that intent, or nothing at all, was deleted. Report the cause
  and run it again.
- `REFUSED` / `REMAINING` (exit 1; every non-zero code but 3): a branch of a merged intent remains. The post-merge is
  **not complete**: never report it complete. Report each `REFUSED` reason and `REMAINING` ref, resolve the cause (wait
  for the live run, resume the parked flow, or have the maintainer close the open PR) and re-run the script until it
  exits 0.

#### 4b. Delete stale plans and stale worktrees (maintainer, 2026-11-23)

After every merge, leftovers of other flows are deleted as well, by the script only:

```bash
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only
```

It removes a worktree with its local branches, and the branches on origin, when all of these hold: the card is closed
(or a finished pull request names no card), no pull request of it is open, no live process, held run lock or parked
checkpoint uses it, and it has no uncommitted files. It prints the reason for what it keeps. A plain leftover directory
is deleted only when it holds nothing but caches and records. A stale plan or worktree of an **open** card is not
deleted any more: the card resumes on it ([never re-cut](../../holon-flow.md#never-re-cut-amend-the-intent)).

#### 4c. Report

List in the post-merge report what was deleted, where the backups are, what was kept and why, and every
`CLEANUP DEFERRED` line.

---

### Step 5: Update GitHub Project #2

After Step 3 verifies every acceptance criterion on the linked GitHub Issue:

1. **If ALL acceptance criteria are `- [x]` and the issue is `CLOSED`**:
   - Update the card on GitHub Project #2 (`Holon Ecosystem`, `PVT_kwDOD5xIM84Bvutc`) via `gh project item-edit` /
     `gh api graphql`: set `Status = Done` and clear `Host` and `Lease Until` (`""`).
2. **If ANY acceptance criterion remains `- [ ]` (issue open / reopened)**:
   - DO NOT move the card to `Done`. Set Project #2 `Status = In progress` when the next slice is drafted or launching,
     else `Ready` (clearing `Host` and `Lease Until`), and put the card at the TOP of that column (maintainer,
     2026-12-17) so the next free slot takes it ahead of everything else; queue follow-up PR slices for the remaining
     unchecked criteria. For a parent card: `In progress` while a child is open, else the TOP of `Ready` while
     acceptance criteria remain undelivered, `Done` only when every one is ticked and the parent is closed. Drift check:
     `check_board_invariants.py` (`partial-merge-unmet-acceptance`).
3. **Pick Up Next Work from `Ready`**:
   - Inspect the top of the `Ready` column on Project #2 (`Priority=P0` first, highest `Predicted EV`, disjoint `Scope`)
     and pick up the next claimable card for backfill. To re-rank the queue first, run the
     [`prioritise-issues`](../prioritise_issues/SKILL.md) skill (dry-run by default; `--apply` writes Priority and card
     order).

---

### Step 6: Commit Harness State, Recommend & Backfill Next Task

1. Commit and push harness changes strictly through `harness_commit.py` by explicit path (never `git add .`,
   `git add -A`, or manual `git add`/`git commit`; `harness_commit.py` takes `harness_lock`, enforces an empty index,
   runs Prettier, validates staged blobs, commits, and pushes):
   ```bash
   uv run python .agents/scripts/harness_commit.py "docs(post-merge): complete <repo>#<N> following PR #<N> merge" <each harness file edited this run>
   ```
2. Settle the batch-readiness rows the combined checks appended to the main checkout's ledger
   (holon-agentic-coder-ref-metadata#403). This now runs automatically at the end of every real (non-dry)
   `post_merge_prune.py` run, which prints its output line (the PR URL, or "clean: nothing to commit"); a failure prints
   `BATCH-READINESS ROWS NOT SETTLED` and does not undo the prune. Run it by hand only as a fallback when that line is
   absent or reports a failure:
   ```bash
   uv run python .agents/scripts/batch_readiness_commit.py
   ```
   It lands the appended rows through a worktree off `origin/main` committed with `harness_commit.py`, pushes, opens a
   PR (never merged by the agent) and then restores the checkout's file, so no run leaves the checkout dirty. A ledger
   edit that is not a pure append is refused and left alone.
3. Derive next and resume recommendations from live PR, checkpoint, and container state (never from stale issue comments
   or state files alone):

   ```bash
   uv run python .agents/skills/post_pr_merge/scripts/post_merge_next.py
   ```

   An issue whose PR is already merged is never recommended, and each recommendation states the evidence line it rests
   on. Also review the `Ready` column of Project #2.

   The script also reads the slot keeper's launch log, `.subagent/launch-log.jsonl` (runtime state, git-ignored), which
   holds one append-only entry per pick: `issue`, `intent_path`, `decision` (`launched`, `refused` or `waiting`),
   `blocker` and a clock-read UTC `timestamp`. An issue whose latest entry is `launched` and whose intent is still
   running is skipped (listed as `SKIPPED (launched)`), and a recommendation shows the last `refused` blocker as
   `last refusal`. The per-pass `todo/slot-keeper.log` line stays as it was (hac#1222).

4. **Backfill free slots**: first list parked flows (issues commented `parked <date>`) whose blocker was this PR or
   whose files this PR released, and recommend resuming them from checkpoint (`--checkpoint`) before any new issue
   (maintainer, 2026-11-26). Then count currently active background `holon-flow` subagents that are executing, reviewing
   or calibrating (parked or blocked flows do not count) against the slot cap. Within
   [the In progress limit](../../coordination.md#finish-started-work-before-starting-more), pick up the next card in the
   pick order (honouring `blocked_by`, solo-sweep rules, and pairwise-disjoint touch sets with active flows; at most one
   issue touching a shared hotspot such as `flow.py` or `cli.py` per target) and launch it in the background via the
   `holon-flow` skill.
5. Provide the user with a concise summary of the post-merge actions completed, note any newly launched backfill flow
   (or why none could start), and recommend the next top-priority issues.

---

### Step 7: Self-Improvement Audit Check

Count the pull requests merged into `main` of `holon-agentic-coder` and `holon-coherence` since the newest completed
entry in `docs/self-improvement-audits.md` (the first entry under `## Entries`):

```bash
uv run python .agents/scripts/check_audit_log.py --check-due
```

1. Count the merges with `mergedAt` after that entry's timestamp, across both repositories. If the log has no entry,
   count all merges of the last 7 days.
2. In the final report, state either "self-improvement audit due (N merges since the last audit)" when N is 5 or more,
   or "N of 5 merges since the last audit".
3. This skill does not run the audit. The receiving agent launches it per
   [`.agents/self-improvement-audit.md`](../../self-improvement-audit.md).
