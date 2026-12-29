# Engineering Rules

Benchmark data, token conservation, target repository isolation, test execution, the three-ledger invariant and file
sizing. Moved verbatim from `AGENTS.md`.

---

10. **Zero Synthetic Data for Benchmarking**: Absolutely never use synthetic or mock data to measure efficacy or
    benchmark token reduction. Official evaluations and scorecards must derive exclusively from authentic real data
    streams (live sandbox task executions, genuine wire logs, or real production payloads).
11. **Token Conservation & Concise Communication**: Minimise prompt and generation token burn across harness and
    subagents. Deliver dense, factual, and strictly actionable updates without narrative bloat. Intermediate review
    iterations stay local in `.subagent/` — never post premature review comments to GitHub until all findings are fully
    resolved or consensus approved. Prune stale `.subagent/` artifacts upon completion.
12. **Target Repository Isolation & Zero Harness Path Leaks**: Target repositories (`holon-agentic-coder` and
    `holon-coherence`) are independent, standalone software systems. They **MUST NEVER** know about, import, reference,
    or configure harness-specific directories, conventions, or tooling (`todo/`, `.agents/`). Any path lists, ignore
    patterns, filters, or calibration logic inside target repositories must strictly contain target-native paths only
    (`holon-knowledge/`, `plans/`, `.holon/`). Harness concerns must never leak into target codebases.
13. **Strict Test Execution & Tooling Prohibition (NEVER `unittest`, NEVER `python3 -m unittest`, NEVER `PYTHONPATH`)**:
    All test suites across all target repositories and the harness MUST be executed strictly using `uv run pytest`.
    - Running `unittest`, `python3 -m unittest`, `python -m unittest`, or bare `pytest` is strictly forbidden.
    - Executing commands with `PYTHONPATH` overrides (e.g., `PYTHONPATH=...`, `export PYTHONPATH=...`) is strictly
      forbidden. All virtual environment dependencies and editable workspace packages are managed and resolved cleanly
      by `uv`; manual `PYTHONPATH` overrides mask packaging and dependency errors, bypass workspace definitions, and
      break hermetic testing.
14. **Canonical 3-Ledger Architecture Invariant (`holon-knowledge/ledger/`)**: Target repositories maintain strictly
    three append-only ledgers under `holon-knowledge/ledger/`: `intents.jsonl` (Intent), `plans.jsonl` (Plan), and
    `executions.jsonl` (Execution, Review, and Calibration). **NEVER create auxiliary ledgers like `actions.jsonl` or
    `reviews.jsonl`**. All discrete micro-action records (`entry_type: "action"`, such as `ACT-REV`, `ACT-FIND`,
    `ACT-POST`, tool operations) and lifecycle summaries (`entry_type: "summary"`, such as `E-...`, `REV-...`) MUST be
    interleaved chronologically inside `executions.jsonl` under `LedgerLock`. Auxiliary ledgers fragment the provenance
    trail, break downstream query engines, and are strictly prohibited.
    - **Per-Flow Pending Fragments and CI Promotion (maintainer, 2026-11-23; holon-agentic-coder#1142)**: Per-flow
      pending fragments (`holon-knowledge/ledger/pending/<ledger>/<intent-id>.jsonl`) are the same three ledgers split
      by flow, not auxiliary ledgers: each fragment holds rows of exactly one of `intents`, `plans` or `executions`, in
      the canonical row format. Once holon-agentic-coder#1142 lands, flows append only to their own fragments and never
      write the canonical `*.jsonl` files; readers merge canonical rows and all fragments by `created_at`; and only the
      CI promotion job on push to `main` folds fragments into the canonical ledgers (append-only, idempotent,
      ledger-only commit). Until then, flows keep writing the canonical files and the conflict rules below apply.
    - **Ledger-Only Conflict Resolution (No Tests Required)**: When syncing or merging `origin/main` into a flow branch
      results in conflicts strictly confined to ledger files (`holon-knowledge/ledger/*.jsonl`), **do NOT run the test
      suites**. Keep `origin/main`'s ledger file exactly as it is on main, in main's order, and append only the rows the
      branch adds (ordered by `created_at` among themselves); never move or re-sort a row already on main (the one-time
      chronological sort is a separate, deliberate change tracked in the harness issues). Verify that all lines parse
      cleanly as valid JSON, commit the resolved merge, and push.
    - **Mandatory Target-Branch Conflict Resolution Before Review & Calibration**: Prior to posting an approved
      consensus review to GitHub or executing Stage 5 calibration, agents and loop orchestrators **MUST** verify that
      the PR is clean and mergeable against the target branch (`gh pr view <pr> --json mergeable,mergeStateStatus`). If
      `mergeable == "CONFLICTING"` or `mergeStateStatus == "DIRTY"` (which frequently occurs when concurrent PRs merge
      new entries into `holon-knowledge/ledger/`), the agent **MUST immediately fetch `origin/main`, merge `origin/main`
      into the PR execution branch, resolve the conflicts (ledgers: main's rows unchanged in main's order, then the
      branch's own rows appended), commit, and push to origin**. Never post an approved review, never calibrate, and
      never report a PR as ready to merge while it is in a conflicting state against the target branch.
15. **Modular File Sizing & Enforced Line Limits** (canonical rule):
    - **200-line decomposition guideline**: source files exceeding **200 lines** should generally be decomposed into
      modular packages and focused single-responsibility modules (e.g. `flow/`, `cli/commands/`, `proxy/`, `executor/`,
      `calibration/`) to minimise cross-agent merge conflicts, serialisation bottlenecks, and bloated review passes. In
      `holon-coherence`, `200` is also the enforced `default_max_lines` in `holon-config/hygiene/module_budgets.json`.
    - **Enforced module budgets (targets) & harness file-size gates**:
      - Target repositories enforce `holon-config/hygiene/module_budgets.json` (`default_max_lines`: `350` in
        `holon-agentic-coder`, `200` in `holon-coherence`, plus per-file overrides governed by Rule 16).
      - The harness enforces `.agents/scripts/check_code_shape.py` at pre-commit and in CI: `<= 350` lines for source
        files under `.agents/` and `<= 900` lines for test files under `tests/`.
    - **No growth over 1,000 lines (target review)**: target PR reviews flag any growth of a source file over **1,000
      lines** as an Important finding (`🟡 IMPORTANT`). Keep functions focused and split collaborators, handlers,
      dispatchers, options, and models into dedicated files rather than growing large modules.

---

16. **Module Budgets Force a Split** (maintainer, 2026-11-20): a module line budget is a ceiling that forces a big
    module to be divided, never a number to raise. A change that would push a module over budget splits the module.
    Never raise, lower, add or delete a budget entry (or label a PR `module-budget-change`) without the maintainer's
    explicit instruction for that change; an unauthorised budget change is a Critical review finding.
17. **Tests Isolate Their Own Setup; No Shared Directory conftest** (maintainer, 2026-11-26): "all test should isolate
    as much set up as possible so different tests don't rely on the same conftest.py". A test module owns its setup. A
    fixture or stub that only some tests need lives in the test module, or in a small helper module (plain install
    function plus a non-autouse fixture) that the module imports and applies with `pytest.mark.usefixtures`. A
    `conftest.py` holds only universal safety guards (hermetic git config, ambient credentials, home, network and `gh`
    write guards, checkout write guards), stays under 200 lines, and a directory `conftest.py` below `tests/` is not
    added. No autouse fixture unless every test needs it, and no `pytest_plugins` in a test module (it applies to every
    module collected after it). A new fixture never goes into a shared `conftest.py`; a flow that needs one adds it to
    the module under test or an imported helper, so conftests stop being touch-set magnets. A new autouse fixture, or a
    new fixture in a directory `conftest.py`, is an Important review finding; an autouse fixture that hides a real call
    (a stub that makes a test pass) is Critical. The existing conftests are split by the series in the harness issue for
    `conftest.py` (holon-agentic-coder#877).
18. **Self-Explaining Code** (maintainer, 2026-11-27): code carries no docstrings and no explanatory comments in any
    language; names state intent, and the only allowed comment is a `# why:` comment recording a reason the code cannot
    show (full text: rule 5 in [rules.md](rules.md)). Machine directives (shebangs, encoding lines, `# noqa`, `# type:`,
    `# pragma`, `# fmt:`, shellcheck) stay. Every intent carries this sentence in its goal: "Code is self-explaining: no
    docstrings and no comments except '# why:' comments that record a reason the code cannot show." Self-doc or
    comment-removal intents also state that every non-obvious rationale must be kept as `# why:` and execution notes /
    PR bodies must report counts of reasons kept as `# why:` vs deleted as shown by the code. The review flags a
    docstring or a non-`# why:` explanatory comment added in the diff as an Important finding.

---

## GitHub API & PR Event Listening

19. **Push Events for Open PRs; GraphQL Only When Strictly Necessary** (maintainer, 2026-12-20; tracked in
    `holon-agentic-coder#824`):
    - **Once a PR is open, watch updates via `gh event listen`**, not polling loops. Subscribe to the PR events needed
      (`review.submitted.v1`, `comment.created.v1`, `state.changed.v1`, `head.changed.v1`, `merge_conflict.v1`,
      `check_suite.status.changed.v1`), read current state once after attach (earlier events are not replayed) and once
      after each event, and keep only a slow ETag/`If-None-Match` backoff fallback for broken streams or timeouts.
    - **Prefer REST (`gh api repos/<owner>/<repo>/...`) for issue and PR reads** over `gh pr view --json`,
      `gh pr list --json`, and `gh issue view --json` (which consume GraphQL quota under the hood).
    - **Reserve GraphQL strictly for operations with no REST or event equivalent** (Projects V2 board reads/mutations,
      `subIssues`, `blockedBy`). Never run GraphQL in tight polling loops; throttle and cache Project V2 refreshes (for
      example, `watch-slots` must refresh on a slow interval and skip refreshes when all slots are busy or GraphQL
      budget is low).
    - **Never `gh project item-list` or `gh project field-list`** (measured 2026-12-29): one listing of the whole board
      costs 405 of the 5000 points per hour and one field list 102, because `gh` asks for all fields. A query for the
      needed fields costs 4 (`BOARD_QUERY` in `.agents/scripts/stoppages_github.py`), and the copy in
      `<root checkout>/.subagent/stoppages_board.json`, at most 5 minutes old, costs nothing.
    - **Read the quota from a GraphQL answer** (`gh api graphql -f query='{rateLimit{remaining resetAt}}'`);
      `gh api rate_limit` reported 3827 free calls while GraphQL refused every one.
