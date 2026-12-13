---
name: pr-review-loop
description:
  Automates the iterative PR review and resolution process by running `pr-reviewer` and `pr-review-resolver` in fresh
  subagent contexts until the PR is approved, the maximum iteration cap (default 25) is reached, or a divergence report
  is due. Activate this skill whenever the user asks to run an autonomous review loop, auto-fix PR issues continuously,
  or execute `/pr-review-loop`.
---

# Autonomous PR Review & Resolve Loop Skill

This skill orchestrates an autonomous feedback loop that continuously reviews a Pull Request and resolves flagged
issues. To ensure clean context and prevent prompt degradation across multiple iterations, **each review step and
resolution step is executed in a dedicated, fresh subagent**.

---

## 📐 Architecture & Principles

1. **Context Isolation**: Each review pass and resolution pass runs in a newly spawned subagent with fresh context.
2. **Termination Safety & Consensus Integrity**: The loop terminates when the 3-agent ensemble consensus review returns
   **`APPROVED`** (zero Critical, zero Important, and zero **open actionable Nit** findings remain -- see the Nit policy
   below) AND all CI checks pass cleanly, or when the **max iteration cap** (default: `25`, configurable) is reached.
   **If the consensus agent reviewers flag any Critical, Important or open actionable Nit issues, the review results
   MUST NOT be posted to the PR on GitHub.** The loop must resolve the issues, push the fixes, and run the review again.
   Review results are **strictly posted to GitHub only when there is nothing left to action** (or when the max iteration
   cap is reached), and **MUST be posted strictly once** using exclusively `gh pr review` (`--approve`, `--comment`, or
   `--request-changes`); never call `gh pr comment` to post or dual-post a review. The divergence report of
   [principle 12](#12-convergence-rules-bean-0170) also ends the loop, and posts nothing to GitHub.
   - **Nit policy (Nits are actioned, not waved through)**: every Nit / Optional 🟢 finding is adjudicated by the
     resolver exactly like a Critical or Important one and ends in one of two dispositions: `applied` (fixed and pushed)
     or `rejected` (with a one-line reason: not diff-grounded, inaccurate, out of scope, or conflicts with a
     higher-severity finding). A Nit with neither disposition is an **open actionable Nit** and blocks approval.
     Rejected Nits are recorded in the resolver report and in `residual_risks`, and are handed to the next iteration's
     reviewers as **already adjudicated** so they are not re-raised. If the same Nit-only set survives 3 consecutive
     iterations with no diff change, the loop adjudicates it `rejected: no-convergence` and proceeds rather than
     spinning (Nits never justify burning the iteration cap).
   - **Never write "dispositioned" for "I stopped".** `applied` and `rejected` are the only dispositions, and each must
     exist in the coordination ledger (`residual_risks`) with the commit that applied it or the reason for rejection
     **before** any text describing it is posted to GitHub. Before asserting that a state lives in a file, read the file
     and confirm it; a review comment claiming a record exists is as much a claim about the code as a bug report is.
   - **The cap is the operator's cost governor, not a definition of done.** The default is 25. An agent may run fewer
     iterations because the loop converged, but MUST NOT silently choose a lower cap to justify stopping while findings
     are open. Runtime cost (a local model, serialised reviewers, wall-clock per iteration) is reported to the operator
     as economics and left to them; it is not silently converted into a smaller cap and then cited as the reason for
     stopping.
   - **Convergence is a fixed point at one head, not a vote count.** Any push invalidates every vote taken at an earlier
     head: votes are cast against the head under review, so after a fix the ensemble re-reviews the new head until a
     pass produces no new actionable finding. A loop that ends with "no head ever held three clean votes" has not
     converged, and must say so plainly rather than reporting an aggregate verdict across mismatched heads.
   - **Exception: a merge of the target branch that leaves the PR's own diff unchanged keeps the votes** (maintainer,
     2026-11-23; Bean 0372). When the only push since the votes is a merge of `origin/<target>` whose conflicts, if any,
     were ledger/KB files under `holon-knowledge/` resolved mechanically, and `git diff` from the merge-base with the
     target to the head (excluding `holon-knowledge/**` and calibration reports) is identical before and after, do not
     re-review. Wait for every CI check on the new head instead; re-review only if CI fails there or the PR's own diff
     changed (a hand-resolved code conflict, a resolver or agent code push).
3. **Deterministic Convergence (Never Pause)**: The loop has **no pause state and never asks for guidance mid-flight**.
   The only exits are a clean consensus approval posted to the PR, the **max iteration cap** with a final review posted,
   or the **divergence report** of [principle 12](#12-convergence-rules-bean-0170) (diff size and Nit count both rising
   for three ensembles running), which is a terminal report to the maintainer, not a pause awaiting a reply. If the
   exact same issue is flagged across 3 consecutive iterations with no diff change, or if reviewers oscillate between
   conflicting recommendations, the loop climbs the **Convergence Escalation Ladder** in
   [Phase B](#phase-b-evaluate-exit-conditions--post-final-review) instead of stopping: re-sync, re-adjudicate the
   finding against primary sources, apply the union of the competing recommendations, rule false findings out in writing
   in `.subagent/<repo>_pr<N>_coordination.json`, or defer an out-of-scope finding to a new bean. Iterations are spent
   resolving, not waiting.
   - **CI is a gate, not a waiting room**: wait for CI only when no Critical, Important or Nit finding is outstanding,
     which means the dry run is clean at the current head and the next step is the ensemble or posting. While any
     finding is open, never wait for CI:
     - Start the dry-run review as soon as a push lands, without waiting for CI.
     - Hand any finding to the resolver straight away.
     - Let the resolver push without waiting for the previous head's CI.

     That CI run is about to be superseded, so waiting on it only burns wall-clock time. A CI watcher may run in the
     background throughout. Its result is consulted only at the ensemble and posting gate (Phase B), and only for the
     head under review.

   - **Waiting uses the shared primitives, never a hand-written loop** (Bean 0182, rules in
     [`.agents/watcher/README.md`](../../watcher/README.md)). The CI watcher is
     `uv run python .agents/scripts/wait_for.py ci <owner/repo> <N> --sha <head>`, started in the background with the
     session's background or monitor tooling: exit 0 green, 1 failed, 2 timeout, 3 head superseded (discard the result
     and retarget), 4 `gh` error (retry; never a verdict). When the event watcher is running, tailing
     `.subagent/events.jsonl` for this repo and PR (`ci_passed` / `ci_failed` / `head_moved` at the current head) is
     equivalent and costs nothing while idle. Never type a `while` / `sleep` polling loop into a shell, and never spend
     a subagent on waiting.
4. **Drift Self-Healing (Out-Of-Sync State Is Work, Not A Blocker)**: Divergence between what the loop expects and what
   the repository and PR actually contain -- a new commit pushed by someone else, a parallel agent session editing the
   same worktree, an unexpectedly dirty tree, a stale cached diff, a rejected push, CI that moved from `pending` to
   `failure` -- is always reconciled and then worked, never reported as a blocker and never turned into a stop. The
   reconciliation procedure is [Phase A0.5](#phase-a05-re-sync--consolidate-drifted-state-every-iteration), run before
   every review pass. Consolidating another author's verified in-flight edits (committing them on top, with attribution)
   is the default; discarding them is not.
5. **Remote Sync**: After each resolution pass, changes are committed and pushed to the remote feature branch so GitHub
   PR diffs update dynamically for subsequent review passes. Drift is integrated with `git pull --rebase`, never with a
   force-push.
6. **Existing Comment Audit & Resolution**: In addition to new code review passes, inspect pre-existing review comments
   posted on the GitHub PR. Evaluate each comment for diff grounding, technical accuracy, actionability, and scope. If
   verified to be true, apply the resolution, commit, and push the fix.
7. **Temporary Artifacts Are Namespaced By Repository AND Pull Request**: `.subagent/` is shared by every session and
   every Pull Request worked in the same checkout, so an unscoped filename is a collision waiting to happen -- one
   already happened on PR #47, where a parallel session's `consensus_review_iter_1_<sha>.md` landed on the same path as
   this loop's report of that name, and the earlier `dry_run_review_iter_1_<sha>.md` had to be archived by hand as
   `prior_antigravity_dry_run_iter_1_<sha>.md` before the loop could write its own (bean 0057). **Every** file any pass
   of this loop creates, including anything a subagent invents for itself, MUST live under `.subagent/` and match the
   pattern below -- or, for an artifact class the table enumerates, that row's name:

   ```text
   .subagent/<repo>_pr<N>_<purpose>_iter_<iteration>_{short_git_commit}.<ext>
   ```

   where `<repo>` is the repository name (`holon-agentic-coder-ref-metadata`, `holon-agentic-coder`, `holon-coherence`),
   `<N>` is the bare PR number, and the `_iter_..._{sha}` tail is dropped only for per-PR singletons (caches, body,
   ledger, history). Never write to `scratch/`, the repository root, `todo/`, or any unscoped name.

   **Which `.subagent/` — the harness, always.** The artifacts directory is the `.subagent/` of the
   `holon-agentic-coder-ref-metadata` **harness** checkout: the repository holding the `.agents/` and `.beans/`
   directories and the copy of this skill being executed. It is **not** the `.subagent/` of the target-repository
   worktree the PR branch happens to be checked out in. The worktree is disposable — Bean 0061 renamed one mid-loop, and
   a merged PR's worktree is deleted — while the harness outlives every loop, so a handoff written into a worktree
   vanishes at the exact moment a successor needs it. Resolve the harness root once per session from the location of
   this skill file and write every artifact path under it; record the absolute path in `<repo>_pr<N>_state.json` as
   `artifacts_dir` so no later agent has to guess. When a prior pass left artifacts in some other `.subagent/` (a
   worktree, or this loop's own earlier location), read them, **copy** them forward into the harness directory — never
   move, never delete, never assume the source survives — and note the source path in the state file as `migrated_from`.

   | Artifact                                            | Name                                                                  |
   | --------------------------------------------------- | --------------------------------------------------------------------- |
   | Diff dump / PR metadata cache                       | `<repo>_pr<N>_diff.txt` / `<repo>_pr<N>_meta.json`                    |
   | Dry-run review report                               | `<repo>_pr<N>_dry_run_review_iter_<iteration>_{sha}.md`               |
   | Ensemble reviewer pass (k = 1..3)                   | `<repo>_pr<N>_ensemble_review_iter_<iteration>_reviewer_<k>_{sha}.md` |
   | Consensus report                                    | `<repo>_pr<N>_consensus_review_iter_<iteration>_{sha}.md`             |
   | Resolution report                                   | `<repo>_pr<N>_resolver_iter_<iteration>_{sha}.md`                     |
   | Sync / reconciliation log                           | `<repo>_pr<N>_sync_iter_<iteration>_{sha}.md`                         |
   | Foreign in-flight edit capture                      | `<repo>_pr<N>_concurrent_iter_<iteration>_{sha}.patch`                |
   | Review body to post                                 | `<repo>_pr<N>_review_body.md`                                         |
   | Regenerated PR title/body                           | `<repo>_pr<N>_pr_body.md`                                             |
   | Loop history                                        | `<repo>_pr<N>_loop_history.md`                                        |
   | Adjudication ledger                                 | `<repo>_pr<N>_coordination.json`                                      |
   | Resume state (canonical handoff)                    | `<repo>_pr<N>_state.json`                                             |
   | Posted review body, kept permanently                | `<repo>_pr<N>_posted_review.md`                                       |
   | Divergence report (principle 12, rule 5)            | `<repo>_pr<N>_convergence_report.md`                                  |
   | Anything else (commit message, gate logs, captures) | `<repo>_pr<N>_<purpose>_iter_<iteration>_{sha}.<ext>`                 |

   **Legacy fallback (a union, never an either/or):** read the namespaced path and, when the unscoped legacy names
   (`coordination.json`, `dry_run_review_iter_*.md`, `consensus_review_iter_*.md`, `pr<number>.diff`) are also on disk,
   read them too and **union** the two views. During the transition a loop already in flight keeps appending rulings to
   the legacy ledger while new passes write the namespaced one, so reading only one copy silently reopens adjudicated
   items. Write onward using the namespaced name. Before running any pass, read
   `.subagent/<repo>_pr<N>_coordination.json` **together with** any rulings still held by `.subagent/coordination.json`
   to fetch user-rejected recommendations and active constraints. **Nothing this loop writes is ever deleted.** At a
   terminal state the intermediates simply stay where they are; if the directory genuinely must be tidied, **move** this
   repo+PR's completed intermediates into `.subagent/<repo>_pr<N>_archive/` — move, never `rm`, never a wildcard, and
   never another repository's or another PR's files. Five files a successor cannot work without are permanent and are
   excluded from any tidy pass: `_state.json`, `_coordination.json`, `_loop_history.md`, the final consensus report, and
   `_posted_review.md` when a review was posted. The delete-on-completion rule this replaces cost PR #61 an entire
   re-derivation: the following session inherited two stub reports and rebuilt the review from the GitHub thread, which
   does not record the head a review was written against (Bean 0063). Regenerable caches are the one exception: Phase
   A0.5 discards and re-fetches stale `<repo>_pr<N>_diff.txt` / `<repo>_pr<N>_meta.json` dumps whenever the head moves,
   because a stale diff is worse than no diff — a cache is disposable precisely because re-fetching it is free.

8. **Human-Only PR Merging Boundary**: The loop's **GitHub-write** scope terminates upon posting the approved consensus
   review -- after that it makes no further `gh pr` call of any kind, and the only action it still takes is stage 5
   (Calibration), a local-git operation on the flow checkout that pushes nothing (see Phase B, Case 1). This boundary is
   absolute and is **not** relaxed by the never-pause policy. Agents and subagents **MUST NEVER execute `gh pr merge` on
   a PR that targets `main`, enable auto-merge, or add a PR to a merge queue**. Merging into `main` is exclusively the
   human maintainer's responsibility; a PR into any other branch follows the maintainer ruling in
   [pr-merging.md](../../pr-merging.md).
9. **Runtime Attrition Is Absorbed, Never Propagated**: A review, consensus or resolution pass can die for reasons that
   have nothing to do with the change under review -- a child wall-clock timeout, a model that spends its output budget
   on reasoning and returns no final message, a usage-limit kill (HTTP 429 naming its reset time), or a launch/transport
   error whose rejection tears down the enclosing orchestration. A pass death never ends the loop and never cancels the
   iteration. **A usage-limit kill that names its reset time is waited out, never terminal (maintainer rule,
   2026-11-11)**: the orchestrator records state (`_state.json`, with the dead pass's `done` / `remaining`), waits until
   about one minute after the named reset, then salvages the dead pass (capture any uncommitted resolver edits to a
   concurrent patch, verify them against the open findings, finish on top) and continues the loop automatically --
   without waiting for a human "continue". Every pass therefore MUST:
   - **ensure child write capability**: every review, consensus, and resolution child MUST possess file-writing tools
     (`write_to_file`, `replace_file_content`, or child equivalent) to write its report file directly to disk. A pass
     dispatched to a child that cannot write files (such as read-only `TypeName: "research"` or non-writing local
     agents) returns unauditable output: even if it outputs a trailer block in chat, **a verdict with no report file on
     disk is not a vote**. The finding it counted was never preserved, so no subsequent resolver can disposition it. Any
     verdict returned without an on-disk report artifact is recorded `DEAD` in `passes[]` of `_state.json`, excluded
     from the vote count, and re-cast on a write-capable child;
   - **probe admissible child agents and models upfront**: before the first child fanout, discover the valid child agent
     types and model identifiers supported by the harness instead of guessing and losing a dispatch. In runtimes where
     agent/model enumeration is not pre-configured, launching a dry probe with an intentionally invalid identifier (e.g.
     `TypeName: "__probe__"`) causes the harness to return the full list of valid agents and models in the error
     response without launching or consuming inference quota;
   - **write its report early** -- create the file as a stub and append after each finding, so an aborted or timed-out
     final message loses nothing;
   - **answer briefly** -- the final reply carries a two-sentence summary plus the machine-readable trailers, never the
     review itself;
   - **close every report with the trailer block** -- the last lines of the report are the trailer block defined in
     [`pr-reviewer` step 3.4](../pr_reviewer/SKILL.md#step-34-append-the-machine-readable-trailer-block) (`VERDICT`,
     `CI`, `REPORT`, `CRITICAL`, `IMPORTANT`, `NIT`, `FINDINGS`). Keep it current as findings are appended, because it
     is the only machine-detectable signal that a report is finished;
   - **review increments once a complete report exists** -- when a report from an earlier head of the **same loop** is
     on disk AND closes with that trailer block, review `git diff <prior-head>..HEAD` plus the touched files and
     re-verify only the findings still open; previously cleared items stay cleared unless the increment disturbs them. A
     report without the footer is a stub, and a stub is never a baseline: complete it with a full-file review. After the
     first complete ensemble, the ensemble itself is increment-scoped too
     ([principle 12](#12-convergence-rules-bean-0170));
   - **be salvaged on death** -- re-run the step in salvage mode: find the partial report, re-verify what it
     established, review only what is missing or moved, finish. Relaunch it **on its own**, never as a second child
     alongside a still-running sibling (principle 11). Reduce the thinking level or split the scope if the failure
     repeats. A step is recorded `FAILED` only after those retries, and even then the loop proceeds: a missing reviewer
     vote removes eligibility for an `APPROVED` verdict under the ensemble rule, it does not abort the run. Operators
     SHOULD set a wall-clock budget per step type in the launch parameters (defaults: sync and posting passes 10
     minutes, review and consensus passes 25 minutes; `HOLON_PR_LOOP_STEP_TIMEOUTS` is the agreed name for those
     overrides in the launcher -- nothing in this repository reads it, so the budget is advisory, not enforced). A
     checkpoint posted when a budget expires is **not** "asking for guidance": the pass states its partial result and
     keeps running, it never waits for a reply, and the two exits in Principle 3 stay the only stops.
10. **Every Pass Leaves a File the Next Agent Can Read Cold**: A review's durability is measured by what survives its
    own session, not by what the session remembered. **Both modes — dry-run AND real — therefore write two things, in
    this order, before any GitHub write: the pass report (Principle 9) and an update to the per-PR resume file
    `.subagent/<repo>_pr<N>_state.json`.** A pass that ends without updating that file has not finished, even if its
    report is complete. It is a per-PR singleton, the single source of truth for where this loop's work lives, and
    machine-readable so a successor resumes without reading prose first:

    ```json
    {
      "repo": "holon-agentic-coder",
      "pr": 61,
      "pr_url": "https://github.com/<org>/<repo>/pull/61",
      "head": "<sha>",
      "iteration": 12,
      "mode": "dry-run | real",
      "worktree": "/abs/path/to/the/branch/checkout",
      "artifacts_dir": "/abs/path/to/harness/.subagent",
      "migrated_from": null,
      "passes": [
        {
          "pass": "dry_run | ensemble_reviewer_1..3 | consensus | resolver | sync",
          "iteration": 12,
          "report": ".subagent/<repo>_pr<N>_dry_run_review_iter_12_<sha>.md",
          "status": "COMPLETE | STUB | DEAD",
          "verdict": "APPROVED | CHANGES_REQUESTED | COMMENT | UNKNOWN",
          "critical": 0,
          "important": 0,
          "nit": 0,
          "done": ["<item already established, do not redo>"],
          "remaining": ["<item never reached>"],
          "updated": "<iso8601>"
        }
      ],
      "ci": { "state": "PASS | FAIL | PENDING", "head": "<sha>", "checked_at": "<iso8601>" },
      "posting_gate": { "open": false, "reason": "<finding id, or 'clean'>" },
      "posted_review": {
        "exists": true,
        "kind": "APPROVE | COMMENT | REQUEST_CHANGES",
        "url": "<review permalink>",
        "submitted_at": "<iso8601>",
        "head": "<sha the review was written against>",
        "body_file": ".subagent/<repo>_pr<N>_posted_review.md"
      },
      "residual_risks": ["<open nit / deferred finding / out-of-scope item and where it was deferred to>"],
      "voted_head": "<sha of the last head a complete 3-reviewer ensemble voted on, or null before the first>",
      "deferral_bean": "<bean id collecting this loop's deferred Nits and mutants, or null>",
      "mutation_sweeps": [
        { "area": "<module or doc area>", "iteration": 3, "head": "<sha>", "mutants": 12, "survivors": 1 }
      ],
      "convergence": {
        "original": { "files": 16, "additions": 1192, "deletions": 204 },
        "ensembles": [{ "iteration": 4, "head": "<sha>", "files": 18, "additions": 1400, "deletions": 210, "nits": 4 }],
        "diverging": false
      },
      "post_merge": ["<step to run when pr_merged arrives, e.g. install-holon from main, clean-workspace, close bean>"],
      "next_action": "<one sentence: exactly what the next agent should do first>",
      "updated": "<iso8601>"
    }
    ```

    The rules that make it a handoff rather than a log:
    - **Write it before you can be killed.** Create the file at the start of a pass with your own entry at
      `status: "DEAD"`, then flip that entry to `COMPLETE` when you finish. A pass that dies mid-flight therefore leaves
      behind an entry naming what it had already established in `done` and what it never reached in `remaining`, which
      is what turns the next attempt into a salvage instead of a restart — the difference between a loop that recovers
      and one that stalls.
    - **Update it after posting.** A review that is posted but not recorded in `posted_review` is invisible to the next
      agent unless it re-fetches GitHub, and the PR thread does not say which head the review was written against.
      Record the `url`, `submitted_at`, the kind GitHub actually accepted (which may be `COMMENT` after the own-PR
      fallback) and the `head` SHA, and keep the submitted text permanently as
      `.subagent/<repo>_pr<N>_posted_review.md`.
    - **A cold start reads three files before any prose**: `_state.json` first — where the loop stands, what is already
      verified, what to do next; then `_coordination.json` for rulings that must not be re-litigated; then the newest
      report whose entry has `status: "COMPLETE"` as the baseline for an increment review under Principle 9. If
      `_state.json` is absent, say so and start fresh; if its `head` differs from the live PR head, run Phase A0.5
      before anything else.
    - **On-disk trailer block governs over child summary message**: If a child's final chat message contradicts its
      on-disk report trailer block (e.g. child message claims `important=1` while the on-disk report trailer reads
      `IMPORTANT: 0`), **the on-disk file is the canonical record of truth and governs the verdict**. Never silently
      reconcile either number to match the other. The divergence MUST be recorded in `<repo>_pr<N>_loop_history.md`
      (e.g.
      `[DISCREPANCY] Iteration <iter> reviewer <k>: message reported X but report trailer recorded Y; report trailer governs`).
    - **Never invent a parallel state file.** Exactly one resume file per repo+PR. A fourth or fifth log file means the
      next agent reads the wrong one.

11. **Local Runtime Has Its Own Operating Rules**: When the orchestrating agent's own model is served locally (`vmlx`,
    `ollama`, `lmstudio`, `mlx`, `llama.cpp`, a `localhost` / `127.0.0.1` model endpoint, or a child that died with
    reasoning output and no answer), read [LOCAL_RUNTIME.md](LOCAL_RUNTIME.md) and follow it for the whole loop. In one
    line each:
    - **Serial, not singular.** LLM-inference children dispatch one at a time on a shared local backend, because
      contention is an infrastructure failure that looks like a timeout. Three fresh contexts, three prompts, three
      blind votes still apply; nothing about termination, unanimity, report files or the ledger is relaxed.
    - **Compaction is expected and changes nothing about the cap.** The window (currently 262k) will compact during a
      real loop; state lives in `.subagent/` files, so the cap stays the operator's (default 25), the protocol is never
      shortened, and the loop is never stopped or paused to ask permission because the window filled.
    - **Timeouts are infrastructure, not verdicts.** Read the child's report file before deciding whether it voted;
      recover with a bounded finish-only resume; never run a replacement beside a live sibling.

12. **Convergence Rules (Bean 0170)**: The loop on holon-agentic-coder PR #97 ran 33 iterations without converging: the
    diff tripled under review (16 files, +1192/-204 to 33 files, +4015/-423), Critical findings stopped after iteration
    2 (only two Important ones followed), and Nit totals spiked from fresh mutation batches over code earlier rounds had
    added. These rules make the review surface shrink instead of grow. They narrow **where** findings may block; they
    never relax **how** a finding is handled — every finding the reviewers raise still reaches the resolver and ends
    `applied` or `rejected` with a reason, and "deferred" is a recorded rejection reason, never a silent skip.
    1. **Increment-scoped review after the first full ensemble.** The first complete 3-reviewer ensemble reviews the
       whole PR, and its head becomes `voted_head` in `_state.json`. Every later dry run and ensemble reviews
       `git diff <voted_head>..HEAD` (plus the files it touches), and still reports any **Critical or Important** defect
       anywhere in the PR. A **new Nit on code the increment did not change** does not block approval: the resolver
       dispositions it `rejected` with reason `deferred: unchanged code -> <bean id>`, appends it to `deferred_findings`
       in `<repo>_pr<N>_coordination.json` (finding id, file:line, text, iteration, head) and to `residual_risks`, and
       adds it to the loop's single follow-up bean (`deferral_bean`; created on the first deferral, next sequential id,
       listing every deferred item). A Nit inside the increment blocks exactly as before. Recording a deferral touches
       only the harness ledger and bean, never the PR branch, so it does not move the head or void the votes cast at it.
       `voted_head` moves forward each time a complete ensemble votes.
    2. **Bounded mutation work.** One systematic mutation sweep per area (module, script or doc set) is allowed, and it
       is recorded in `mutation_sweeps` in `_state.json` (area, iteration, head, mutants, survivors). Later rounds
       mutate only code the increment changed. A surviving mutant in unchanged, already-swept code is deferred like a
       Nit on unchanged code (rule 1: resolver disposition `rejected: deferred: unchanged code -> <bean id>`, recorded
       in the coordination ledger); a surviving mutant in the increment is a finding like any other.
    3. **Scope freeze.** Resolvers fix only the findings handed to them and add no unrelated tests, docs or behaviour. A
       test a fix needs is part of the fix; a test "while I am here" is not. The orchestrator adds no scope mid-loop (no
       CI-runtime fix, `main` sync or full sweep beyond rule 2) without the maintainer's say-so; real out-of-scope work
       goes to a new bean (Convergence Escalation Ladder rung 5).
    4. **Single source for behaviour docs.** When a resolver finds one behaviour described in several docs, it makes one
       authoritative section and turns the others into one-line references to it, instead of editing every copy.
    5. **Convergence report.** After every complete ensemble, append the PR's diff size
       (`gh pr view <N> --json files,additions,deletions`) and that ensemble's Nit count to `convergence.ensembles`;
       `convergence.original` is the size of the PR before the first resolver push. When **both** the diff size
       (additions + deletions) and the Nit count have risen at each of the last three ensembles, set
       `convergence.diverging: true`, post nothing to GitHub, write `.subagent/<repo>_pr<N>_convergence_report.md` (the
       table, the open findings, and the three options: **increment-only review**, **split the PR**, or **merge with
       deferrals**), report it to the maintainer, and stop iterating. Do not just keep iterating.
    6. **Integrity rules unchanged.** The Nit policy holds inside the increment; approval still needs three unanimous
       clean votes at one head with CI green at that head; any push still voids earlier votes; no approval is ever
       fabricated or aggregated across heads.
13. **Background Orchestrator Delegation (Bean 0212)**: When `/pr-review-loop <PR_URL_OR_NUMBER>` is invoked in the main
    interactive session, the main agent MUST NOT execute the loop inline. Running the multi-iteration loop directly in
    the main interactive thread hijacks the user's conversation across dozens of subagent wakeups. Instead, the main
    agent immediately delegates the entire loop lifecycle to a dedicated background **PR Review Loop Orchestrator**
    subagent via the matching recipe from
    [subagents.md Dispatch Recipes](../../subagents.md#dispatch-recipes-per-runtime) (in AGY: `invoke_subagent` with
    `TypeName: "self"`, `Model: "inherit"`, `Role: "#<N> - review loop orchestrator"`, named per
    [subagents.md, "Subagent names"](../../subagents.md#subagent-names)) and immediately returns control to the user
    (see [Step 0](#step-0-entrypoint-delegation--spawn-the-background-loop-orchestrator-subagent) and
    [`.agents/coordination.md`](../../coordination.md)).

---

## 🛠️ Step-by-Step Execution Guide

Follow these steps when executing the `pr-review-loop` skill:

### Step 0: Entrypoint Delegation — Spawn the Background Loop Orchestrator Subagent

Before executing any loop setup or iteration steps, evaluate the **Re-Entrancy Guard**:

- **Re-Entrancy Guard**: If the currently executing agent is _already_ the spawned `#<N> - review loop orchestrator`
  subagent (or a background flow orchestrator subagent executing Stage 4 of the Holon flow), **DO NOT spawn another
  nested loop orchestrator**. Proceed directly to [Step 1: Parse Parameters](#step-1-parse-parameters).
- **Main Interactive Agent Delegation**: When the user (or a parent interactive session) invokes
  `/pr-review-loop <PR_URL_OR_NUMBER>`, the main interactive agent **MUST NOT execute the loop inline**. Instead:
  1. Resolve `<repo>`, PR number `<N>`, the target worktree path, and `<max_iterations>` (default `25`).
  2. Immediately spawn a single background **PR Review Loop Orchestrator** subagent via the matching recipe from
     [subagents.md Dispatch Recipes](../../subagents.md#dispatch-recipes-per-runtime) for the orchestrating runtime and
     return control to the user in the same turn so the main agent remains responsive for concurrent work across other
     PRs or tasks. In Antigravity (AGY) the spawn is:

     ```json
     {
       "TypeName": "self",
       "Role": "#<N> - review loop orchestrator",
       "Model": "inherit",
       "Prompt": "You are the background PR Review Loop Orchestrator (`#<N> - review loop orchestrator`). Execute `.agents/skills/pr_review_loop/SKILL.md` for `<pr_url_or_number>` (worktree: `<worktree_path>`, max_iterations: `<max_iterations>`). Because you are already the spawned PR Review Loop Orchestrator subagent, pass the Step 0 re-entrancy guard and proceed directly to Step 1. Own the entire loop lifecycle (state tracking in `.subagent/`, Phase A dry-run review, Phase B 3-agent `pr-reviewer` ensemble consensus review, CI check verification, Phase C `pr-review-resolver` when `CHANGES_REQUESTED`, posting the final consensus review to GitHub upon `APPROVED`, and running Stage 5 `holon calibrate` for Holon flow PRs). Do NOT message the parent agent on intermediate iterations; call `send_message` to the parent agent ONLY ONCE upon terminal completion (`APPROVED` + calibrated) or an unresolvable terminal stop (`MAX_ITERATIONS_REACHED` / `DIVERGING`)."
     }
     ```

     In runtimes without a subagent tool (Codex, pi, any CLI-only agent), the equivalent is a background one-shot
     print-mode child per the [pi child sessions recipe](../../subagents.md#pi-child-sessions-and-other-cli-only-agents)
     carrying the same `Prompt` text (for pi:
     `timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<prompt>" </dev/null`,
     launched detached so the parent stays responsive); a background flow orchestrator executing Stage 4 already passes
     the re-entrancy guard and skips this spawn entirely.

  3. The spawned `#<N> - review loop orchestrator` subagent owns the entire loop lifecycle across all phases and
     iterations:
     - Maintaining `.subagent/<repo>_pr<N>_state.json`, `<repo>_pr<N>_coordination.json`, and
       `<repo>_pr<N>_loop_history.md` in the harness `.subagent/` directory.
     - Spawning the per-iteration dry-run reviewer and the 3 `pr-reviewer` ensemble subagents, and synthesising the
       consensus report.
     - Spawning the `pr-review-resolver` subagent when `CHANGES_REQUESTED` (or actionable Nits remain).
     - Verifying GitHub Actions CI checks via the shared wait primitive (`wait_for.py ci`).
     - Posting the final consensus review to GitHub upon unanimous 3/3 `APPROVED` at the current `HEAD` SHA with green
       CI.
     - Running Stage 5 (`holon calibrate <execution_branch>`) and fast-forwarding/merging the calibration commit into
       the PR branch when the PR was produced by the Holon flow.
     - Notifying the main interactive agent via `send_message` **only on terminal completion** (`APPROVED` + calibrated)
       or a terminal non-approval stop (`MAX_ITERATIONS_REACHED` or `DIVERGING`).

---

### Step 1: Parse Parameters

Determine the target Pull Request and iteration limit from the user's request:

- **`<pr_url_or_number>`**: GitHub PR URL or PR number (e.g.,
  `https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/25` or `25`).
- **`<max_iterations>`**: Maximum number of review-resolve cycles (precedence: CLI `--max-iterations <N>` > env var
  `HOLON_PR_LOOP_MAX_ITERATIONS` > default: `25`).

> [!TIP]  
> **CI Runner Job Timeouts**: In automated CI workflows (e.g., GitHub Actions), job timeout limits may be exceeded if
> running high-iteration cycles continuously. Operators should consider configuring `HOLON_PR_LOOP_MAX_ITERATIONS=5` or
> `10` in CI environments to prevent runner timeouts.

Verify GitHub CLI authentication before starting:

```bash
gh auth status
```

---

### Step 2: Main Loop Execution

Initialize iteration counter `iteration = 1`.

#### 🔁 Loop Body (While `iteration <= max_iterations`):

#### Phase A0: Audit & Resolve Pre-existing PR Comments (Iteration 1 Only)

Before launching the new dry-run code review pass on Iteration 1:

1. Check for pre-existing review comments on the target PR (`gh pr view <pr> --json reviews`).
2. If actionable review comments exist from human reviewers or previous review passes:
   - Spawn a resolver subagent using the matching recipe from
     [subagents.md Dispatch Recipes](../../subagents.md#dispatch-recipes-per-runtime) (in AGY via `invoke_subagent` with
     `TypeName: "self"`, or native child agent delegation) to execute `pr-review-resolver` on `<pr_url_or_number>`.
   - The resolver will critically evaluate each comment for diff grounding, technical accuracy, actionability, and
     scope.
   - If any comment is verified to be true and valid, apply the fix, commit
     (`fix: resolve verified pre-existing PR review comments`), and push (`git push origin <branch_name>`).

#### Phase A0.5: Re-Sync & Consolidate Drifted State (Every Iteration)

Run this reconciliation before **every** review pass. Its purpose is to make the loop's view of the branch identical to
reality, so reviewers never evaluate a diff that no longer exists. Nothing here may end the loop.

1. **Refresh remote truth**: `git fetch origin <branch_name>` and
   `gh pr view <pr_url_or_number> --json headRefOid,state,mergeable`. Compare the PR head, local `HEAD`, and
   `origin/<branch_name>`. If any of them moved, delete the cached dumps in **both** naming schemes -- namespaced
   (`<repo>_pr<N>_diff.txt`, `<repo>_pr<N>_meta.json`) and the legacy unscoped names the fallback in principle 7 still
   reads (`pr<number>.diff`, `pr<number>_meta.json`) -- and re-fetch, so the next review pass reads the current diff
   rather than a stale head under the other name.
2. **Consolidate another author's in-flight work**: run `git status --porcelain`. If tracked files hold edits the loop
   did not author (a human maintainer or a parallel agent session working the same branch):
   - Capture them first: `git diff > .subagent/<repo>_pr<N>_concurrent_iter_<iteration>_{short_git_commit}.patch`.
   - Re-verify each hunk against the PR diff, `.agents/rules.md`, `.beans/` ground truth and CI. Verified, in-scope,
     prettier-clean edits are **adopted**: commit them as their own `fix: consolidate concurrent review fixes ...`
     commit that names where the work came from and lists any dropped hunk with the reason (for example "re-wrapped by
     `prettier --check`, which CI enforces").
   - Only edits proven factually wrong or CI-breaking are reverted, and only after the patch file exists on disk, with
     the ruling recorded in `.subagent/<repo>_pr<N>_coordination.json` and in the following resolution commit.
   - Never `git stash`, `git reset --hard`, `git checkout --`, or `git clean` unverified work: in-flight work must stay
     recoverable, and another author's commits are never dropped to make a push easy.
3. **Integrate diverged pushes**: if `origin/<branch_name>` carries commits the loop lacks, run
   `git pull --rebase origin <branch_name>`, keep both intents when rebasing documentation, re-run Prettier on changed
   markdown files only (using the target repository's configuration or `--no-config`, never formatting repo-wide), and
   continue. A rejected push is a rebase, never a `--force`.
4. **Re-query volatile state and resolve target conflicts**: CI status, review threads, and PR `mergeable` are re-read
   for the current head; results captured for an older head are never reused.
   - **Target-Branch Conflict Resolution**: If `mergeable == "CONFLICTING"` or `mergeStateStatus == "DIRTY"` when
     querying `gh pr view <pr_url_or_number> --json mergeable,mergeStateStatus`:
     - The PR branch has encountered merge conflicts against the target base branch (`origin/main`).
     - Run `git fetch origin main` and `git merge origin/main`.
     - Resolve the conflicts immediately:
       - **Ledger-Only Conflicts**: If conflicts are strictly confined to ledgers (`holon-knowledge/ledger/*.jsonl`),
         follow the **Ledger-Only Conflict Resolution** procedure: keep main's rows unchanged in main's order and append
         only the branch's own rows by `created_at`, verify valid JSON syntax, and skip running test suites.
       - **Code/Doc Conflicts**: If conflicts involve non-ledger files, resolve them cleanly, format with Prettier, run
         tests (`uv run pytest`), and commit.
     - Push the resolved merge commit to `origin <branch_name>`.
     - Verify `gh pr view <pr_url_or_number> --json mergeable,mergeStateStatus` reports `mergeable: "MERGEABLE"` before
       proceeding to the reviewer passes.
5. **Log the reconciliation**: append a row to the loop history (drift detected, action taken, head after sync) so the
   final report shows exactly what was consolidated.

#### Phase A: Run Reviewer Subagent (Dry-Run Mode)

Execute the review pass in a clean, isolated subagent context.

##### 📋 Generic Subagent Contract (Any Coding Agent):

- **Role**: `#<N> - iter <iteration> dry-run reviewer`
- **Context Isolation**: Spin off a dedicated child context using your agent's native subagent tool, child task runner,
  or child process to keep parent context clean and prevent prompt degradation.
- **Capabilities**: Child agent MUST possess file-writing tools (`write_to_file`, `replace_file_content`, or child
  equivalent) to write its report file to disk. A pass dispatched to a child that cannot write files returns an
  unauditable verdict: even if it outputs a trailer block in chat, **a verdict with no report file on disk is not a
  vote**. The pass is recorded `DEAD` in `passes[]` of `_state.json`, excluded from the vote, and re-cast on a
  write-capable child. In AGY, always use `TypeName: "self"` (inherits write tools); never use read-only types such as
  `TypeName: "research"`.
- **Model**: Inherit the parent agent's model (`inherit`). If credit or quota runs out on it, step down the tier ladder:
  top $\rightarrow$ middle $\rightarrow$ lowest, each resolved for the runner at time of use per
  [model-tiers.md](../../model-tiers.md) (`lowest_model.py --tier`/`--ladder`; in AGY pass the `invoke_subagent` `Model`
  options as `--candidates`), and continue the loop from the current iteration without losing completed work.
- **Prompt Instructions**:
  > Load and execute the `pr-reviewer` skill for `<pr_url_or_number>` in **Dry-Run Mode (`--dry-run`)** with
  > **Single-Agent Mode** enabled.
  >
  > 1. Fetch PR metadata, diff, and existing PR review comments via `gh`.
  > 2. Evaluate code changes against `.agents/prompts/pr_review_prompt.md`.
  > 3. **Single-Agent Execution**: Do NOT spawn 3 independent subagents. Perform the PR review evaluation directly in
  >    this single agent pass to minimize token consumption.
  > 4. **Conditional CI Check**: Verify CI build status via `gh pr checks` **ONLY IF** zero Critical (🔴), Important
  >    (🟡) and Nit (🟢) findings are found in the code review. If any finding exists, do not check or wait for CI:
  >    report `CI: SKIPPED`, because a resolver will push and supersede this head. Do not wait more than about two
  >    minutes for pending checks. Report `CI: PENDING` honestly and let the orchestrator's CI watcher gate the
  >    ensemble.
  > 5. Do **NOT** post comments to GitHub (Dry-Run mode is ON).
  > 6. Save the detailed review findings and report to a markdown file:
  >    `.subagent/<repo>_pr<N>_dry_run_review_iter_<iteration>_{short_git_commit}.md` (creating the directory if needed)
  >    so the user can review the dry-run feedback. **A dry run keeps its files too** — then update the per-PR resume
  >    file `.subagent/<repo>_pr<N>_state.json` (Principle 10) with your entry: report path, `status`, verdict, finding
  >    counts, `done`, `remaining` and `next_action`. The only difference between dry-run and real is the GitHub write;
  >    the next agent resumes from precisely this report, so a dry run that leaves nothing behind gets re-run from zero.
  > 7. Return a concise report containing:
  >    - Overall Verdict (`APPROVED`, `CHANGES_REQUESTED`, or `COMMENT`).
  >    - Total number of Critical, Important, and Nit findings.
  >    - Path to the generated dry run review markdown file
  >      (`.subagent/<repo>_pr<N>_dry_run_review_iter_<iteration>_{short_git_commit}.md`).

##### 🚀 Antigravity (AGY) Invocation:

In the AGY runtime, call `invoke_subagent`:

```json
{
  "Subagents": [
    {
      "TypeName": "self",
      "Role": "#<N> - iter <iteration> dry-run reviewer",
      "Model": "inherit",
      "Prompt": "<Prompt Instructions from above>"
    }
  ]
}
```

_Note on AGY: Do not poll or sleep; AGY resumes execution automatically upon subagent completion._

Wait for the subagent to complete and inspect its report.

---

#### Phase B: Evaluate Exit Conditions & Post Final Review

1. **Approval / Clean Pass**:
   - The loop moves to consensus review **ONLY IF**:
     1. The dry-run reviewer subagent verdict is **`APPROVED`** (zero Critical 🔴 or Important 🟡 issues remain, **and
        every Nit / Optional 🟢 finding is dispositioned `applied` or `rejected`** -- no open actionable Nits).
     2. **ALL GitHub Actions CI checks (`gh pr checks <pr>`) pass cleanly** with no failing jobs, for the **same head**
        the dry run approved. This is the only point in the loop that waits for CI (principle 3, "CI is a gate, not a
        waiting room"). If CI is still running, wait for the background `wait_for.py ci <owner/repo> <N> --sha <head>`
        (or the watcher's `ci_passed` / `ci_failed` event for that head) here; exit 3 or a `head_moved` event means the
        head was superseded, so return to Phase A0.5. If a check fails, treat the failure as a finding for the resolver:
        a genuine failure, or a flake recorded with evidence in the coordination ledger and re-run. Do not start the
        ensemble early.
   - **Execute 3-Agent Ensemble Consensus Review**: Spin off a consensus review in an isolated child context with
     **Ensemble Consensus Mode** enabled. Dispatch the three reviewer passes **concurrently on a hosted model runtime,
     or strictly one-at-a-time on a local model runtime** (principle 11); independence, fresh context and blind voting
     are identical in both modes:
     - **Generic Subagent Contract (Any Coding Agent)**:
       - **Role**: `#<N> - iter <iteration> ensemble reviewer <k>`
       - **Capabilities**: All 3 ensemble reviewer children and the consensus synthesizer child MUST possess
         file-writing tools (`write_to_file`, `replace_file_content`, or child equivalent). In AGY, use
         `TypeName: "self"`. Any pass that returns a verdict without writing its report artifact to disk is recorded
         `DEAD` and re-cast.
       - **Model**: Inherit parent model (`inherit`).
       - **Prompt Instructions**:
         > Load and execute the `pr-reviewer` skill for `<pr_url_or_number>` using the **3-Agent Ensemble Consensus
         > Model**. Spawn 3 independent subagents, merge their consensus findings into a consolidated report, and
         > evaluate issue counts.
         >
         > **Review scope** ([principle 12](#12-convergence-rules-bean-0170)): when `_state.json` records a
         > `voted_head`, run in **Increment-Scoped Mode** (`pr-reviewer` Step 2a): reviewers review
         > `git diff <voted_head>..HEAD`, report Critical and Important defects anywhere in the PR, raise Nits and
         > mutants only on lines the increment changed, and consult `mutation_sweeps` before mutating. With no
         > `voted_head`, review the whole PR. Read `deferred_findings` from the coordination ledger and do not re-raise
         > them.
         >
         > **Posting Gate (Strict Single-Posting Invariant)**:
         >
         > - The consensus review report **MUST be posted strictly once to GitHub** using exclusively `gh pr review`
         >   (`--approve`, `--comment`, or `--request-changes`). **NEVER** run `gh pr comment` to post or dual-post the
         >   review body.
         > - If ANY Critical (🔴), Important (🟡) or open actionable Nit (🟢) findings are flagged by the consensus
         >   reviewers:
         >   - **DO NOT POST TO GITHUB**. Skip executing `gh pr review`.
         >   - Save the consolidated findings report locally to
         >     `.subagent/<repo>_pr<N>_consensus_review_iter_<iteration>_{short_git_commit}.md`.
         > - If and ONLY IF zero Critical (🔴), zero Important (🟡) and zero open actionable Nit (🟢) findings remain
         >   (previously `rejected` Nits may be listed as residual) AND all GitHub Actions CI checks pass cleanly:
         >   - Write the review body to `.subagent/<repo>_pr<N>_review_body.md`: the canonical consensus comment (step
         >     3a of [`pr_review_prompt.md`](../../prompts/pr_review_prompt.md)), built from the ensemble reviewer
         >     reports.
         >   - Post the official review **strictly once** to GitHub via
         >     `gh pr review <pr_url_or_number> --approve -F .subagent/<repo>_pr<N>_review_body.md`. If `--approve`
         >     fails with HTTP 422 (`Can not approve your own pull request` because the PR author is the authenticated
         >     user), fall back **once** to
         >     `gh pr review <pr_url_or_number> --comment -F .subagent/<repo>_pr<N>_review_body.md`, and never call
         >     `gh pr comment`.
         >   - **Then keep the receipt.** Copy the submitted text verbatim to `.subagent/<repo>_pr<N>_posted_review.md`
         >     and record it in `.subagent/<repo>_pr<N>_state.json` under `posted_review`: the review `url`,
         >     `submitted_at`, the kind GitHub accepted, and the head SHA the review was written against. **Do NOT
         >     delete `_review_body.md`.** A posted review that leaves no local record forces the next session to
         >     reconstruct the verdict from the GitHub thread, which cannot say what it was reviewed against.
     - **Antigravity (AGY) Invocation**:
       ```json
       {
         "Subagents": [
           {
             "TypeName": "self",
             "Role": "#<N> - iter <iteration> ensemble reviewer <k>",
             "Model": "inherit",
             "Prompt": "<Prompt Instructions from above>"
           }
         ]
       }
       ```
   - **Evaluate Consensus Review Verdict & Exit Conditions**:
     - **Case 1: Clean Consensus Pass (0 Critical, 0 Important, 0 open actionable Nits remaining)**:
       - The PR has received unanimous ensemble consensus approval with zero blocking, important or open Nit issues left
         to action.
       - **Pre-Posting & Pre-Calibration Conflict Resolution Gate (Mandatory)**: Before posting the official approved
         review to GitHub and before running Stage 5 calibration, the orchestrator MUST verify
         `gh pr view <pr> --json mergeable,mergeStateStatus`. If `mergeable == "CONFLICTING"` or
         `mergeStateStatus == "DIRTY"`, the PR branch has encountered merge conflicts against the target base branch
         (`origin/main`). The orchestrator MUST:
         1. Run `git fetch origin main` and `git merge origin/main`.
         2. Resolve the conflicts immediately:
            - **Ledger-Only Conflicts**: If conflicts are strictly confined to ledgers
              (`holon-knowledge/ledger/*.jsonl`), follow the **Ledger-Only Conflict Resolution** procedure: keep main's
              rows unchanged in main's order and append only the branch's own rows by `created_at`, verify valid JSON
              syntax, and skip running test suites.
            - **Code/Doc Conflicts**: If conflicts involve non-ledger files, resolve them cleanly, format with Prettier,
              run tests (`uv run pytest`), and commit.
         3. Push the resolved merge commit to `origin <branch_name>`.
         4. Confirm `gh pr view <pr> --json mergeable,mergeStateStatus` returns `mergeable: "MERGEABLE"`.
       - Official review has been posted to GitHub.
       - **STOP THE LOOP.**
       - **Run stage 5 (Calibration) yourself before any merge is requested, not after**: when the change reached the PR
         through the Holon flow, calibration is this loop's own job, not the maintainer's -- run
         `holon calibrate <execution_branch>`, see [pr-merging.md](../../pr-merging.md). Create and push the dedicated
         `/calibrated` branch (`I-.../P-.../E-.../calibrated`), and **include the calibration report in the PR** by
         fast-forwarding/merging the calibration commit into the PR head execution branch (`.../_`) and pushing to
         `origin`. This ensures the calibration report is recorded on the provenance `/calibrated` branch, appears in
         the PR diff, and is preserved on `main` when merged. A PR approved here is "calibrated, ready to merge", never
         "ready to merge" while stage 5 is still outstanding, because merging consumes the `E-...` branch calibration
         reads.
       - **NEVER merge a PR that targets `main` autonomously**: Agents MUST NOT run `gh pr merge` on it, add it to the
         merge queue, or enable auto-merge. That merge is reserved for the human maintainer (PRs into other branches:
         see the maintainer ruling in [pr-merging.md](../../pr-merging.md)).
       - **Notify the user** that the PR is approved, in the same words [pr-merging.md](../../pr-merging.md) prescribes:
         > ✅ **PR #N is approved.** The 3-agent ensemble consensus review has been posted to GitHub and Stage 5
         > calibration has been completed and included in the PR. Please review and merge it manually at `<pr_url>` when
         > you are ready; merging before stage 5 (`holon calibrate`) has run destroys the `E-...` branch that
         > calibration reads.
       - Branch and worktree cleanup must only be performed after the human confirms the merge has completed, or when
         the user explicitly requests cleanup. Record the PR's post-merge steps (install from `main` when the PR changed
         `holon` or `holon-coherence`, the `clean-workspace` skill, closing the bean) in `post_merge` in `_state.json`.
         A `pr_merged` event from the watcher, or exit 0 of
         `uv run python .agents/scripts/wait_for.py merged <owner/repo> <N>`, is that confirmation; it runs exactly the
         recorded steps under the existing cleanup protections and nothing else (rules table in
         [`.agents/watcher/README.md`](../../watcher/README.md)).
     - **Case 2: Critical, Important or Open Actionable Nit Issues Flagged by Consensus Reviewers**:
       - **DO NOT POST TO GITHUB**. Ensure no intermediate review comment was posted to the GitHub PR thread.
       - If `iteration >= max_iterations`:
         - Spawn a final `pr_reviewer` subagent to post the final review comment **strictly once** (never via
           `gh pr comment`) detailing remaining issues to the GitHub PR via `gh pr review --request-changes` (falling
           back once to `gh pr review --comment` on HTTP 422 own-PR error), in the changes-requested form of the
           canonical consensus comment (step 3a of [`pr_review_prompt.md`](../../prompts/pr_review_prompt.md)): every
           unresolved finding with its id and recommendation.
         - **STOP THE LOOP**.
         - Output warning:
           `Reached maximum iteration cap (<max_iterations>). Posted final review comment to GitHub. Stopping loop.`
       - Otherwise:
         - **DO NOT STOP THE LOOP**.
         - **Proceed immediately to Phase C (Resolver Subagent)** with the consensus findings report from
           `.subagent/<repo>_pr<N>_consensus_review_iter_<iteration>_{short_git_commit}.md`. The resolver subagent MUST
           resolve all flagged Critical, Important and Nit issues (each Nit `applied` or `rejected` with a reason),
           commit the fixes, push to the remote feature branch, and re-run the review in the next iteration.

2. **Convergence Escalation Ladder (Never Pause)**:
   - Inspect this repo+PR's prior reports -- dry-run, consensus, the individual ensemble passes and the resolution
     passes (`.subagent/*_pr<N>_dry_run_review_iter_*.md`, `.subagent/*_pr<N>_consensus_review_iter_*.md`,
     `.subagent/*_pr<N>_ensemble_review_iter_*_reviewer_*.md`, `.subagent/*_pr<N>_resolver_iter_*.md`, plus any unscoped
     legacy counterparts) -- because "the same issue across 3 consecutive iterations" and "reviewers oscillate" are only
     visible once the per-reviewer and per-resolver passes are in the set.
   - If the exact same issue is flagged across 3 consecutive iterations with no diff change, or if reviewers oscillate
     between conflicting recommendations: **do not post to GitHub, do not stop, do not wait for input.** Climb the
     ladder inside the same iteration and keep counting:
     1. **Re-sync** (Phase A0.5) and re-review the refreshed diff. Adopting a concurrent commit or rebasing a moved head
        silently clears a surprising share of "stuck" findings, because reviewers were reading a diff that no longer
        exists.
     2. **Re-adjudicate against primary sources.** Read the file, run the command, open the bean, check the YAML schema,
        or read the CI log instead of trusting any reviewer's recollection. A finding that cites a claim must be checked
        against that claim's source of truth (e.g. `grep '^status:' .beans/*-0039--*.md`).
     3. **Apply the union of recommendations.** When reviewers prescribe different fixes for the same defect, implement
        the most conservative superset that satisfies all of them simultaneously; for prose, choose the wording that is
        true under every reading.
     4. **Rule false findings out in writing.** Append each disproved, out-of-scope, or rule-conflicting finding to
        `rejected_suggestions` in `.subagent/<repo>_pr<N>_coordination.json` with evidence and the ruling. Reviewer and
        resolver passes read that ledger (step 3e of `pr-review-resolver`), which is the mechanism that actually stops
        re-flagging -- a pause never did.
     5. **Re-scope oversized findings.** When a finding is real but bigger than this PR (cross-repository bug, missing
        migration, product decision), open a new sequentially numbered bean, mark the finding `deferred -> <bean id>` in
        the coordination ledger, and continue reviewing the reduced scope.
   - Every rung is executed and pushed by the loop itself. If the ladder is exhausted for a finding, keep iterating to
     the cap and surface it there: the iteration cap is the only place an unresolved finding may end the loop.

3. **Max Iterations Cap**:
   - The cap counts **iterations**, not elapsed time, context compactions, or reviewer attrition. Reaching a large
     iteration number is a legitimate cost of doing the work; compaction is not progress toward the cap, and a reviewer
     that timed out is not an iteration spent. Never lower the cap, and never report a self-imposed limit as though it
     were the configured one (see
     [LOCAL_RUNTIME.md §3](LOCAL_RUNTIME.md#3-compaction-is-expected-the-cap-is-not-your-lever)).
   - If `iteration >= max_iterations` and unresolved Critical or Important issues remain after Phase C:
     - Post a single final review comment to the GitHub PR **strictly once** via `gh pr review --request-changes`
       (falling back once to `gh pr review --comment` on HTTP 422 own-PR error; never use `gh pr comment`) listing every
       remaining finding with its id and recommendation, in the changes-requested form of the canonical consensus
       comment (step 3a of [`pr_review_prompt.md`](../../prompts/pr_review_prompt.md)).
     - **STOP THE LOOP**.
     - Output a warning:
       `Reached maximum iteration cap (<max_iterations>). Posted final review comment to GitHub. Stopping loop.`

---

#### Phase C: Run Resolver Subagent

If changes were requested or actionable issues exist (any Critical 🔴 or Important 🟡 findings, or any open Nit 🟢
finding -- Nits are always sent to the resolver):

Execute the resolution pass in a clean, isolated subagent context.

##### 📋 Generic Subagent Contract (Any Coding Agent):

- **Role**: `#<N> - iter <iteration> resolver`
- **Context Isolation**: Spin off a dedicated child context using your agent's native subagent tool, child task runner,
  or child process to keep parent context clean and apply code fixes safely.
- **Capabilities**: Child agent MUST possess file-writing and command execution tools (`write_to_file`,
  `replace_file_content`, `run_command`, or child equivalent). In AGY, always use `TypeName: "self"`.
- **Model**: Inherit the parent agent's model (`inherit`). If credit or quota runs out on it, step down the tier ladder:
  top $\rightarrow$ middle $\rightarrow$ lowest, each resolved for the runner at time of use per
  [model-tiers.md](../../model-tiers.md) (`lowest_model.py --tier`/`--ladder`; in AGY pass the `invoke_subagent` `Model`
  options as `--candidates`), and continue the loop from the current iteration without losing completed work.
- **Target Worktree**: Locate the target repository worktree under `apps/holon-agentic-coder/{branch}`,
  `apps/holon-coherence/{branch}`, or repository root.
- **Prompt Instructions**:
  > Load and execute the `pr-review-resolver` skill for `<pr_url_or_number>`.
  >
  > 1. Fetch PR diff and existing review comments / dry-run review findings report via `gh` or `.subagent/`.
  > 2. Critically evaluate each comment/finding across **all severity levels (Critical 🔴, Important 🟡, and
  >    Nit/Optional 🟢)** for diff grounding, technical accuracy, actionability, and scope relevance.
  > 3. Apply changes to resolve **all Critical (🔴) and Important (🟡) issues**, and **action every Nit/Optional (🟢)**
  >    finding: each Nit is either `applied` or `rejected` with a one-line reason. Silently skipping a Nit is not
  >    allowed. A Nit or surviving mutant on code outside the increment since `voted_head` (principle 12, rules 1-2) is
  >    dispositioned `rejected` with reason `deferred: unchanged code -> <bean id>`, appended to `deferred_findings` in
  >    `.subagent/<repo>_pr<N>_coordination.json` and to `residual_risks`, and listed in the loop's follow-up bean
  >    (create it on the first deferral, next sequential id, and record it as `deferral_bean`). **Scope freeze**
  >    (principle 12, rule 3): change only what the handed findings require. Add no unrelated tests, docs or behaviour.
  >    When the same behaviour is described in several docs, make one authoritative section and turn the others into
  >    references to it (rule 4) rather than editing every copy.
  > 4. Verify fast-first before committing (see `pr-review-resolver` Step 4a). Run the cheap static checks first: lint,
  >    Prettier `--check` on changed markdown, and YAML lint if workflows changed. Next, run the **affected test
  >    subset**: changed and added test files, plus every test file that imports a changed source module. Run the full
  >    test suite only after the subset passes. Fix any failure before starting the next, slower step.
  > 5. Commit applied changes with message: `fix: apply validated PR review suggestions (Iteration <iteration>)`, with a
  >    provenance trailer block so the action can be attributed (Bean 0077): `Action-Origin: pr_review`,
  >    `Review-Severity: critical|important|nit` (one commit per severity where practical, otherwise the highest
  >    severity applied), `Review-Iteration: <iteration>`, `Review-Finding-Ids: <ids>`.
  > 6. Push local commits to remote feature branch (`git push origin <branch_name>`) so GitHub PR diff updates for the
  >    next review pass. If the push is rejected as non-fast-forward, run `git pull --rebase origin <branch_name>`, keep
  >    both intents, format changed markdown files only using the target repository's configuration or `--no-config`
  >    (never run un-scoped repo-wide Prettier from inside a nested worktree, which can resolve the harness's
  >    `.prettierrc.json`), verify `git diff --stat` touches no unintended files, and push again -- never resolve drift
  >    with `--force`, `--force-with-lease`, or by dropping the other author's commits.
  > 7. Return a summary of applied fixes and skipped comments **including a per-finding disposition table
  >    (`id | severity | applied/rejected | reason`)**, saved to
  >    `.subagent/<repo>_pr<N>_resolver_iter_<iteration>_{short_git_commit}.md`; every scratch file (commit message,
  >    gate output capture) follows the same `<repo>_pr<N>_<purpose>...` naming rule.

##### 🚀 Antigravity (AGY) Invocation:

In the AGY runtime, call `invoke_subagent`:

```json
{
  "Subagents": [
    {
      "TypeName": "self",
      "Role": "#<N> - iter <iteration> resolver",
      "Model": "inherit",
      "Prompt": "<Prompt Instructions from above>"
    }
  ]
}
```

_Note on AGY: Do not poll or sleep; AGY resumes execution automatically upon subagent completion._

Wait for the subagent to complete and inspect its report.

---

#### Phase D: Next Iteration

Increment `iteration = iteration + 1` and proceed to the next cycle in Step 2 **immediately** after the resolver pushes.
Do not wait for CI on the new head before the next dry run (principle 3, "CI is a gate, not a waiting room"). Start or
retarget a background CI watcher on the new head so that its result is ready when Phase B needs it:
`uv run python .agents/scripts/wait_for.py ci <owner/repo> <N> --sha <new_head>` in the background (any watcher for the
old head will exit 3, superseded), or follow the event log as described in
[`.agents/watcher/README.md`](../../watcher/README.md). After a complete ensemble, update `voted_head` and append to
`convergence.ensembles`, then apply the divergence check of principle 12, rule 5, before starting the next iteration.

---

### Step 3: Format & Report Final Summary

Once the loop terminates, format all findings into a clean summary table for the user:

```markdown
### 🔄 PR Review Loop Execution Summary

- **PR Target**: `<pr_url_or_number>`
- **Total Iterations Completed**: `<total_iterations>` / `<max_iterations>`
- **Final PR Status**: `APPROVED` / `CHANGES_REQUESTED` (Cap Reached) / `DIVERGING` (convergence report delivered,
  principle 12). There is no `PAUSED` status: the loop self-heals drift and escalates non-convergent findings instead of
  stopping.
- **Deferred to follow-up bean**: `<bean id and count of deferred Nits / mutants, or none>`
- **Drift Consolidated During Loop**: `<none | list of adopted/rebased commits and patches>`

#### Cycle History:

| Iteration | Review Verdict    | Issues Found | Resolutions Applied | Commit Pushed | Drift & Sync Actions                |
| --------- | ----------------- | ------------ | ------------------- | ------------- | ----------------------------------- |
| 1         | CHANGES_REQUESTED | 3            | 3 applied           | `a1b2c3d`     | adopted concurrent commit `b7c2f1a` |
| 2         | APPROVED          | 0            | 0 applied           | N/A           | re-fetched diff after push          |
```
