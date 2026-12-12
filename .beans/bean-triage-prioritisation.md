# Holon Ecosystem Bean Triage and Prioritisation Matrix

**Last Updated:** 2026-12-12 14:02:04 UTC

## Executive Summary

Checkpoint 2026-12-07 (post HAC PRs #652–#667 `e5ee26ef5`, Coherence PR #153 `d64ba5740`, and fifth-merge audit
`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`). Under the **2026-12-07 maintainer prioritisation directive**,
ONLY beans directly tied to self-improving Holon as part of the 12-aspect ecosystem audit are prioritised
(`P0`/`P1`/`P2`) and scheduled for execution. Unrelated/non-audit beans (local LLM/vMLX `0141`/`0142`, GitHub
Issues/Projects migration `0215`–`0218`/`0317`, `dev-env` `0435`/`0451`, experimental flags/webhooks/dashboards/cosmetic
nits) are explicitly deferred to **`P3` (Out of Audit Scope)** at the bottom of the matrix. Both target `main` branches
are green: `holon-agentic-coder` at `e5ee26ef5` (`#662`, `#663`, `#665`, `#666`, `#667`) and `holon-coherence` at
`d64ba5740` (`6/6` workflows via `#153`). Latest ecosystem audit `docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`
reports HAC mean **`9.10 / 10`** (`ev_error_median` `12.37`, `diff_lines_median` `488.5`, `shallow_wrappers` `224`,
`pass@1 0.836735 (41/49)`, `tool_call_failure_rate: NOT_MEASURED`; below `9.5`: Loop `8.2`, Observability `8.3`,
Modularity `8.6`, Clean Code `8.9`, Architecture `9.0`, Extensibility `9.0`, Complexity `9.4`, Verification `9.4`,
Self-improvement `9.4`) and Coherence mean **`9.25 / 10`** (`tokens_median` `84,217`, held-out `pass@1 1.0 (35/35)`;
below `9.5`: Observability `7.8`, Loop `8.7`, Self-improvement `9.1`, Modularity `9.3`, Clean Code `9.4`, Extensibility
`9.4`). Active HAC flows are in flight on `0384` v2 (`PR #668`), `0392` v3, `0802` (`PR #664`), `0747` s5 (`PR #672`),
and `0713` s11–s13 (`#673`, `#670`, `#671`); `0806` (`e5ee26ef` `schedule` `Test - Unit` capacity cancels) was scrapped
as false-positive and logged for fix in `0807`–`0809`.

- **Total Tracked Beans**: 937 (excluding template)
- **Completed**: 700 (74.7%)
- **Scrapped / Superseded**: 23 (2.5%)
- **Active**: 214 (22.8%), of which 66 are in progress, 146 are todo and 2 are draft

Dates below are UTC, as in `gh`, the bean timestamps and the milestones.

**2026-10-26:** the first full claude-agent `holon flow` runs (Beans 0151, 0159) exposed seven defects in the flow
itself. They are logged as Beans 0157-0162, and Bean 0144 was raised to critical after its fabricated approval reached
GitHub. Bean 0156 starts the investigation into moving issue tracking from harness beans to beads inside each target,
ahead of deprecating this harness.

**2026-10-28:** Bean 0168 (PR #99) cut CI test time through the full flow: pytest-xdist, hermetic test git and
per-worker template repositories. Real CI pytest time fell 2.5x on macOS (382 s to 153 s), 2.0x on ubuntu (242 s to 123
s) and 1.6x for Workspace survival (417 s to 258 s). It converged in 8 review iterations and was merged (`0e54457`).
Bean 0144 was then delivered as three sequential flows (PRs #100, #101 and #102, all merged): Stage 4 now fails closed
and is decided only by a real reviewer ensemble. New: Bean 0175 (token-scope pre-flight, logged on 2026-10-27), Bean
0176 (pytest only), Bean 0177 (architecture and code-principles research that spawns action beans), Bean 0178 (repeated
test runs only for performance work) and Bean 0179 (routes the Stage 4 reviewer turns through the role container).

**2026-10-29:** PR #103 (Bean 0180, documentation only) nests sub-intent branches under the node that decided the split;
it was merged (`e187393`) after 11 review iterations. The maintainer settled its five open questions (merge into the
deciding plan or execution branch, nested PRs automatic), which a follow-up docs PR and Bean 0161 implement. New: Bean
0181 (`/_` only on branch refs).

Later on 2026-10-29, Bean 0143 went through the full flow from `main`, with a bootstrap build of the fix branch for the
flow's own claude agents. PR #104 was approved after 3 review iterations, calibrated and merged (`cc4bf1b`), and `holon`
and `holon-coherence` were reinstalled from `main`. Five further `holon-agentic-coder` flows then completed and merged:
**Bean 0178** (PR #105, `c9825b8`: repeated test runs only for performance work under xdist, plus step-by-step executor
commits), **Bean 0164** (PR #106, `956b4fd`: plain-language entropy and EV explainer), **Bean 0154** (PR #107,
`81a12ee`: URL delimiter fuzz leak check ignores random temp paths), **Bean 0171** (PR #108, `c7dfd5e`: Stage 3 failure
salvage commits partial code and resumes from `failed_partial_head`), and the `holon-agentic-coder` half of **Bean
0163** (PR #109, `993b686`: CI timing regression gate on every workflow job). On `holon-coherence`, three flows ran in
parallel: **Bean 0145** (PR #28: pin Python 3.13, 3/3 ensemble approved, calibrated and merged as `0547eb4`), the
coherence half of **Bean 0147** (PR #29: remove harness path/task-id leaks, merged as `68fdf67` before its consensus
review was posted; post-merge follow-up PR #31 merged as `b52c7e1`), and the coherence half of **Bean 0163** (PR #30: CI
timing gate, calibrated and merged as `6d9dae7` with one Important and two Nit findings still open, carried by Bean
0184). PR #108 merged before its consensus review and calibration. New: **Bean 0182** (persistent GitHub event watcher)
and **Bean 0183** (every flow stage and engine bookkeeping step runs in its own sandboxed clone with no host checkout).

Also through the flow on 2026-10-29, both reviewed and calibrated: PR #110 (Bean 0180 follow-up docs for the five
sub-intent rulings, merged as `85ef122`) and PR #111 (Bean 0158 pure-append ledger writes, merged as `8c9ff4d`). Both
beans are now closed. New on 2026-10-29: **Bean 0211** (two holon-coherence A/B recipe doc fixes PR #31 left open). On
2026-10-30, **Bean 0210** (five documents PR #110 left on the old sub-intent rules) traversed the full flow, passed 3/3
ensemble review in 5 iterations, was calibrated and merged as PR #113 (`760ee87`), and harness PR #56 (`2399680`) merged
after 14 review iterations. New on 2026-10-30: **Bean 0212** (`pr-review-loop` delegates loop orchestration to a
background subagent so the main agent stays free).

Later on 2026-10-30, five flow PRs traversed the full 5-stage Holon flow and merged across both targets: **Bean 0162**
(HAC PR #112, `d1bdf6b`: calibration report Prettier hygiene), **Bean 0202** (HAC PR #114, `6370428`: CI timing gate
composite action), **Bean 0211** (Coherence PR #33, `e475e6d`: A/B test recipe doc fixes), **Bean 0209** (Coherence PR
#34, `a6912ac`: CI timing gate composite action), and **Bean 0186** (Coherence PR #35, `f7e4aa6`: Ruff complexity gate
with inline noqa baseline). In addition, **Bean 0213** was logged to reflect review-loop skill rules into the native
Review Loop Holon Agent.

**Bean 0185** then completed the lint-gate pair: HAC PR #115 merged as `0e71262` (frozen 91-entry inline noqa identity
baseline, `PGH004` guard against bare `# noqa`, swap-rejection test; 2 review iterations, EV 72.07 predicted / 77.27
actual, and the first calibration report to pass Prettier with no follow-up commit). **Bean 0203** (Coherence PR #36,
commands register their own parsers) passed 3/3 unanimous ensemble consensus review in 4 iterations, completed Stage 5
calibration (`3af551d`), and merged as `72c8d36`. **Bean 0156 (beads investigation) completed:** recommended
target-native beads (`bd`) issue tracking with `hac-` and `hcoh-` prefixes, offline `refs/dolt/data` sync, migrating
only open beans (~47), and archiving the harness read-only; spawned action beans 0214-0218. Harness PR driver brief
codified in `FLOW_PR_DRIVER.md`.

**Beans 0179 and 0204 merged:** HAC PR #116 (`b746408`, Bean 0179) routed Stage 4 reviewer turns through the
`review-loop` role container via `_dispatch_role()`, eliminating host-side agent execution while preserving append-only
ledger provenance; passed 3/3 unanimous ensemble consensus review and completed Stage 5 calibration (`4f119cd`, EV
predicted 68.62 / actual 78.04, $\Delta\text{EV} = +9.42$). Coherence PR #37 (`9b001c3`, Bean 0204) split
`mitm_addon.py` (2,348 lines) into a modular `proxy/` package by concern, unblocking the concurrent decomposition lanes
(Beans 0205-0208). New beans logged: **Bean 0219** (mandatory `--agent` and `--model`, no fallback defaults), **Bean
0220** (remove PR references across flow), and **Bean 0221** (standardise Review Loop agent output with skill consensus
template).

**Bean 0188 merged:** HAC PR #117 (`76fe3ea`, Bean 0188) split `cli.py` (2,185 lines) into a modular `cli/` package of
self-registering command modules (`_role`, `init`, `flow`, `review`, `calibrate`, etc.) under
`sandbox_executor/cli/commands/`, unblocking concurrent CLI maintenance; passed 3/3 unanimous approval and completed
Stage 5 calibration (`1424a26`).

**Beans 0150 and 0205 merged:** HAC PR #118 (`e8e9a5d`, Bean 0150) eliminated hermeticity leaks where flow tests mutated
the real checkout index and guarded `.git` from sandbox mutations; passed 3/3 unanimous approval and completed Stage 5
calibration (`09ba249`). Coherence PR #38 (`e3dcc1a`, Bean 0205) decomposed `MitmproxyAddon.request` and `response`
hooks into an ordered step pipeline under `proxy/steps/`; passed 3/3 unanimous approval and completed Stage 5
calibration (`6a6ec15`).

**2026-10-31:** **Beans 0219 and 0206 merged:** HAC PR #119 (`0bb1615`, Bean 0219) made `--agent` and `--model`
mandatory CLI options across all `holon` commands, removing silent fallback defaults; passed 3/3 unanimous consensus
review and completed Stage 5 calibration (`4f20f01`). Coherence PR #39 (`ca43eb9`, Bean 0206) decomposed wire format
handling into dedicated provider modules under `proxy/providers/` conforming to `ProviderFormat` protocol; passed 3/3
unanimous consensus review and completed Stage 5 calibration (`45ff23d`). Both repositories were synchronized to
origin/main and reinstalled locally via `install-holon`.

Later on **2026-10-31:** **Beans 0220 and 0207 merged:** HAC PR #120 (`922289f`, Bean 0220) removed GitHub PR
terminology across flow CLI, report, and prompts, standardizing on platform-agnostic terms; passed 3/3 ensemble review
and completed Stage 5 calibration (`8d5e57d`, predicted EV 62.24 / actual 67.46, $\Delta\text{EV} = +5.22$). Coherence
PR #40 (`d6f1655`, Bean 0207) decomposed A/B test and metrics commands into dedicated domain packages `ab_testing/` and
`metrics/`; passed 3/3 ensemble review and completed Stage 5 calibration (`ffd6c9e`, predicted EV 7.94 / actual 8.41,
$\Delta\text{EV} = +0.47$). Both targets were synchronized to `origin/main` and reinstalled locally via `install-holon`.

**Bean 0177 (architecture research) completed:** measured `flow.py` 5,157 lines (7 of the 14 flow PRs #94-#109 touched
it), `cli.main` 1,097 lines (CC 114), `executor.main` 798 lines (CC 178), and 56 + 38 functions over CC 10. It spawned
Beans 0185-0209: lint gates first (0185, 0186), then move-only splits that remove the shared files (0187, 0188, 0203,
0204), then per-module decomposition lanes that can run in parallel. The maintainer ruled that holon-coherence owns
token reduction (Bean 0200).

**2026-11-02:** **Bean 0221 is reopened.** HAC PR #121 (`1d84c35`) is green, `MERGEABLE/CLEAN`, unanimous 3/3 at
iteration 1 and calibrated (predicted EV 73.21 / actual 78.35), but verification against the bean's own acceptance
criteria found seven gaps: the synthesis seam in `entrypoint/review_loop.py` and `flow.py` was never built, the approved
report prints five hard-coded `**Verified:**` assertions on every approval, a flag can promote a non-verdict to an
`APPROVED` heading, the findings table lost the `ID` and `Recommendation` columns, the closing notice is unchanged, and
`scaffold.py` (+320) invented a 16-role persona registry and its own output schema instead of mirroring the skill's -
growing the prompt to 288 lines where the ruling is to shorten it. Maintainer ruling: the `pr-review-loop` skill chain
is the only source of truth - and that chain documents a persona-sectioned body while the loop posts an
`Ensemble Consensus Review (n/n)` comment no harness file defines, so PR #121 had nothing to copy. Part A writes that
consensus template into the skills, condensed; part B mirrors it in the target through the flow. Part A landed the same
day: `pr_review_prompt.md` 181 to 157 lines with a new canonical Step 3a consensus comment, `pr_reviewer` 288 to 263
with the footer and trailer defined once, and `pr_review_loop` pointing at that block at all three posting points. The
part B resume then died in Stage 3 - it planned in 8.7 minutes and the executor produced no source changes at all - so
part B is re-cut as its own intent, `render-review-consensus-comment-from-reviewer-data`. **Bean 0208** is still in
flight on `holon-coherence` (PR #41, `2f30d6e`): Stage 3 pushed the `ProxyLifecycle` extraction, but both unit jobs are
red - 9 failures across `tests/commands/test_start.py`, `tests/commands/test_web_token.py` and `tests/test_cli.py`
(`SystemExit: 1` on the in-container `start` path, `stop_proxy_container` never called) - so Stage 4 has not started. No
other flow is running on either target.

**2026-11-04 to 2026-11-06:** **Bean 0221 (all 5 axes), Bean 0228, Bean 0229, Bean 0232, and Bean 0237 completed through
end-to-end flow runs.** The maintainer drove `holon flow` by hand, which surfaced and fixed a train of defects: the
sidecar readiness probe false positive (Bean 0227, hand-authored fix on `fix/0227-proxy-readiness-http-probe` under the
explicit-instruction exception), credential-design beans 0223 (flag/env audit), 0224 (claude credential auto-discovery,
no `HOLON_AGENT_KEY`), 0225 (OS-keychain only), and 0226 (PR-less e2e test on a sub-1B local model with full teardown).
PRs #121/#122 were closed as deprecated and their flow trees deleted when the maintainer expanded Bean 0221 into the
five-axis engine/skill standardisation contract. HAC PR #123 (`43f990a`) delivered axes 1-3 (one consensus template,
instructions and posted output; harness loop converged in 3 iterations, calibration ΔEV +34.21), HAC PR #124 (`bfecf0f`,
Bean 0228) delivered axis 4 (engine-owned single-shot review loop with `--iteration` label split from
`--max-iterations`; 4 iterations, calibration ΔEV +17.68), and HAC PR #125 (`baf3f8c`, Bean 0229) delivered axis 5
(native Stage 4 resolver inside the review loop with `applied`/`rejected` dispositions in `executions.jsonl`,
3-iteration `no-convergence` guard, and single exit posting; 3 iterations, calibrated `eb3302f`), closing umbrella
**Bean 0221**. **Bean 0232** (HAC PR #126, `0f80271`: bump default per-turn timeout `DEFAULT_TURN_SECONDS` from 300 s to
3600 s; calibration ΔEV +4.64) and **Bean 0237** (HAC PR #127, `6b9264c`: increase default `review_iteration` stage
budget from 15 min to 120 min; calibration ΔEV +3.80) then traversed all 5 stages hands-free and merged. **Bean 0235**
(HAC PR #128, `f8220eb`: Stage 4 CI is a post-review gate: launch reviewers immediately without waiting for pending CI;
calibration ΔEV +10.93) and **Bean 0238** (HAC PR #129, `ecec262`: Stage 4 resolver fixes CI and test failures by
synthesising first-class FindingRow for FIND-CI; calibration ΔEV +11.52) both followed and merged into `main`. **Bean
0239** (HAC PR #130, `1619cec`: Stage 5 calibration commits and pushes promoted knowledge and wisdom artifacts to
/calibrated and PR) and **Bean 0240** (HAC PR #131, `3c752e6`: fix resolver `run_turn()` argument signature and enforce
fail-closed verification defaults) both followed and merged into `main`. **Bean 0242** (HAC PR #132, `d932d48`: suppress
Docker Desktop CLI hints and Gordon suggestions via `DOCKER_CLI_HINTS=false`) followed and merged into `main`. New beans
logged: **Bean 0244** (treat knowledge and wisdom facts as immutable append-only records), **Bean 0243** (purge all
harness bean references from code and docs), **Bean 0241** (persist review loop sandbox across iterations to eliminate
repeated clone/teardown overhead), **Bean 0236** (post consensus review once per PR exit instead of duplicating via both
`gh pr comment` and `gh pr review`), **Bean 0233** (validate fail-fast that `--repo-dir` is an attached Git worktree),
and **Bean 0234** (event-driven CI check progress reporting during Stage 4 review).

**2026-11-06 to 2026-11-09:** Seventeen further `holon-agentic-coder` flow PRs merged: **Bean 0244** (PR #133,
`2a56a89`, merged 2026-11-06: immutable append-only KB/WB fact records in `wisdom.py` with hermetic no-touch
assertions), **Bean 0245** (PR #134, `4113f0d`: fix resolver runner build command), **Bean 0247** (PR #135: flow
auto-creates the target worktree), **Bean 0248** (PR #136: `holon models` command), **Bean 0249** (PR #137: replace
`--repo-dir` with canonical `--target-worktree`), **Bean 0251** (PR #138: pass prompts to agent runners via files),
**Bean 0236** (PR #139, `d0c1334`: post the Stage 4 consensus review exactly once via `gh pr review` with a single
`--comment` fallback on the HTTP 422 self-review restriction, retiring the duplicate unconditional `gh pr comment`; 3/3
consensus on iteration 1 with zero findings, calibration ΔEV +10.37 on claude-agent/claude-fable-5), **Bean 0250** (PR
#140, `be6cd7b`: surface agent returncode, stderr diagnostics, and command lines in `review_ensemble.py` when reviewers
fail; calibration ΔEV +4.37 on antigravity-agent/gemini-3.8-flash-medium), **Bean 0243** (PR #141, `e130dfb`: purge
harness bean references and rename `[BEAN 0034 SAFETY HALT]` to `[SAFETY HALT]` across code, tests and docs; 3/3
consensus on iteration 1 with zero findings, calibration ΔEV +6.84 on claude-agent/claude-fable-5), **Bean 0201** (PR
#142, `e10b4d4`: planner, executor, and reviewer prompts carry module-layout and complexity rules; 3/3 consensus on
iteration 2, calibration ΔEV +6.27), **Bean 0241** (PR #143, `a17a854`: persist the Stage 4 review loop sandbox across
iterations with incremental git sync; converged at iteration 10, calibration ΔEV +18.97), **Bean 0195** (PR #144,
`cc2ed3e`: `GitRepository` adapter in `sandbox_executor.git` routing all executor git calls; 3/3 consensus on iteration
1, calibration ΔEV +7.10), **Bean 0233** (PR #145, `8b1e668`: fail fast when the resolved `--target-worktree` or a
checkpoint's recorded worktree is not an attached git working tree; 3/3 consensus at iteration 4 on
claude-agent/claude-opus-5-5, calibration ΔEV +14.85), **Bean 0149** (PR #146, `4682449`: globally unique `P-...` and
`E-...` stage IDs with 8-char hex disambiguators and ledger duplicate validation; 3/3 consensus at iteration 5), **Bean
0254** (PR #147, `7258f61`: `flow.py` split into a `flow/` package, move-only, AST-verified, with a per-module size
ratchet; 3/3 consensus at iteration 5 on claude-agent/claude-opus-5-5, calibration ΔEV −59.40, distorted by Beans 0257
and 0253), **Bean 0258** (PR #148, `b6cd9a6`: pinned `uv` 0.13.7 in the `holon-base` image with a build-time smoke
check; a resolver that cannot run its checks or whose container fails now halts the review loop; the consensus post
reports the real approval fraction and open findings; 3/3 consensus at iteration 5 on claude-agent/claude-opus-5-5,
calibration ΔEV −65.23, distorted by Beans 0257 and 0253), **Bean 0257** (PR #149, `c554e8e`: dual Actual EV in Stage 5
calibration via `calibration_ev.py` and `calibration.py` reporting both Clean/Intrinsic EV without bugs and Observed EV
with bugs included plus Bug EV Drag; 3/3 consensus at iteration 4 on antigravity-agent/gemini-3.8-flash-medium,
predicted EV +6.24, Clean EV +6.07 / ΔEV_clean −0.17, Observed EV −2.43, Bug EV Drag +8.50), **Bean 0259** (PR #150,
`8000794`: `holon flow` redirects a `main` target to a `flow-<slug>` worktree off `origin/main` and never mutates the
`main` worktree; default-branch checkpoints and the direct `review`, `review-loop` and `calibrate` commands are refused;
3/3 consensus at iteration 3 on claude-agent/claude-opus-5-5, calibration ΔEV +29.58), **Bean 0256** (PR #151,
`61796c6`: resolver captures `pre_resolver_head` before `_run_resolver_agent` and soft-resets any local agent commits in
`_commit_and_push_resolution`, ensuring pre-push verification, canonical review trailers, and git push are never
skipped; 3/3 consensus at iteration 5, calibrated ΔEV +0.53), **Bean 0266** (PR #153, `fe3b540`: the six CI workflows
run on pull requests into any base branch so stacked sub-intent PRs are tested; 3/3 consensus at iteration 5 on
claude-agent/claude-opus-5-5, calibration ΔEV +20.60), **Bean 0268** (PR #154, `b63fce7`: carry unmerged calibration
reports into `main`), and **Bean 0161** (PR #158, `14886b8`: the plan decides decomposition; children nest under and
merge into the plan branch; combined PR reaches `main`; unanimous 3/3 consensus at iteration 6 on
claude-agent/claude-opus-5-5, closing Bean 0161). New beans logged: **Bean 0252** (resolver preserves its rejected diff
and full test output on pre-push failure), **Bean 0253** (calibration branches from the origin PR head, not a stale
local ref), **Bean 0255** (streaming per-issue resolvers during Stage 4 CI & review with a single consolidated commit),
**Bean 0260** (never post intermediate review iterations or aborted review passes to PR), **Bean 0261** (deduplicate and
streamline PR review evaluation line in consensus report), **Bean 0262** (mount host-provisioned worktree into sandbox
containers to eliminate in-container git cloning and mid-crash state loss), **Bean 0263** (retire flow.py move-proof
snapshot and its test), **Bean 0264** (read module size budgets from configuration not code), **Bean 0265** (split
cli/**init**.py into focused modules), **Bean 0267** (Stage 3 measured test pass rate), and **Bean 0269** (deferred nits
from PR 158 review loop).

**2026-11-10 to 2026-11-11:** **Bean 0262** (host-provisioned worktree mounted into the role containers) first merged as
PR #159 (`80b844d`) after the flow posted `APPROVED (3/3)`, although reviewer 3's final verdict was CHANGES_REQUESTED
with a critical Security finding: the shared git directory let a sandbox write a sibling worktree's admin files and so
run code on the host. **Bean 0272** reverted it (PR #160, `2faa325`). **Bean 0273** (PR #161, `7837fa4`) fixed the
cause: the consensus verdict now comes only from what the reviewers returned, adjudication suppression covers nits only,
critical, important and Security findings are never filtered, the posted review reports each verdict exactly, and a
rejection of an important or higher finding needs evidence. **Bean 0262** was re-landed as PR #162 (`dd00fb9`): a
read-only overlay of the git directory's `worktrees/` area, with the mounted worktree's own admin directory writable,
plus `rr-cache` and `MERGE_RR` protection. A hand-assembled PR run through the repaired `pr-review-loop`, it reached a
genuine unanimous 3/3 with zero findings at iteration 16 of 25, CI 11/11. **Bean 0183** was scrapped as superseded by
per-flow worktrees. Usage-limit handling now waits out a named reset and resumes automatically (flow runner and review
loop), and the flow runner sends a push notification when it ends. New beans: **0263** to **0265**, **0267**, **0269**,
**0271**.

**2026-11-11 to 2026-11-12:** the merge train landed in order: **Bean 0160** (PR #164, `97731e2`, review loop waits for
CI outside its iteration budget), **Bean 0274** (PR #165, `660c50b`, every flow stage uses the host worktree) and **Bean
0275** (PR #166, `0528a63`, decomposed flow branch names stay under GitHub's 255-character full-ref limit). #165 then
broke every new flow at Stage 1: the intent and plan containers wrote `git config --local` into the shared repository
(**Bean 0276**, hand-authored fix, PR #168, `56f53dd`, merged after a 3/3 review-loop approval). The first flows then
showed that Stage 4 cannot run in the review-loop container, which has no ssh: **Bean 0282** (PR #171, `5d30bda`, no
in-container fetch in the review target) merged after a host-driven review loop, **Bean 0224** (PR #170, `0990f34`,
claude credential auto-discovery by token type) merged on a host-driven review loop and calibration, and **Bean 0284**
(PR #172, `0181186`, the execution-diff check no longer fetched in the container) closed the remaining fetch site.
**Bean 0283** logs that the token-reduction proxy's `cache_control` injection makes sonnet planner calls fail with an
API error that the engine writes as the plan (`HOLON_TOKEN_REDUCE=0` is the workaround). The train also exposed four
flow-engine defects, logged as **Beans 0277** (executor commits carry a `Co-Authored-By` trailer), **0278** (concurrent
flows collide on plan file and review ids), **0279** (executor loses its push on a non-ledger sync conflict) and
**0280** (no CI re-check after the calibration push), plus **Bean 0281** (carry the one calibration report that missed
`main`). New beans: **0276** to **0284**. **2026-11-12 (later):** **Bean 0285** (PR #175, `f02a826`, a failed resolver
pre-push gate names the failed tests, keeps the tail and writes the full output to a git-ignored file) merged after a
host-driven review loop and calibration, with the in-container test skipped and CI supplying results. The run also
logged **Beans 0286** (children test fetches origin), **0287** (interrupted Stage 3 leftovers block the resume) and
**0288** (Stage 4 posts a changes-requested review before consensus). **Bean 0289** (PR #176, `7464836`, the suite
isolation fixture scrubs `CLAUDE_CODE_OAUTH_TOKEN` and `ANTHROPIC_API_KEY`, which had failed four `test_cli.py` tests
inside the credentialed review container) merged after the review loop and calibration. **Bean 0280** (PR #173,
`37c59e5`, Stage 5 reports CI on the final head after the calibration push) then merged; its container pre-push gate
passed. **Bean 0286** (PR #174, `a5550b5`, the children test is hermetic and a network guard fails any test that reaches
a remote) closed the run. **Bean 0288** (PR #177, `89b2530`, Stage 4 posts its review only on a clean approval or at the
iteration cap) merged next, then **Bean 0287** (PR #178, `ebfa3bb`, a Stage 3 resume commits interrupted leftovers as
partial work) completed the chain.

**2026-11-17 to 2026-11-18:** Bean 0297 (Stage 5 reruns when the pull request head moves after calibration) went in
progress with PR #203 open on `holon-agentic-coder`, and Bean 0320 (NVM storage, Homebrew path precedence and the
Makefile bootstrap message) is in progress. New beans: **Bean 0321** (short flow branch names: three-letter agent
tickers, rule-based model codes, no hex, plans keyed by intent; decided with the maintainer on 2026-11-18) and **Bean
0322** (remove the `gemini-agent` runner, made redundant by `antigravity-agent`).

**2026-11-18 (later):** **Bean 0297** merged as HAC PR #203 (`d5fbd14`), so Stage 5 now reruns when the pull request
head moves after calibration. The PR merged with two iteration-3 nits still open, and Bean 0323 carries them. **Beans
0320, 0324 and 0326** completed (dev-env PRs #21, #22 and #24), and **Bean 0325** was scrapped. **Bean 0328** (dev-env:
Neovim plugins, tmux navigation, Homebrew Go toolchain) is in progress. New bean: **Bean 0323** (crashed resolver turn
records findings as rejected).

**2026-11-19:** **Bean 0316** merged as HAC PR #205 (`3d10c28`, flow slug `macgate`). The macOS unit timing gate now
compares the pull request's test step with the base branch's time on the same runner class, under a 600 s ceiling, and a
timing failure on a head that adds only bookkeeping files gets one automatic rerun before the approval is withdrawn.
Review approved 3/3 at iteration 3, and calibration predicted 34.25 against an actual 60.61 (delta +26.36). **Beans 0327
– 0330** and **Bean 0332** (dev-env PR #29) completed. The `holon` CLI and its images were rebuilt from `main` the same
day. **Bean 0331** (an overlap override moves the plan tip) is in progress; its harness half is done. The Bean 0321
`shortref` flow finished Stage 3 locally after #205 merged; it is unpushed and waits for a resume into Stage 4. Merged
branches, worktrees, review artifacts and scratch files were cleaned up the same day.

**2026-11-20:** **Bean 0321** merged as HAC PR #206 (`cac463b`, flow slug `shortref`) and is completed: flow branches
drop the hex and use runner tickers and derived model codes, and plan files are keyed by intent. Review approved 3/3 at
iteration 4; calibration predicted 33.50 against an actual -37.51. **Bean 0331**'s target half is unblocked. New beans:
**Bean 0335** (a Stage 3 resume ignores commits on the execution branch tip) and **Bean 0336** (a Stage 4 review
container leaves the flow worktree on a detached HEAD). Bean 0323's `rescrash` flow is paused at Stage 3 admission,
refused by the `shortref` overlap. The `shortref` worktree and local branches were removed, and the stray pushed
execution branch `E-1795130302-4856d0ac` was deleted.

**2026-11-20 (later):** **Bean 0323** merged as HAC PR #207 (`d0b3e23`, flow slug `rescrash`) and is completed: a
resolver turn that fails writes no adjudication rows and leaves its findings open, a rejection needs a reason, and a
review resume sends open findings to the resolver first. Review approved 3/3 at iteration 3; calibration predicted 61.85
against an actual 77.72 (delta +15.87). **Bean 0337** is new (a flow refused at Stage 3 admission still counts as in
flight). Beans 0331 and 0335 merged as PR #208 (`00fa535`) and are completed. **Bean 0337** merged as PR #209
(`7dc0342`) and is completed. **Bean 0283** merged as PR #210 (`30d7c77`) and is completed.

**2026-11-21:** every active bean was audited against `origin/main`. Locations moved by the `flow/` and `cli/` package
splits were corrected in Beans 0157, 0175, 0181, 0191-0194, 0200, 0231, 0255 and 0269; Bean 0146 and Bean 0197 were
narrowed to what remains after PR #213; the blocked-by links to completed or scrapped Beans 0168, 0185, 0187 and 0195
were cleared. New: **Bean 0347** (Stage 4 says halted for human review although consensus approval was reached and the
flow carries on to Stage 5). The audit found no bean already done by PRs #209 to #220 beyond those already completed.

**2026-11-22 to 2026-11-23:** twenty-one target PRs merged across `holon-agentic-coder` and `dev-env`: **Bean 0322**
(HAC #222, `e2ba3c2`: complete removal of `gemini-agent`), **Bean 0172** (HAC #225, `4811599`: `unlimited` stage and
turn budgets), **Bean 0348** (HAC #226, `3ee9c4e`: admission uses actual PR files), **Bean 0199** (HAC #227, `43d278c`:
ledger query and knowledge index decomposed), **Bean 0193** (HAC #228, `5fbd2d0`: intent and plan stages decomposed),
**Bean 0349** (HAC #229, `ccb7a6f`: Antigravity writable `brain`/`conversations` tmpfs and `empty_diff` excerpt), **Bean
0196** (HAC #234, `2ec094e`, plus children #231–#233: `ExecutionRun`), **Bean 0194** (HAC #236, `b22258d`:
`ExecuteStage`), **Bean 0358** (HAC #235 `134e333` and #237 `032d9d44`: resolver honours turn budgets, foreground test
prompts, and supervisor live-child-process stall guard), **Bean 0357** (HAC #238, `8afc215a`: `--skip-review` removed),
**Bean 0355** (HAC #240, `192c6e8`: `holon calibrate` runs full Stage 5), **Bean 0356** (HAC #239, `4e1e761`: resume
flags override checkpoint), **Beans 0347 & 0354** (HAC #230, `f17f4b8`: Stage 4 `review: approved` status & fresh local
test gate), **Bean 0189** (HAC #241, `0f0089d`: `launcher/` package breaks `flow` -> `cli` cycle), plus `dev-env` PRs
#31 (**Bean 0344**, `0ba3e94`), #32 (**Bean 0346**, `d6b07de`), #33 (**Bean 0361**, `425ff6fe`: Fish Conda/Homebrew
hooks & clean-env multi-shell tests), #36 (**Bean 0351**, `a9dacf46`: Ansible `deb822_repository` & task hygiene,
unconditional WSL exclusion of Ghostty/Warp, and `tmux` `set -g mouse on`), #37 (**Bean 0364**, `4b1391c3`: define
`devenv_user`, skip WSL GUI terminal wizard prompt, and audit Ansible Jinja2 variables in tests), #38 (**Bean 0365**,
`68ddec98`: disable `expand_argument_vars` on Conda clean-shell command tasks, enforce static `$VAR` command hygiene,
and add hermetic `ansible-playbook` verification test), #39 (**Bean 0366**, `eeb2032d`: install `zsh` on Linux/WSL,
unify NVM storage strictly under `versions/node`, eliminate `versions/node/versions` symlink loop, and add hermetic Fish
migration tests), and #40 (**Bean 0370**, `22ca3862`: add tracked `dotfiles/zsh/.zprofile`, isolate `node` shell checks,
fix Fish `follow: true` & Homebrew `path` dirs, and add real Ubuntu/WSL converge CI + Docker `make test-ubuntu`). Those
PRs (#243, #244 and #245) were open at the morning checkpoint and merged on 2026-11-23,(`0191`) are merged, and new
**Bean 0360** logs duplicate `P-` branch creation after an interrupted Stage 2. Pre-triage audit (2026-11-23): **Bean
0353** scrapped as a duplicate of `0354`; stale blockers cleared on `0189`, `0197`, `0198`, `0265`, `0270`, `0333`;
`0176` re-measured at 144 files; `0181` re-pointed to `entrypoint/executor/run.py`; new beans `0350`–`0352` and
`0354`–`0361` triaged.

**2026-11-23 (post-#266):** PR #266 (Bean `0374`, sidecar scratch outside worktrees) merged to `main` (`e0251206`),
bringing merged HAC PRs today to 24 and completed beans in this wave to 18. Open HAC PRs: #263 (`0378`) and #267
(`0382`) refreshing ledger conflicts via `--from-stage calibrate`, plus #265 (`0376` child 3, waiting on the 600 s macOS
CI timing ceiling decision). Backfilled Bean `0381` across both `holon-coherence` and `holon-agentic-coder`. Newly
logged beans `0389` and `0390` added to triage. **2026-11-30:** the burst of 23 `holon-agentic-coder` pull requests
(#428 to #456) and Coherence pull requests #86 to #94 merged between 2026-11-27 23:38Z and 23:45Z. Beans `0601`, `0607`,
`0610`, `0612`, `0616`, `0627`, `0631`, `0635` and `0638` carry a bulk update stamp of the same window, and `0639` was
logged for the red `main` it left. The seven flows of `hac-runnerspec-single-source`, `stage4-main-baseline-guard`,
`hac-restore-why-cli-entrypoint`, `hac-restore-why-launcher-batch`, `coherence-bookkeeping-gate`,
`coherence-root-import-cycle` and `admission-remote-in-flight` stopped as `failed` on the antigravity-agent quota; each
bean has a dated parked note. No bean was closed without evidence: the burst PRs partly solve `0530`, `0531`, `0533`,
`0535` and `0534`, which stay active.

**2026-12-01 to 2026-12-06:** 113 beans completed or were scrapped across post-burst recovery, quality/modularity sweeps
(up through HAC PR #613 `f0381695` and Coherence PR #135 `39d62330`), and harness/audit hardening (`0639`, `0619`,
`0588`, `0632`, `0535`, `0519`, `0617`, `0152`, `0176`, `0192`, `0442`, `0478`, `0507`, `0527`, `0543`, `0546`, `0565`,
`0595`, `0634`, `0640`–`0773`, `0778`). On 2026-12-06, scheduled CI on HAC `aac09d5f9` turned red on a 14-day TTL test
(`0778`), the session-start audit (`34b9d69`) logged `0779` and `0780`, HAC PR #613 (`0778`) restored green `main`
(`f0381695`) and unparked the five HAC flows (`0714`, `0739`, `0747`, `0748`, `0754`), and Coherence PR #135 (`0743`
slice 1, `39d62330`) unblocked `0719`'s final `scripts/ci_timing_gate.py` slice.

**2026-12-07:** HAC PRs #614–#629 and Coherence PRs #140–#147 merged cleanly, rebuilding `holon/agent-antigravity` to
`f8ac0a92` and `holon-coherence` to `5cc09778`. Completed in that wave: `0534` (HAC #627, final library `sys.exit(1)`
removed), `0789` (HAC #628, transient `NOT_LOGGED_IN` preflight retry), `0787` (HAC #625, `test_children.py` split
`<800L`), `0743` (COH #143, Coherence `SYS_EXIT_ALLOWANCE = {}`), `0762` (COH #146, wire-log redaction), `0763` (COH
#147, `merge_consecutive_roles`), `0719`, `0779`, `0780`, `0783`–`0785`, `0788`, plus partial progress on `0379` (HAC
#626) and `0736` (HAC #629). Fifth-merge audit `docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md` logged `0791` and
extended `0790` (Coherence held-out benchmark saturated at `1.0 (35/35)`). Pre-triage audit closed solved `0709`
(`normalize_anthropic_request` already decomposed on `5cc09778`).

**2026-12-07 (later, post HAC #630 / COH #150 & #151):** HAC `#630` (`83ccf7d5`, `0786` HAC Stage 3 admission whole-tree
ratchet guard), COH `#151` (`e3cbfe3a`, `0530` v2 retiring `_compat.py` & `wire_log.py` probes), and COH `#150`
(`97201a6e`, `0608` slice 12 test `# why:` batch 2) merged cleanly; `install_holon.py` rebuilt images/CLIs to `83ccf7d5`
/ `97201a6e`. Fifth-merge audit `docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md` lifted HAC mean to `8.94`
(`+0.05`) and set Coherence at `9.22` (`-0.01`), creating **`0792`** (`post_merge_prune` `--supersedes` /
`--close-superseded`), **`0793`** (skip Stage 4 `chore(review)` push on quota aborts + reuse surviving approved
reviewers), and **`0794`** (`launch_readiness.py` `Proposed companions`, split-sibling, & Stage 1 assumption schema
checks). Backfilled `0786` (COH), `0733` (HAC), and `0705` (HAC), bringing active audit flows to `7/8` (`0443` v2,
`0533`, `0701`, `0747` s3, `0786` COH, `0733`, `0705`).

**2026-12-07 (post HAC #631–#634):** HAC sweep `#632` (`ef283ab1`, `0533` `HOLON_AGENT_EFFORT` alignment), `#633`
(`3fba28d8`, `0701` comment-guard companions in `intent-check`), `#634` (`5d7e1ec1`, `0747` Slice 3 emptying
`ORIGINAL_FROZEN_FUNCTION_LIMITS`), and `#631` (`473d98b1`, `0443` v2 Stage 4 resolver/sync push batching) merged
cleanly (`MAIN GREEN` at `473d98b1`), closing `0701` and `0443` and rebuilding `holon` images/CLI to `473d98b1`.

**2026-12-07 (post COH #152 & HAC #635–#637):** Coherence PR `#152` (`20a311a7`, completing `0786`) and fifth-merge
audit `docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md` (`HAC 8.98`, `COH 9.25`, creating `0796` and `0797`) were
followed by HAC PRs `#635` (`42a0a752`, `0705` distinct `PENDING_CI` consensus verdict and Stage 5 dirty-path warnings),
`#636` (`3f0f9ec6`, `0733` + `0736` AC2 bounded container-removal wait and out-of-band reaper sweep), and `#637`
(`d3206da2`, `0704` AC2 deterministic fake-clock `test_ledger_lock` backoff assertions). All four beans (`0705`, `0733`,
`0736`, `0704`) are closed and `install_holon.py --holon-only` rebuilt `holon` images/CLI to `d3206da2`.

**2026-12-07 (post HAC #638–#640):** HAC PRs `#638` (`8cd3911d`, `0533` `agent_runner.py` dead
`sys.version_info >= (3, 12)` removal and scoped `HOLON_AGENT_PROVIDER`), `#639` (`48ecba05`, `0747` Slice 4 decomposing
`scripts/measure_ci_head_durations.py` & `scripts/pre_commit_credentials.py` to `CC <= 15` / `nesting <= 4`, completing
AC1), and `#640` (`7984828a`, `0384` Slice 1 non-text stream liveness, scaled stall default, and
`HOLON_TURN_STALL_SECONDS` breach diagnostics) merged cleanly; all three beans stay `in-progress` for their remaining
slices and `install_holon.py --holon-only` rebuilt `holon` images/CLI to `7984828a`.

**2026-12-07 (fifth-merge audit 07-21-49Z & harness completions):** Harness completions closed `0776` AC1 (per-function
`shallow_wrapper_list` in `ecosystem_audit.py`), `0782` (`tokens_median` coverage guard), and `0608` AC3 (0153
reason-preservation template update). Fifth-merge audit `docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md` lifted HAC
mean `8.98 -> 9.04` (`max_cc 15`, `pass@1 0.836735 (41/49)`, `0` cancelled runs across `150` CI runs,
`tool_call_failure_rate: NOT_MEASURED`; COH at `9.25`, `pass@1 1.0 (35/35)`), logged `0798`–`0800`, and reopened `0747`
AC1 (`4` `scripts/*.py` files at `nesting=5..6`).

**2026-12-07 (post HAC #641–#651 `98aa0409`, excl. #644):** Ten HAC PRs merged cleanly (`#641` `0629`
`CalibrationReport` `actual.tokens`/`actual.duration_seconds`, `#642` `0531` `ExecutionRun` collaborator composition,
`#645` `0703` Stage 4 Nit rules, `#646` `0420` `CancelledReruns` merged-PR guard, `#643` `0721` unpinned Prettier
container parity, `#647` `0397` Stage 3 recovery candidate logging, `#648` `0625` Stage 4 resolver quota step-down,
`#649` `0384` removing `config_env.DEFAULTS` 90 s stall shadow, `#650` `0713` Slice 3 inlining 7 wrappers, `#651` `0412`
per-reviewer `elapsed_seconds` timing/logs), closing `0703`, `0721`, `0397`, and `0625` and rebuilding `holon`
images/CLI to `98aa0409`. Superseded drafts `COH #148`, `COH #149`, and `HAC #622` were closed; pre-triage audit closed
`0440` and `0626`; PRs `HAC #644` (`0386`), `#652` (`0798`), `#653` (`0713` s4), `#654` (`0797`), and `COH #153`
(`0530`) are READY while `0799`, `0771`, and `0713` (Slices 5–8) run.

**2026-12-07 (post HAC #644, #652–#667 `e5ee26ef5` & COH #153 `d64ba5740`):** Thirteen HAC PRs and Coherence `#153`
(`0530` `experimental/` split) merged cleanly (`0386`, `0798`, `0797`, `0799`, `0771`, `0772`, `0795`, `0801`, `0803`
[HAC half], plus `0713` Slices 4–10); harness fixes `0804` (`main_ci_check.py` topological tie-break) and `0805`
(`post_merge_prune.py` preserving unmerged `/calibrated` branches) landed; false-positive `0806` (`schedule`
`47835136401` capacity cancels on `e5ee26ef`) was scrapped; and fifth-merge audit
`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md` logged `0807`–`0812`.

---

## Key Milestones Completed (Beans 0080 – 0806)

1. **Holon Flow and Automation Engine**:
   - `0084`: Fixed CI check name collisions in review gates.
   - `0087`: Permitted autonomous PR creation in Holon flow stage 3.
   - `0089`: Auto-routed all flow stages through Holon Coherence proxy for token deduplication and caching.
   - `0093`: Atomic ledger locking with exponential backoff and `flock`.
   - `0094`: Checkpoint schema versioning and automated state migration.
2. **Action Knowledge Base and Wisdom (Bean 0052 / PR #78)**:
   - Full integration of the SQLite FTS5 inverted index over the canonical `executions.jsonl` ledger (the auxiliary
     `actions.jsonl` was later retired by Bean 0123).
   - Pre-action wisdom consult (`holon consult`) across intent, planning, execution, and review stages.
   - Statistical Wilson score promotion ladder and deterministic failure veto engine.
3. **Multi-Agent Review Loop and Hygiene (PR #52)**:
   - `0099`: Write-capable children and nested Prettier formatting guards.
   - `0103`: Implemented `clean-workspace` skill and Python automation (`clean_workspace.py`) covering worktrees,
     branches, orphan directories, `.subagent/` review caches, and `todo/` scratchpads.
   - Passed 100% unanimous 3/3 ensemble consensus approval on PR #52.
4. **Agent Container Modernisation and Buildx Bake Integration (Beans 0112 and 0114 / PR #80)**:
   - Upgraded all container images (`@anthropic-ai/claude-code@2.1.302`, `@openai/codex@0.163.0`,
     `@google/gemini-cli@0.64.0`, `opencode-ai@1.19.3`, `@earendil-works/pi-coding-agent@1.3.0`).
   - Added hardened writable tmpfs overlays for Antigravity and Codex session logs and caches.
   - Fully automated Buildx Bake builds across all 8 role/orchestrator images with layer caching.
5. **Ecosystem Build and Installation Automation (Bean 0117)**:
   - Implemented `install-holon` and `install-coherence` skills (`.agents/skills/install_holon/SKILL.md`,
     `.agents/skills/install_coherence/SKILL.md`) and companion Python orchestrators (`install_holon.py`,
     `install_coherence.py`).
   - Automates building Docker images via Buildx Bake and installing/updating `holon` and `holon-coherence` via
     `uv tool install`.
6. **Native Review Loop and Metrics Alignment (Beans 0115 and 0118 / PR #23 & PR #81)**:
   - `0115`: Stripped all emojis from `holon-coherence metrics` terminal table and aligned colon spacing at column 31.
     Raised PR #23 on `holon-coherence`, passed 3-agent ensemble review.
   - `0118`: Implemented explicit native `holon review-loop` CLI step (Stage 4) in `holon-agentic-coder`. Raised PR #81,
     resolved findings in iteration 1, passed 3-agent ensemble review, and completed Stage 5 calibration.
7. **Makefile Alignment, PR Metadata, and Ledger Enhancements (Beans 0116, 0113, 0119, 0109 / PR #25 & PR #82)**:
   - `0116`: Added `build-images` alias, `tools`, and `lint` targets in `holon-coherence` (PR #25); added `build-image`
     alias in `holon-agentic-coder` (PR #82).
   - `0109`: Automated conventional commit PR titles (`feat(...)`, `fix(...)`) and structured Markdown bodies with
     Summary, Changes, and Beans.
   - `0119`: Dual-posting review consensus (top-level comment + official review) with HTTP 422 author self-approval
     fallback.
   - `0113`: Granular action logging in `executions.jsonl` recording evaluations, findings, resolver triggers, and
     consensus posting.
8. **Decoupled Architecture and Canonical 3-Ledger Consolidation (Beans 0122 and 0123 / PR #85)**:
   - Purged all harness-specific metadata paths (`.beans/`, `todo/`, `.agents/`) from target repositories.
   - Retired auxiliary `actions.jsonl` ledger; interleaved all discrete micro-actions (`entry_type: 'action'`) and run
     summaries (`entry_type: 'summary'`) inside `executions.jsonl` under `LedgerLock`.
   - Codified harness isolation, test execution constraints (strictly `uv run pytest`), and ledger invariants across
     ecosystem instructions.
9. **Unified Git Abstraction, Unprivileged Containers, and Hardened Locking (Beans 0124 – 0127 / PR #86)**:
   - `0124`: Implemented unified Git abstraction in `sandbox_executor.git` with custom exceptions and strict stderr
     diagnostics.
   - `0125`: Australian English spelling hygiene across documentation and codebase comments.
   - `0126`: Enforced unprivileged Docker execution via `--cap-drop=ALL` with selective capability drops.
   - `0127`: Hardened `LedgerLock` concurrency file locking with exponential backoff and timeouts.
10. **Documentation Gap Remediation and Container `gh` Availability (Beans 0128 and 0131 / PR #87 & PR #88)**:
    - `0128`: Closed documentation drift across `holon-agentic-coder` (PR #87) and the harness, so flow stage, ledger,
      and worktree instructions match the implemented behaviour.
    - `0131`: Installed the GitHub CLI into `holon-base` so every agent image and the Stage 4 review-loop container can
      post consensus reviews, plus container availability tests (PR #88, Stage 5 calibrated).
11. **Proxy Cold-Start Readiness and Agent Runner Tests (Bean 0130 / holon-coherence PR #26)**:
    - Replaced the fixed-sleep readiness probe with HTTP readiness polling, deduplicated the proxy `chmod` handling,
      routed readiness probes around the proxy, and added agent runner integration tests.
    - Traversed all 5 Holon flow stages and passed unanimous 3/3 ensemble consensus at iteration 4; residual nits were
      deferred to Beans 0132 and 0133 instead of being dropped.
12. **Ecosystem install refresh and flow-integrity audit (2026-10-22)**:
    - Rebuilt all nine container images via Buildx Bake and reinstalled `holon` / `holon-coherence` editable from
      `origin/main` (`holon-agentic-coder` `3bef6f7`, `holon-coherence` `29b7e50`).
    - Attempted the three remaining beans through the Holon flow and recorded why they could not complete: Bean 0134
      (the unified `holon flow` runner dispatches no role agent and opened the now-closed empty PR #89), Bean 0135
      (mergeability verdict fabricated from a missing ref), and a full inventory of unusable agent runners.
    - Logged Beans 0137-0140 against the root causes: hard-coded default runner, single-response artifact authoring,
      absent turn/stage budgets, and an undisclosed sandbox output ceiling. Declared `maxTokens` explicitly in the host
      pi config so the cap is visible.
    - Contained the credential leak in CLI command echoes (Bean 0136): token rotated, old value verified rejected.

13. **Five-stage flow cycle on every runner-blocked bean (2026-10-23 to 2026-10-26)**:
    - All seven PRs were driven with the `claude-agent` runner (`claude-opus-5-5`) through intent, plan, execute, the
      3-agent review loop and Stage 5 calibration. Every consensus review was posted; merging stayed with the
      maintainer.
    - `0135` (#91): a missing branch ref reports `MISSING_REF`, not a false conflict.
    - `0129` + `0133` (holon-coherence #27): mitmweb inspector, plus a monotonic proxy readiness deadline.
    - `0132` (#90): Stage 4/5 `ACT-*` rows in `executions.jsonl`, plus a calibration success gate.
    - `0137` (#93): the runner is inherited from the harness, with a pre-flight credential probe.
    - `0136` (#96, superseding #92 after a plan-ID collision): canonical redaction module; credentials off the docker
      argv through a 0600 env-file; `redact_cli_error`; URL-message fuzz tests.
    - `0134` (#95): `holon flow` dispatches role agents. Empty diffs are refused fail-closed, unmeasured tests are never
      counted as a pass, and tests have a `gh` write guard.
    - `0138` + `0139` + `0140` (#94): incremental artefacts, turn/stage budgets handed to every container, an explicit
      model envelope, a unified `holon doctor`, a validated `models.json` loader, and malformed-config and UTF-8
      hardening.
    - Every calibration report read its predicted metrics from the wrong `plans.jsonl` row. Each got an annotation
      commit (Bean 0146 has the table).

14. **First claude-agent `holon flow` runs and the defects they surfaced (2026-10-26)**:
    - The claude runner fix (Bean 0143) was rebased onto `main`, installed as `holon` and baked into
      `holon/agent-claude`. Role containers run the image's code, not the host install.
    - Bean 0151 reached a sound plan (EV 19.82). Stage 3 then fabricated two placeholder sub-intents and halted for a
      human (Bean 0159). Maintainer decision: no stage before merge may halt for human review.
    - Bean 0159 ran intent -> plan -> execute -> review -> calibrate (PR #97). On the way it hit the following:
      - Bean 0157: the mitmproxy sidecar auto-starts because its image exists, and role containers cannot reach it.
      - Bean 0158: every run reorders `intents.jsonl`, which also breaks Stage 4 checkout.
      - Bean 0160: CI polling consumes review iterations and is then reported as test failures.
      - Bean 0144: the native review loop posted a fabricated "3-Agent Ensemble" approval to GitHub.
      - Bean 0162: Stage 5 commits a report that fails the `hygiene` check.
    - PR #97 then went through the real harness `pr-review-loop` (3 blind reviewers plus a resolver per iteration). Nine
      iterations applied ledger, design, test-coverage and parser fixes. Decomposed-child aggregation was deferred to
      Bean 0161.

15. **Bean 0159 merged via PR #97 after a 33-iteration harness review loop (2026-10-27)**:
    - The intent's entropy budget now reaches the executor. Sub-intents are never invented, and Stage 3 never halts for
      a human. Decomposed children run autonomously, with a depth cap and `{parent}--{n}-{slug}` branches.
    - The review loop found one Important defect late (child branches colliding when created in the same second). It
      also moved the suite-rerunning canary out of the unit job, bringing macOS unit back under 10 minutes, and swept
      the code with mutation testing until none survived.
    - It did not converge. The diff grew about 3x under review, and Nits never reached zero across three fresh
      reviewers. The maintainer merged at iteration 33 with a final COMMENT review. Residual work is in Beans 0169
      (Nits) and 0170 (loop convergence).
    - Also merged: PR #98 (Bean 0165, restoring PR #88's unpushed review ledger rows).
16. **Faster CI tests via the full flow (Bean 0168 / PR #99, 2026-10-28)**:
    - pytest-xdist, hermetic test git and per-worker template repositories: CI pytest time 2.5x faster on macOS, 2.0x on
      ubuntu and 1.6x for Workspace survival. Also closed Bean 0167 (deterministic turn-supervisor test, hostile
      `core.hooksPath`).
17. **Real, fail-closed Stage 4 review (Bean 0144 / PRs #100, #101, #102, 2026-10-28)**:
    - PR-number targets resolve to the head branch and SHA; clone, diff and post failures never approve.
      `review_ensemble.py` runs N independent reviewers with strict trailers and unanimity. Stage 4 is decided only by
      that ensemble plus mergeable and green CI; the fabricated report is gone.
    - The planner's first attempt split the intent into three dependent sub-intents that could not build on each other
      (Bean 0161). It was re-run as three sequential root flows; the split run's branches stay on `origin` for audit.
18. **Claude permission bypass, prompt rules, entropy/EV docs, fuzz test fix, Stage 3 code salvage, and CI timing gate
    (Beans 0143, 0178, 0164, 0154, 0171, 0163 / PRs #104–#109, 2026-10-29)**:
    - `0143` (#104, `cc4bf1b`): Claude runner passes
      `--allow-dangerously-skip-permissions --permission-mode bypassPermissions` as CLI parameters and renders planner
      placeholders in a single regex pass; `holon`, `holon-coherence` and all agent images were rebuilt from `main`.
    - `0178` (#105, `c9825b8`): planner and executor prompt templates request repeated test runs only for performance
      work under `pytest-xdist` (`-n auto --dist worksteal`) and instruct executors to commit step by step.
    - `0164` (#106, `956b4fd`): added plain-language entropy and Expected Value documentation in
      `docs/metrics-explained.md` linked from `docs/metrics.md`.
    - `0154` (#107, `81a12ee`): fixed the flaky URL delimiter fuzz leak check so random `--env-file` temporary paths
      cannot trigger false-positive secret leak failures.
    - `0171` (#108, `c7dfd5e`): Stage 3 failure and budget-breach salvage now commits partial code changes to the
      execution branch, emits a redacted format-patch on a refused push (with size caps and
      private-key/credential/env-file exclusions), and resumes Stage 3 from `failed_partial_head`.
    - `0163` (`holon-agentic-coder` half, #109, `993b686`): added the CI timing regression gate across all workflow jobs
      (rolling-median baseline, per-test offender reporting, hard ceiling, and auditable override).
19. **holon-coherence flows and the architecture research (Beans 0145, 0163, 0184, 0177, 2026-10-29)**:
    - `0145` (holon-coherence #28, `0547eb4`): pinned holon-coherence to Python 3.13.
    - `0163` (`holon-coherence` half, #30, `6d9dae7`): CI timing regression gate on every holon-coherence workflow; with
      #109 this closes Bean 0163.
    - `0184` (holon-coherence #32, `cefebe3`): fixed the residual #30 review findings (blank `--pr-number`,
      range-checked `--baseline-count` and `--test-limit`); the claimed `issues: read` Important was refuted with
      evidence.
    - `0177` (research, no target code): measured the hot spots in both targets and spawned Beans 0185-0209 with a
      migration order: lint gates, move-only splits, then parallel decomposition lanes.
20. **Nested sub-intent docs and pure-append ledgers (Beans 0180, 0158, 0210 / PRs #103, #110, #111, #113, 2026-10-29 to
    2026-10-30)**:
    - `0180` (#103, `e187393`, hand-authored docs): sub-intent branches nest under their deciding plan. Flow PR #110
      (`85ef122`) then documented the five maintainer rulings: merge into the deciding plan or execution branch,
      automatic nested PRs, distinct sibling slugs, keep `deciding_branch`, and review-decided splits under the plan or
      execution. Flow PR #113 (`0210`, `760ee87`, 5 review iterations, calibrated) applied those rulings to the
      remaining five documents (`agent_design.md`, `architecture.md`, `faq.md`, `safety.md`,
      `planning_architecture_specification.md`) plus `planning_and_evaluation.md`.
    - `0158` (#111, `8c9ff4d`): every ledger write is a pure append guarded by a fail-closed prefix check; conflict
      detection no longer mistakes the `|||||||` inside an `intents.jsonl` row for a conflict marker, so flows stop
      reordering `intents.jsonl` (resolving milestone 14's defect).
21. **Calibration Prettier Hygiene, Timing-Gate Composite Actions, and Complexity Gate (Beans 0162, 0202, 0209, 0211,
    0186 / HAC PRs #112, #114 and Coherence PRs #33, #34, #35, 2026-10-30)**:
    - `0162` (HAC #112, `d1bdf6b`): Stage 5 calibration report matches repository Prettier formatting and passes CI
      hygiene cleanly.
    - `0202` (HAC #114, `6370428`) + `0209` (Coherence #34, `a6912ac`): deduplicated CI timing gate steps into shared
      local `.github/actions/ci-timing-gate/action.yml` composite actions across all workflow jobs.
    - `0211` (Coherence #33, `e475e6d`): updated A/B test documentation recipes for background proxy startup and
      combined pass metrics.
    - `0186` (Coherence #35, `f7e4aa6`): enforced Ruff complexity gates (C901, PLR0911-PLR0915) with an inline `# noqa`
      baseline and monotonic ratchet pytest, unblocking 0203, 0204, 0207, and 0208.
22. **HAC Complexity Gate, Coherence Command Self-Registration, and Beads Adoption Design (Beans 0185, 0203, 0156 / HAC
    PR #115 & Coherence PR #36, 2026-10-30)**:
    - `0185` (HAC #115, `0e71262`): enforced Ruff complexity gates (C901, PLR0911-PLR0915) on holon-agentic-coder with
      frozen 91-entry inline noqa baseline, PGH004 guard against bare `# noqa`, and swap-rejection test; first
      calibration report to pass Prettier with no follow-up commit.
    - `0203` (Coherence #36, `3af551d`): refactored command modules to self-register parsers and handlers, removed
      `_dispatch.py` `sys.modules` locator in favor of explicit `*_fn` dependency injection, split `test_cli.py` (327
      tests), passed 3/3 ensemble consensus review, completed Stage 5 calibration, and merged as `72c8d36`.
    - `0156` (research): evaluated beads (`bd`, v1.3.2, Dolt-backed) for target-native issue tracking. Mapped 213
      existing beans, recommended per-target trackers (`hac-` and `hcoh-`), offline `refs/dolt/data` sync, migrating ~47
      open beans, and freezing closed history in the read-only harness. Spawned Beans 0214-0218 and codified
      `FLOW_PR_DRIVER.md`.
23. **Stage 4 Role Container Review Dispatch, and Coherence Proxy Package Decomposition (Beans 0179, 0204 / HAC PR #116
    & Coherence PR #37, 2026-10-30)**:
    - `0179` (HAC #116, `b746408`): routed Stage 4 reviewer turns through the `review-loop` role container via
      `_dispatch_role()`, eliminating host-side agent execution while preserving append-only ledger provenance; passed
      3/3 unanimous ensemble consensus review and completed Stage 5 calibration (`4f119cd`, EV predicted 68.62 / actual
      78.04, $\Delta\text{EV} = +9.42$).
    - `0204` (Coherence #37, `9b001c3`): decomposed monolithic `mitm_addon.py` (2,348 lines) into modular `proxy/`
      package by concern (`scrubbing.py`, `wire_log.py`, `timing.py`, `metrics.py`, `routing.py`, `dashboard.py`,
      `normalise/anthropic.py`, `translation/gemini_openai.py`, and `addon.py`), preserving backwards-compatibility
      re-exports; passed 3/3 unanimous ensemble consensus review and completed Stage 5 calibration.
24. **HAC CLI Modular Package Decomposition (Bean 0188 / HAC PR #117, 2026-10-30)**:
    - `0188` (HAC #117, `76fe3ea`): split monolithic `cli.py` (2,185 lines) into a modular `cli/` package of
      self-registering command modules under `sandbox_executor/cli/commands/`, unblocking concurrent CLI maintenance and
      option refactoring; passed 3/3 unanimous approval and completed Stage 5 calibration (`1424a26`).
25. **Hermetic Index Test Guard and Coherence Addon Hook Pipeline Decomposition (Beans 0150, 0205 / HAC PR #118 &
    Coherence PR #38, 2026-10-30)**:
    - `0150` (HAC #118, `e8e9a5d`): eliminated hermeticity leaks where flow tests mutated the real checkout index
      (`holon-knowledge/.index/action_index.db`) and guarded `.git` from sandbox mutations; passed 3/3 unanimous
      consensus review, completed Stage 5 calibration (`09ba249`), and merged into `main`.
    - `0205` (Coherence #38, `e3dcc1a`): decomposed `MitmproxyAddon.request` (209 lines, CC 65) and `response` (187
      lines, CC 43) hooks into an ordered step pipeline under `proxy/steps/`; passed 3/3 unanimous ensemble consensus
      review, completed Stage 5 calibration (`6a6ec15`), and merged into `main`.
26. **Mandatory CLI Agent & Model Options and Coherence Dedicated Provider Modules (Beans 0219, 0206 / HAC PR #119 &
    Coherence PR #39, 2026-10-31)**:
    - `0219` (HAC #119, `0bb1615`): made `--agent` and `--model` mandatory CLI options across all `holon` commands
      (`flow`, `intent`, `plan`, `execute`, `review`, `calibrate`), eliminating silent fallback defaults to deprecated
      or unavailable model tiers; passed 3/3 unanimous ensemble consensus review, completed Stage 5 calibration
      (`4f20f01`), and merged into `main`.
    - `0206` (Coherence #39, `ca43eb9`): decomposed wire format handling into dedicated provider modules under
      `proxy/providers/` (`base.py`, `anthropic.py`, `openai.py`, `gemini.py`, `translation.py`) conforming to
      `ProviderFormat` protocol; passed 3/3 unanimous ensemble consensus review, completed Stage 5 calibration
      (`45ff23d`), and merged into `main`.
27. **Platform-Agnostic Review Terminology and Coherence A/B & Metrics Domain Decomposition (Beans 0220, 0207 / HAC PR
    #120 & Coherence PR #40, 2026-10-31)**:
    - `0220` (HAC #120, `922289f`): removed GitHub-specific PR wording across CLI help, engine logging, consensus report
      generator, and prompt templates, standardizing on platform-agnostic terms like 'Review Loop' and 'Change Diff';
      passed 3/3 unanimous ensemble consensus review, completed Stage 5 calibration (`8d5e57d`), and merged into `main`.
    - `0207` (Coherence #40, `d6f1655`): moved A/B evaluation and offline metrics aggregation domain logic out of CLI
      command handlers into dedicated domain packages `ab_testing/` and `metrics/`; passed 3/3 unanimous ensemble
      consensus review, completed Stage 5 calibration (`ffd6c9e`), and merged into `main`.
28. **Engine/Skill Review-Loop Standardisation, Engine-Owned Single-Shot Loop, Native Stage 4 Resolver, 1-Hour Default
    Turn Timeout, 2-Hour Review Iteration Budget, Post-Review CI Gating, Resolver CI Repair, Continuous Learning
    Commits, and Resolver Execution / Fail-Closed Verification (Beans 0221, 0228, 0229, 0232, 0237, 0235, 0238, 0239,
    0240 / HAC PRs #123–#131, 2026-11-05 to 2026-11-06)**:
    - `0221` axes 1-3 (HAC #123, `43f990a`): unified the consensus review comment template across the harness
      `pr-review-loop` skill and `sandbox_executor.review_report`, `review_loop.template.md`, and `scaffold.py`; passed
      3/3 consensus review, calibrated (`c680406`, $\Delta\text{EV} = +34.21$), and merged into `main`.
    - `0228` (HAC #124, `bfecf0f`): made the flow engine the sole owner of the 25-iteration review budget and
      checkpointed counter, dispatching single-shot review containers with a separate `--iteration` label; passed 3/3
      consensus review, calibrated (`9be1724`, $\Delta\text{EV} = +17.68$), and merged into `main`.
    - `0229` (HAC #125, `baf3f8c`): implemented the native Stage 4 resolver inside the review loop (review and resolve
      per engine iteration, `applied`/`rejected` dispositions in `executions.jsonl`, 3-iteration `no-convergence` guard,
      single exit posting), closing all five standardisation axes of `0221`; passed 3/3 consensus review, calibrated
      (`eb3302f`), and merged into `main`.
    - `0232` (HAC #126, `0f80271`): bumped `DEFAULT_TURN_SECONDS` from 300.0 s to 3600.0 s (1 hour) in
      `sandbox_executor.budgets` alongside unit/CLI tests and documentation; traversed all 5 stages hands-free (1 review
      iteration, calibrated $\Delta\text{EV} = +4.64$) and merged into `main`.
    - `0237` (HAC #127, `6b9264c`): increased `StageBudgets.review_iteration` from 900.0 s (15 min) to 7200.0 s (120
      min) in `sandbox_executor.budgets` alongside unit and flow tests; traversed all 5 stages hands-free (calibrated
      $\Delta\text{EV} = +3.80$) and merged into `main`.
    - `0235` (HAC #128, `f8220eb`): made Stage 4 GitHub CI a post-review gate in `sandbox_executor.flow`, launching the
      reviewer ensemble immediately while CI runs in parallel and bypassing pending CI waits when reviewers object;
      traversed all 5 stages (calibrated $\Delta\text{EV} = +10.93$) and merged into `main`.
    - `0238` (HAC #129, `ecec262`): synthesised first-class `FindingRow` for `FIND-CI` in `sandbox_executor.flow` and
      updated `entrypoint/review_loop.py` so the resolver automatically repairs CI and test failures even when code
      reviewers approve; traversed all 5 stages (calibrated $\Delta\text{EV} = +11.52$) and merged into `main`.
    - `0239` (HAC #130, `1619cec`): added `_commit_stage5_promoted_artifacts()` in `flow.py` to stage and commit
      promoted `holon-knowledge/kb/` and `holon-knowledge/wisdom/` files to `/calibrated` and fast-forward into the PR
      head branch and diff; traversed all 5 stages hands-free and merged into `main`.
    - `0240` (HAC #131, `3c752e6`): constructed runner CLI command list via `runner.build_command()` before invoking
      `run_turn(cmd, cwd=repo_dir)` in `entrypoint/review_loop.py` to fix `TypeError`, and enforced fail-closed
      verification defaults (`lint_passed`/`tests_passed` default to `False`); traversed all 5 stages and merged into
      `main`.
29. **Immutable KB/WB Facts, Worktree Auto-Provisioning & Validation, Persistent Review Sandbox, Prompt Complexity
    Rules, Executor GitRepository Adapter, Globally Unique Stage IDs, `flow/` Package Split, Pinned Container `uv`,
    Dual-EV Calibration, Main Worktree Guard, Resolver Commit Normalisation, All-Branch CI, and Plan-Owned Decomposition
    (Beans 0242, 0244, 0245, 0247–0251, 0236, 0243, 0201, 0241, 0195, 0233, 0149, 0254, 0258, 0257, 0259, 0256, 0266,
    0268, 0161 / HAC PRs #132–#151, #153, #154, #158, 2026-11-06 to 2026-11-10)**:
    - `0242` (#132, `d932d48`), `0244` (#133, `2a56a89`), `0245` (#134, `4113f0d`), `0247` (#135), `0248` (#136), `0249`
      (#137), `0251` (#138), `0236` (#139, `d0c1334`, single consensus review post), `0250` (#140, `be6cd7b`, reviewer
      failure observability), and `0243` (#141, `e130dfb`, zero harness bean references) all traversed the 5-stage flow
      and merged.
    - `0201` (#142, `e10b4d4`): planner, executor, and reviewer prompts carry the module-layout, complexity,
      and >1,000-line growth rules (calibrated $\Delta\text{EV} = +6.27$).
    - `0241` (#143, `a17a854`): persisted the Stage 4 review loop sandbox volume across iterations with incremental git
      sync (calibrated $\Delta\text{EV} = +18.97$).
    - `0195` (#144, `cc2ed3e`): added `GitRepository` adapter in `sandbox_executor.git` and routed executor git calls
      through it (calibrated $\Delta\text{EV} = +7.10$).
    - `0233` (#145, `8b1e668`): fail-fast validation that `--target-worktree` and checkpoint `repo_dir` are attached git
      worktrees (calibrated $\Delta\text{EV} = +14.85$).
    - `0149` (#146, `4682449`): globally unique `P-...` and `E-...` stage IDs with 8-character hex disambiguators and
      ledger duplicate validation across concurrent intents.
    - `0254` (#147, `7258f61`): decomposed monolithic `flow.py` (6,159 lines) into the modular `sandbox_executor/flow/`
      package (`stages/`, `git_refs.py`, `ci_gate.py`, `review_consensus.py`, etc.) with AST-verified move-only parity
      and per-module size ratchets.
    - `0258` (#148, `b6cd9a6`): pinned `uv` 0.13.7 in `holon-base` with a build-time smoke check and made resolver
      check/container failures fail-closed in Stage 4.
    - `0257` (#149, `c554e8e`): implemented Dual Actual EV in Stage 5 calibration (`calibration_ev.py` and
      `calibration.py`), reporting both Intrinsic/Clean EV (`ev_clean`, without bugs) and Observed EV (`ev_with_bugs`,
      with bugs included) plus `bug_ev_drag` (predicted EV `+6.24`, Clean EV `+6.07` / $\Delta\text{EV}_{\text{clean}} =
      -0.17$, Observed EV `-2.43`, Bug EV Drag `+8.50`).
    - `0259` (#150, `8000794`): `holon flow` now runs a `main` target in a dedicated `flow-<slug>` worktree off
      `origin/main`, never mutating the `main` worktree, and refuses default-branch checkpoints and direct stage
      commands.
    - `0256` (#151, `61796c6`): resolver captures `pre_resolver_head` before `_run_resolver_agent` and soft-resets any
      local agent commits in `_commit_and_push_resolution`, ensuring pre-push verification, canonical review trailers,
      and git push are never skipped (calibrated $\Delta\text{EV} = +0.53$).
    - `0266` (#153, `fe3b540`): the six CI workflows run on pull requests into any base branch so stacked sub-intent PRs
      are tested (calibrated $\Delta\text{EV} = +20.60$).
    - `0268` (#154, `b63fce7`): carried unmerged calibration reports into `main` in one pull request.
    - `0161` (#158, `14886b8`): the plan decides decomposition; children nest under and merge into the plan branch;
      combined integration PR reaches `main`.
30. **Sandbox Escape Revert, Honest Review Consensus, and Host-Worktree Mount Re-land (Beans 0272, 0273, 0262 / HAC PRs
    #159–#162, 2026-11-10 to 2026-11-11)**:
    - `0262` (#159, `80b844d`) merged on a false `APPROVED (3/3)` with an open critical sandbox escape; `0272` (#160,
      `2faa325`) reverted it.
    - `0273` (#161, `7837fa4`): consensus comes only from the reviewers' returned verdicts; adjudication suppression
      applies to nits only; the posted review is exact; evidence is required to reject an important or higher finding.
    - `0262` (#162, `dd00fb9`): host worktree mounted into the role containers with the git directory's `worktrees/`
      area read-only; unanimous 3/3 with zero findings at iteration 16, CI 11/11 green.
31. **Stage 5 Calibration Freshness, Harness Test Isolation, Lockfile and Sleep Fixes, and Measured Test Pass Rate
    (Beans 0267, 0290, 0292, 0293, 0294, 0295 / HAC PRs #186–#190, 2026-11-12 to 2026-11-13)**:
    - `0290` (harness, no PR): the flow wrapper exports the Claude auth route from `CLAUDE_CODE_OAUTH_TOKEN` or the
      secrets file, or stops before dispatch naming what is missing.
    - `0292` (#186, `9f2187e`): a red CI check, including a timing gate, blocks the approval and the merge-ready report
      on the final head.
    - `0293` (#188, `54bfd55`): tests that patch `time.sleep` patch only the module under test, so unrelated
      subprocesses cannot trip them.
    - `0294` (#190, `efff3ed`): the committed `uv.lock` matches the project and container Python, so flows stop
      producing lockfile churn. Its calibration report predates the conflict merge, and Stage 5 stopped on the stale
      calibrated branch; Bean 0296 fixed it (PR #193).
    - `0295` (#189, `bde4934`): a rejected resolver diff is saved as a patch the host can read.
    - `0267` (#187, `7a8f086`): Stage 3 records a measured `test_pass_rate`, and the review loop measures tests itself
      when no CI registers. A hand edit outside the flow (`deb5026`, explicit maintainer instruction) fixed the CI wait
      tests' head lookup.
32. **Stage 5 Calibration Rebuild and Review-Loop Posting Honesty (Beans 0260, 0296 / HAC PRs #192–#193, 2026-11-13 to
    2026-11-14)**:
    - `0260` (#192, `3b6c3d7`): the review consensus is posted to the PR only on unanimous approval or when the review
      iteration budget is exhausted; halted iterations (failed verdict, infrastructure error, reviewer crash or timeout)
      stay local in the ledgers. Final review iteration APPROVED 3/3 at head `edb49fd` (predicted EV 50.68, actual
      61.89, calibration delta +11.21).
    - `0296` (#193, `291727e`, merged 2026-11-14): Stage 5 deletes and rebuilds a stale `calibrated` branch that holds
      only the flow's own calibration commits, logs what it replaced, and still fails loudly on foreign commits; the
      final report names the head the calibration report covers. The report covers `cb55140`, not the merged head
      `0e183d8`, which is why Bean 0297 was logged.
    - New: `0297` (todo, P1): Stage 5 reruns automatically when the pull request head moves after calibration, so the
      merged head carries a current report.
33. **Beads pilot and the dev-env wave (Bean 0214 / PR #204, Beans 0291, 0302 – 0315, 2026-11-13 to 2026-11-17)**:
    - `0214` (PR #204, `d09df71`, merged 2026-11-17): `bd` (beads) is piloted inside holon-agentic-coder, pinned in the
      role images, with `hac-` ids and agent guidance for `bd ready`, `--claim` and `bd close`. The 0147 hac half was
      already done on `main` (PR #199). Calibration: expected value predicted 39.65, actual 62.59. The `bd` tarball
      digest pin was left as a follow-up patch.
    - `0291` (completed 2026-11-13): a failed Stage 4 reviewer logs its runner stderr and a real stop reason instead of
      `unknown`.
    - `0302` – `0307` (2026-11-16 to 2026-11-17, dev-env harness): GNU Stow for dotfiles, a host interactive wizard for
      dotfile merge and variants, curl-only bootstrap, uv as a standard toolset package, and a reset of dotfiles, tmux
      and nvim to factory defaults.
    - `0308` – `0315` (2026-11-17, dev-env harness): robust Conda and Ansible detection, collection skips with a
      side-by-side diff, the Node 26 LTS default, Ansible symlink syntax fix, nvm ahead of Homebrew in fish PATH,
      centralised package versions, a single Python prompt, and a reset to pure OS defaults with modular shell snippets.
    - New: `0316` (todo, P1): the macOS unit CI timing gate trips on runner noise and blocks Stage 5. `0317` (todo, P2):
      a GitHub Projects kanban board fed by beads issues.
34. **Stage 5 reruns when the pull request head moves after calibration, and the dev-env wave closes (Bean 0297 / HAC PR
    #203, Beans 0320, 0324, 0326, 2026-11-18)**:
    - `0297` (PR #203, `d5fbd14`, merged 2026-11-18): a calibration report is rechecked against the pull request head,
      and Stage 5 reruns automatically when the head has moved, so the merged head carries a current report. Review
      approved 3/3 at iteration 4. Calibration: expected value predicted 19.15, actual 47.23 (delta +28.08). The PR
      merged with two iteration-3 nits open; they are carried by `0323`.
    - `0320` (dev-env PR #21, `ba7204c`), `0324` (dev-env PR #22, `1063b69`) and `0326` (dev-env PR #24, `b576654`)
      completed. `0325` (corporate proxy SSL certificates for Ansible Galaxy and Conda) was scrapped.
    - New: `0323` (todo, P1): a resolver turn that crashes records its findings as rejected, and a resume never
      adjudicates them. The carried PR #203 nits are part of its action.
35. **The macOS timing gate compares against the base branch, and the dev-env wave completes (Bean 0316 / HAC PR #205,
    Beans 0327 – 0330 and 0332, 2026-11-18 to 2026-11-19)**:
    - `0316` (PR #205, `3d10c28`, merged 2026-11-19): the `unit (macos-latest)` timing gate compares the pull request's
      test step with the base branch's time on the same runner class, under a 600 s ceiling, instead of a fixed 300 s
      budget. A timing failure on a head that adds only ledger, plan and knowledge-base files gets one automatic rerun
      of the failed job before the approval or the final-head check is withdrawn. Review approved 3/3 at iteration 3.
      Calibration: expected value predicted 34.25, actual 60.61 (delta +26.36). The PR also changed
      `flow_module_budgets.json`, outside the bean's stated scope.
    - `0327` (dev-env PR #25), `0328` (dev-env PR #26), `0329` (dev-env PR #27, `12e4831`) and `0330` (dev-env PR #28)
      completed: Neovim through Homebrew with Ansible run in CI, Neovim plugins, seamless tmux navigation, the Homebrew
      Go toolchain, the tmux Stow package moved to `~/.tmux.conf`, and markdownlint installed on Neovim startup.
    - `0332` (dev-env PR #29, `4aeb1c2`, merged 2026-11-19): the Ansible `node` role folds
      `/usr/local/share/ca-certificates` into `~/.config/node/node-extra-ca.pem`, and the managed shells export
      `NODE_EXTRA_CA_CERTS` when that file exists.
    - Tooling: `holon` and its images were reinstalled from `main` at `3d10c28`; `holon-coherence` was not rebuilt.
    - New: `0331` (in progress, P1): each `--allow-overlap` resume moves the plan tip, so Stage 3 partial work is never
      continued. Its harness half is done; the target half was unblocked by the Bean 0321 merge on 2026-11-20.
36. **Short flow branch names: runner tickers, derived model codes, no hex, plans keyed by intent (Bean 0321 / HAC PR
    #206, 2026-11-20)**:
    - `0321` (PR #206, `cac463b`, merged 2026-11-20): flow branches drop the hex and use the runner tickers (`CLA`,
      `ANA`, `PIA`) and derived model codes (`P-{epoch}-CLA-CS5.5`). Plan and calibration files follow the branch name
      under `plans/{intent}/`, with a one-off migration, and slugs are capped at 32 characters. Review approved 3/3 at
      iteration 4. Calibration: expected value predicted 33.50, actual -37.51. The stray pushed branch
      `E-1795130302-4856d0ac` (no ledger row) was deleted; this flow's calibration report still sits at the flat
      `plans/` path and needs moving by a later flow.
    - New: `0335` (todo, P2): a Stage 3 resume ignores commits added to the execution branch tip. `0336` (todo, P2): a
      Stage 4 review container leaves the shared flow worktree on a detached HEAD.
37. **New tmux panes and windows open in the current directory (Bean 0334 / dev-env PR #30, 2026-11-20)**:
    - `0334` (dev-env PR #30, `2a157c4`): `"`, `%` and `c` bind with `-c "#{pane_current_path}"` in
      `dotfiles/tmux/.tmux.conf`. Audit on 2026-11-20 of the other active beans found none solved; partly done and
      stale-blocker beans (0152, 0155, 0190, 0191, 0194, 0197, 0213, 0234, 0246) gained an Audit note.

38. **A resolver crash no longer records findings as rejected, and a resume adjudicates them first (Bean 0323 / HAC PR
    #207, 2026-11-20)**:
    - `0323` (PR #207, `d0b3e23`, merged 2026-11-20): a resolver turn that fails writes no `ACT-RES` rows and its
      findings stay open; a rejection requires a resolver-supplied reason; the checkpoint keeps a halted iteration's
      findings open, and a review resume sends them to the resolver before any new iteration. The PR carries correction
      rows for the two false PR #203 rows and disposes of the two nits PR #203 left open. Review approved 3/3 at
      iteration 3. Calibration: expected value predicted 61.85, actual 77.72 (delta +15.87). Stage 5 was first blocked
      by a macOS timing-gate miss and resumed green after a job rerun.
    - New: `0337` (todo, P1): a flow refused at Stage 3 admission counts as in flight, so two waiting flows can block
      each other.
39. **Stage 3 resume keeps partial work and the branch tip (Beans 0331 and 0335 / HAC PR #208, 2026-11-20)**:
    - `0331` (PR #208, `00fa535`, merged 2026-11-20): the `--allow-overlap` override is recorded once per plan, and a
      partial head that descends from any earlier plan tip is accepted, so Stage 3 partial work is continued. Review
      approved 3/3 at iteration 2. Calibration: expected value predicted 39.61, actual -19.01 (delta -58.62).
    - `0335` (PR #208): a resume continues from the execution branch tip when it descends from the recorded
      `partial_head`, keeping commits added after the failure, and an execution branch is not pushed before its ledger
      row exists.
40. **Blocked admission state (Bean 0337 / HAC PR #209, 2026-11-20)**:
    - `0337` (PR #209, `7dc0342`, merged 2026-11-20): a Stage 3 admission refusal for a touch-set overlap records a
      `blocked` admission state with `blocked_by` and `blocked_since`. Blocked flows are not in flight for anyone else's
      admission, and admission runs under a per-repository lock, oldest `blocked_since` first.
41. **Planner API-error handling (Bean 0283 / HAC PR #210, 2026-11-20)**:
    - `0283` (PR #210, `30d7c77`, merged 2026-11-20): the planner fails the stage on agent API error output instead of
      writing it as the plan, a failed plan attempt leaves no untracked plan file, and `payload_cleaner` leaves existing
      `cache_control` blocks alone and injects only consistent ones. Review approved 3/3 at iteration 1. Calibration:
      expected value predicted 53.40, actual 73.52 (delta +20.12).
42. **Plan refresh after an overlap wait (Bean 0338 / HAC PR #211, 2026-11-20)**:
    - `0338` (PR #211, `1610809`, merged 2026-11-20): a flow admitted after a blocked overlap wait merges `origin/main`
      into its plan branch before Stage 3 executes. Ledger-only conflicts are interleaved by `created_at`; any other
      conflict stops Stage 3 before dispatch with a resumable checkpoint, and the refreshed commit is recorded. Review
      approved 3/3 at iteration 2. Its calibration EV (44.16 predicted, -18.21 actual) is wrong because of Bean 0339.
43. **Review keeps the execution branch (Bean 0336 / HAC PR #212, 2026-11-20)**:
    - `0336` (PR #212, `b6e46e0b`, merged 2026-11-20): new `worktree_head.py` with `reattach_branch`/`restore_branch`,
      wired into the review stage and the review loop. The review restores the execution branch on exit and re-attaches
      a HEAD detached at the branch tip, instead of refusing the resolver. Review approved 3/3 at iteration 3.
      Calibration: expected value predicted 55.50, actual 71.68 (delta +16.18). First flow whose plan branch was
      refreshed onto `main` after an overlap wait, with no merge conflict.
44. **Calibration final outcome by time (Bean 0339 / HAC PR #213, 2026-11-20)**:
    - `0339` (PR #213, `a450005`, merged 2026-11-20): calibration orders a flow's summary rows by parsed `created_at`,
      with `ledger_revision` only as a tie-break, so a Stage 4 consensus row after a Stage 3 `sync_conflict` row is the
      final outcome. A `sync_conflict` that a later row supersedes is not a failure for the observed EV. The logic lives
      in a new `calibration_outcome.py` outside the flow package. Review approved 3/3 at iteration 2. Calibration:
      expected value predicted 52.10, actual 63.28 (delta +11.18).
45. **Module budgets frozen (Bean 0264 / HAC PR #214, 2026-11-20)**:
    - `0264` (PR #214, `bea601e`, merged 2026-11-20): the budgets move to `holon-config/hygiene/module_budgets.json`
      (default ceiling 200 lines; the 22 existing overrides copied unchanged). The budget configuration is frozen: any
      change fails `scripts/check_module_budgets.py` unless authorised by the intent's `module_budget_change` field or
      the maintainer-only `module-budget-change` PR label. Over-budget modules are split. Review approved 3/3 on
      re-review. Calibration: expected value predicted 36.32, actual 70.68 (delta +34.36). Bean 0340 is new: it revisits
      the default and overrides.
46. **Tests never write to the real worktree (Bean 0343 / HAC PR #215, 2026-11-20)**:
    - `0343` (PR #215, `c3c0471`, merged 2026-11-20): decomposition tests write under `tmp_path` through
      `tests/flow/decomposition_fakes.py`. `tests/holon_dir_guard.py`, hooked in `conftest.py`, fails the session on any
      write under `.holon/`. Rules in `docs/hermetic_testing.md`. Review approved 3/3 at iteration 2. Calibration:
      expected value predicted 46.57, actual 62.39 (delta +15.82).
47. **Promoted count is this run only (Bean 0342 / HAC PR #216, 2026-11-20)**:
    - `0342` (PR #216, `eaaabaa`, merged 2026-11-20): Stage 5 logs only the candidates this run newly promoted.
      Promotion skips already promoted candidates instead of re-evaluating them on every run. The new
      `flow/calibrate_promotion.py` keeps the promotion budgets unchanged. Review approved 3/3 at iteration 6.
      Calibration: expected value predicted 40.70, actual 53.52 (delta +12.82).
48. **Review report, review-loop rules, CI progress and ledger redaction (Beans 0261, 0213, 0234 and 0148 / HAC PR #220,
    2026-11-20)**:
    - `0261`: the evaluation line takes its subject from intent `title`, then `slug`, then the target, and no longer
      repeats the branch ref. `0213`: the native review-loop template carries the CONFLICTING/DIRTY gate, ledger-only
      fast resolution, increment-scoped reviews and pre-merge Stage 5 calibration. `0234`: CI wait logs check
      transitions and one final summary, with no heartbeat. `0148`: executor `error_context` redacts before truncation,
      with the wider secret classes. Merged as `9a5454bf`; calibration predicted EV 39.45, actual 59.09.
49. **Plans-ledger correction rows and predicted-metric selection (Bean 0146 / HAC PR #221, 2026-11-20)**:
    - `0146` (PR #221, `68ec164`, merged 2026-11-20): new `calibration_predicted.py` selects the predicted metrics for
      calibration (the highest-revision plans row, cross-checked against the plan's Overall table and the execution's
      `predicted_metrics`, with a warning on mismatch). `docs/ledger_schema.md` defines the plans correction row. Review
      approved 3/3 at iteration 1. Calibration: expected value predicted 41.85, actual 53.76 (delta +11.91).
50. **CI pipeline duration dashboard (Bean 0166 / HAC PR #223, 2026-11-21)**:
    - `0166` (PR #223, `6e93f5e`, merged 2026-11-21): `scripts/ci_durations.py` with the helper modules
      `ci_durations_api`, `_collect`, `_stats`, `_html` and `_svg`, and `.github/workflows/ci-durations.yml` (daily and
      `workflow_dispatch`) publish a self-contained HTML dashboard and JSON as an artifact plus a job summary. Covers
      `holon-agentic-coder` only; `holon-coherence` is not covered. Predicted EV 46.65, actual 62.09 (delta +15.44).
51. **Review ledger rows committed per iteration (Bean 0345 / HAC PR #224, 2026-11-21)**:
    - `0345` (PR #224, `c38a883`, merged 2026-11-21): new `review/ledger_commit.py` and `review/git_identity.py`. The
      review loop commits its executions ledger rows each iteration and before the conflict merge and Stage 5, so no
      ledger row is left uncommitted in the flow worktree. Review approved 3/3 at iteration 5. Calibration (predicted EV
      63.70, reported actual -7.11) is known wrong: it read the ledger at `95a45bc`, which held the earlier 'failed'
      review summary row but not the final approved row, still uncommitted; this PR closes that gap.
52. **Checkpoint and ledger ownership (Bean 0190 / HAC PR #219, 2026-11-21)**:
    - `0190` (PR #219, `df3b0d1`, merged 2026-11-21): `FlowCheckpoint` owns save, load, migrate and its path policy
      behind a `CheckpointStore` port; ledger reconciliation moves into the `ledger/` package as `LedgerReconciler`;
      container entrypoints stop importing the host flow engine for these. Plan and execution ran on `antigravity-agent`
      / `gemini-3.8-flash`. The review was resumed on `claude-agent` / `claude-opus-5-5` at the maintainer's request
      after an antigravity resolver defect. Consensus 3/3 APPROVED in iterations 13-19, never auto-posted because of the
      stale local test gate (Bean 0354); the approval was posted by hand as a PR comment. Stage 5 was run by hand with
      `holon calibrate` (report only): predicted EV 66.11, reported actual -9.11, which is misleading because it
      reflects the stalled review. The Stage 5 reconciliation and knowledge promotion did not run; follow-up Bean 0355.
53. **Unlimited stage and turn budgets (Bean 0172 / HAC PR #225, 2026-11-21)**:
    - `0172` (PR #225, `4811599`, merged 2026-11-21): an explicit `unlimited` sentinel for the stage budget variables
      and `HOLON_TURN_TIMEOUT_SECONDS`, distinct from unset (default). Internally `None`, never `inf`; the container env
      round-trips it; `holon doctor` and the flow summary show `unlimited`. Review approved 3/3 at iteration 2.
      Calibration: expected value predicted 41.00, actual 59.32 (delta +18.32).
54. **Admission uses actual PR files (Bean 0348 / HAC PR #226, 2026-11-21)**:
    - `0348` (PR #226, `3ee9c4e2`, merged 2026-11-21): Stage 3 admission compares an open PR by its actual changed
      files, not its declared touch set. A path absent on the base branch never overlaps a folder or wildcard entry, and
      the refusal lists the concrete overlapping files. Review approved 3/3 at iteration 3. Calibration: expected value
      predicted 43.32, actual 61.30 (delta +17.98).
55. **Ledger query and knowledge index decomposed (Bean 0199 / HAC PR #227, 2026-11-21)**:
    - `0199` (PR #227, `43d278cb`, merged 2026-11-21): `LedgerQuery` is built from composable filters in
      `ledger/query.py`, and `sync_ledger_incremental` splits into read, index and persist steps with the promotion
      rules as a table. Review approved 3/3 at iteration 1. Calibration: expected value predicted 37.20, actual 57.92
      (delta +20.72).
56. **Intent and plan stages decomposed (Bean 0193 / HAC PR #228, 2026-11-21)**:
    - `0193` (PR #228, `5fbd2d06`, merged 2026-11-21): the intent and plan stages split into per-stage modules
      (`flow/stages/intent.py`, `plan.py`, `decomposition.py`, `plan_decision.py`, `plan_support.py`,
      `stage_support.py`, `decomposition_summary.py`) and `flow/stage_conflict_resolution.py`;
      `validate_intent_questions` is a table of named checks; behaviour and messages unchanged. The first run skipped
      Stage 4: an antigravity run had saved `skip_review` into the checkpoint, so a resume went straight to Stage 5. The
      review was rerun on claude-opus-5-5 (3/3 approved at iteration 4) and recalibrated. Predicted EV 33.19, actual
      58.66 (delta +25.47). Bean 0356 fixes the checkpoint inheritance.
57. **Antigravity writable tmpfs and empty_diff excerpt (Bean 0349 / HAC PR #229, 2026-11-21)**:
    - `0349` (PR #229, `ccb7a6f`, merged 2026-11-21): `brain` and `conversations` are writable tmpfs overlays on the
      read-only Antigravity mount (shared helper `cli/antigravity_mounts.py`), so background-task wakeups survive;
      exit-0 `empty_diff` failures print a bounded, redacted excerpt of the agent output to stderr. Review and
      calibration were resumed on claude-agent / claude-opus-5-5 after the antigravity resolver failed. Calibration:
      expected value predicted 46.80, actual 54.94 (delta +8.14).
58. **Executor entrypoint `main` becomes an `ExecutionRun` (Bean 0196 / HAC PR #234, 2026-11-22)**:
    - `0196` (PR #234, `2ec094e`, merged 2026-11-21): `entrypoint/executor.py` (798-line `main`, CC 178) becomes the
      `entrypoint/executor/` package. `ExecutionRun` in `run.py` runs the named steps, and `main` parses arguments and
      calls `ExecutionRun(...).run()`. Child PRs #231, #232 and #233 landed first. Calibration: expected value predicted
      7.55, actual 47.72 (delta +40.17).
59. **ExecuteStage (Bean 0194 / HAC PR #236, 2026-11-22)**:
    - `0194` (PR #236, `b22258d`, merged 2026-11-22): `run_execute_stage` becomes `ExecuteStage` in
      `flow/stages/execute.py` with named steps (resume point, executor dispatch, empty-diff guard, partial salvage,
      execution record); `run_execute_stage` stays as a thin wrapper and behaviour is unchanged. Review approved 3/3.
      Calibration: expected value predicted 52.85, actual 67.22 (delta +14.37).
60. **Coherence ProxyLifecycle, checkpoint resume guard, gemini-agent removal, and dev-env Ghostty/Stow upgrades (Beans
    0208, 0341, 0322, 0344, 0346 / Coherence PR #42, HAC PRs #217 & #222, dev-env PRs #31 & #32, 2026-11-14 to
    2026-11-21)**:
    - `0208` (Coherence PR #42, `baf5c65`, merged 2026-11-14): `ProxyLifecycle` owns start-up, readiness and teardown
      (`container/lifecycle.py`), superseding closed PR #41. Consensus 3/3 at iter 5; EV predicted 8.05 / actual 8.45.
    - `0341` (HAC PR #217, `e80b00c`, merged 2026-11-20): `--from-stage` without `--checkpoint` discovers the slug's
      checkpoint (`checkpoint_discovery.py`), failed pre-stage runs never clobber an existing checkpoint
      (`resume_guard.py`), and resumed runs keep completed stages. Consensus 3/3 at iter 1; EV predicted 43.47 / actual
      59.47 (+16.00).
    - `0322` (HAC PR #222, `e2ba3c2`, merged 2026-11-21): completely removed `gemini-agent` runner, `agent-gemini`
      Docker target, and all `gemini` runner special-cases. Consensus 3/3; clean EV predicted 72.94 / actual 78.21
      (+5.27; observed -6.79 due to the stale Stage 4 local test gate, tracked in Bean 0354).
    - `0344` (dev-env PR #31, `0ba3e94`, merged 2026-11-20) and `0346` (dev-env PR #32, `d6b07de`, merged 2026-11-21):
      Ghostty and Warp casks / Linux APT tasks, Stow-managed Ghostty config, Zsh word-jump bindings (EV predicted 89.36
      / actual 91.04), and unioning repo `devenv_stow_packages` with stale `~/.config/dev-env/choices.yml` plus
      Ansible/Stow upgrade regression tests.
61. **Resolver turn budgets, foreground test prompts, and supervisor stall guard (Bean 0358 / HAC PRs #235 & #237,
    2026-11-22 to 2026-11-23)**:
    - `0358` Part 1 (HAC PR #235, `134e333`, merged 2026-11-22): `_run_resolver_agent` in `entrypoint/review_loop.py`
      loads `load_budgets(os.environ).turn` and passes `turn_budgets` to `run_turn(...)`, matching executor, planner and
      reviewer turns, with hermetic tests (`test_review_resolver_turn_budgets.py`). Consensus 3/3 at iter 3; calibration
      EV predicted 46.78 / actual 54.55 (delta +7.77).
    - `0358` Part 2 (HAC PR #237, `032d9d44`, merged 2026-11-23): resolver and executor prompt templates require running
      tests and lint in the foreground within the same turn, the turn supervisor suppresses the stall budget while a
      child test/lint process is live, and turns ending with live background work log the command clearly, backed by
      hermetic tests. Consensus 3/3 APPROVED at iteration 2 with 0 findings, closing Bean `0358`.
62. **Remove `--skip-review` flag from `holon flow` (Bean 0357 / HAC PR #238, 2026-11-23)**:
    - `0357` (HAC PR #238, `8afc215a`, merged 2026-11-23): removed `--skip-review` from `holon flow`
      (`cli/commands/flow.py`), dropped `skip_review` from flow context and checkpoint while loading legacy checkpoints
      cleanly, removed skip branches from `flow/pipeline.py`, `flow/resume_guard.py`, `flow/stages/children.py` and
      `flow/stages/review.py`, updated `docs/git_flow.md`, with hermetic tests and calibration included in the PR.
63. **`holon calibrate` runs full Stage 5 (Bean 0355 / HAC PR #240, 2026-11-23)**:
    - `0355` (HAC PR #240, `192c6e8`, merged 2026-11-23): unified Stage 5 in `flow/stage5.py` so `holon calibrate` runs
      report generation, ledger reconciliation, and knowledge promotion by default (`--report-only`, `--no-commit`,
      `--json`, idempotent reruns), backed by hermetic `tests/test_calibrate_full_stage5.py`; consensus 3/3 APPROVED and
      calibrated.
64. **Resume flags override checkpoint (Bean 0356 / HAC PR #239, 2026-11-23)**:
    - `0356` (HAC PR #239, `4e1e761`, merged 2026-11-23): per-run switches (`skip_review`, `skip_calibrate`,
      `skip_push`, `dry_run`) apply only to the run that passes them and are no longer inherited from the checkpoint;
      `--agent` and `--model` on resume override checkpoint values; Stage 4 approved at iter 4 and Stage 5 calibrated.
65. **Fish Conda/Homebrew shell hooks and clean-env multi-shell runtime tests (Bean 0361 / dev-env PR #33,
    2026-11-23)**:
    - `0361` (dev-env PR #33, `425ff6fe`, merged 2026-11-23): restored OS-guarded Homebrew `brew shellenv` and
      Conda/Miniforge `conda shell.fish hook | source` (with guarded `micromamba` fallback) in `00-devenv.fish`,
      enforced NVM-over-Conda PATH ordering across Fish/Bash/Zsh, added `env -i` Ansible Conda shell probes, added
      `tests/test_shell_hooks.py` (3-shell static parity + hermetic `env -i` runtime tests reproducing the Homebrew
      symlink masking bug + CI fail-closed guard), and updated `.github/workflows/test-unit.yml` to install `fish` and
      `zsh`. Consensus 3/3 APPROVED; calibration EV predicted 92.88 / actual 94.53 (delta +1.65).
66. **Stage 4 approved status and fresh local test gate (Beans 0347 & 0354 / HAC PR #230, 2026-11-23)**:
    - `0347` & `0354` (HAC PR #230, `f17f4b8`, merged 2026-11-23): consensus approval reports `review: approved` instead
      of `halted_for_human` while preserving legacy checkpoint/ledger compatibility, and the review-loop local test gate
      evaluates the current head instead of reusing stale Stage 3 failures; hermetic tests added and Stage 5 calibration
      included.
67. **Launcher package breaks `flow` -> `cli` import cycle (Bean 0189 / HAC PR #241, 2026-11-23)**:
    - `0189` (HAC PR #241, `0f0089d`, merged 2026-11-23): new `launcher/` package owns container launch, role dispatch,
      and proxy/sidecar plumbing, removing all four lazy `flow` -> `cli` imports, enforced by AST import-cycle test
      `tests/test_import_cycle.py`; consensus approved at iter 5 and calibrated.
68. **dev-env Ansible cleanup, `deb822_repository`, WSL Ghostty/Warp exclusion, and `tmux` mouse (Bean 0351 / dev-env PR
    #36, 2026-11-23)**:
    - `0351` (dev-env PR #36, `a9dacf46`, merged 2026-11-23): replaced deprecated `apt_repository` with
      `deb822_repository`, standardised Ansible `command` `cmd:` / `changed_when` / `check_mode: false` hygiene across
      roles and `unlink.yml`, added `devenv_is_wsl` detection to unconditionally exclude all 12 Linux Ghostty and Warp
      tasks on WSL, enabled `set -g mouse on` in `.tmux.conf`, and added hygiene, WSL templating, and zero-deprecation
      `--syntax-check` tests. Consensus 3/3 APPROVED at iter 2; calibration EV predicted 92.83 / actual 94.64 (delta
      +1.81); 6/6 CI green.
69. **dev-env `devenv_user`, WSL wizard prompt skip, and Ansible Jinja2 variable audit (Bean 0364 / dev-env PR #37,
    2026-11-23)**:
    - `0364` (dev-env PR #37, `4b1391c3`, merged 2026-11-23): defined `devenv_user` in `ansible/group_vars/all.yml`,
      added `is_wsl()` in `scripts/devenv_wizard.py` to skip the Ghostty/Warp prompt and persist
      `devenv_install_gui_casks: false` on WSL, and added Conda command templating plus repo-wide Jinja2 AST
      variable-audit tests in `tests/test_templating.py` and WSL wizard tests in `tests/test_wizard.py`. Consensus 3/3
      APPROVED; calibration EV predicted 95.02 / actual 95.95 (delta +0.93); 6/6 CI green.
70. **dev-env disable `expand_argument_vars` on Conda clean-shell checks and `ansible-playbook` test (Bean 0365 /
    dev-env PR #38, 2026-11-23)**:
    - `0365` (dev-env PR #38, `68ddec98`, merged 2026-11-23): set `expand_argument_vars: false` on all three clean-shell
      Conda verification `ansible.builtin.command` tasks in `ansible/roles/conda/tasks/main.yml` and switched Fish to
      `string join : -- $PATH`, enforced static `expand_argument_vars: false` hygiene for shell `$VAR` command tasks in
      `tests/test_toolchain.py`, and added a real hermetic `ansible-playbook` verification test under polluted parent
      `PATH` / `CONDA_DEFAULT_ENV` in `tests/test_shell_hooks.py`. Consensus 3/3 APPROVED; calibration EV predicted
      96.27 / actual 97.28 (delta +1.01); 6/6 CI green.
71. **dev-env Linux/WSL `zsh` installation and unified NVM `versions/node` storage (Bean 0366 / dev-env PR #39,
    2026-11-23)**:
    - `0366` (dev-env PR #39, `eeb2032d`, merged 2026-11-23): added `zsh` to `devenv_packages_core` and `pkg_apt.yml`
      (skipped as OS-provided in `os_Darwin.yml`), pointed `ansible/roles/node` `creates` and `current` symlink at
      `~/.local/share/nvm/versions/node/v{{ devenv_node_version }}`, replaced bi-directional `-name "v*"` symlinking in
      `00-devenv.fish` with one-way `v[0-9]*` migration plus `versions/node/versions` loop cleanup and `current` repair,
      and added static and hermetic Fish migration tests. Consensus 3/3 APPROVED; calibration EV predicted 96.27 /
      actual 97.16 (delta +0.89); 6/6 CI green.
72. **dev-env Zsh `.zprofile`, Node/Fish/Homebrew converge fixes, hermetic Ansible/Stow integration tests, and
    Ubuntu/Docker E2E converge testing (Bean 0370 / dev-env PR #40, 2026-11-23)**:
    - `0370` (dev-env PR #40, `22ca3862`, merged 2026-11-23): added tracked `dotfiles/zsh/.zprofile` (non-interactive
      `.zshrc` sourcing without double-sourcing `zsh -lic`) in `devenv_links`, isolated `ansible/roles/node`
      Bash/Zsh/Fish shell verification under `env -i` + `expand_argument_vars: false` accepting canonical
      `versions/node/v{{ devenv_node_version }}/bin/node`, added `follow: true` in `ansible/roles/fish` symlink
      discovery and `devenv_brew_bin | dirname` on Homebrew module `path:`, removed the fake `.zprofile` shim from
      `tests/test_shell_hooks.py`, added real `ansible-playbook` Stow/Node/Fish integration tests in
      `tests/test_converge_integration.py`, installed `stow` in `.github/workflows/test-unit.yml`, and added real
      Ubuntu/WSL converge CI (`.github/workflows/test-converge.yml`) plus `tests/docker/ubuntu.Dockerfile` and
      `make test-ubuntu`. Consensus APPROVED; calibration EV predicted 97.60 / actual 99.09 (delta +1.49); 7/7 CI green
      (including `Ubuntu Converge E2E` in 5m25s).
73. **Ledger-only merges, one GitHub adapter, token scopes and flow fixes (2026-11-23, later):**

- `0191` (HAC PR #260, `7225685`, parent; children #242 `96ecf25`, #245 `9d93e1b`, #255 `a9fe10c`): one `GitHubAdapter`
  owns every `gh` call.
- `0155` (PR #243, `2cf1869`): general `HOLON_*` forwarding no longer puts credential-shaped values on the docker argv.
- `0175` (PR #244, `252004a`): GitHub token scopes are checked before Stage 3 when the plan touches workflows.
- `0157` (PR #248, `d369f2f`): `holon flow` enables the mitmproxy sidecar when its image exists.
- `0200` (PR #249, `c905a98`): the diverged `token_reduction` copy is removed; `holon-coherence` is the single source.
- `0173` (PR #251, `e4f34ca`): layered `.env` files; `0174` (PR #256, `c941d78`): one generated environment variable
  reference.
- `0363` (PR #250, `582c4ab`): after merging `main`, the flow waits for CI before calibrating.
- `0372` (PR #254, `84b70c1a`): an approval survives a merge of `main` that leaves the PR's own diff unchanged.
- `0369` (PR #253, `606978f`) and `0359` (PR #246, `16f4f62`): calibration report correctness and report-outcome halt
  consistency. `0362` (PR #247, `79555f8`): a fresh calibration clears the stale-calibration warning.
- `0373` (PR #252, `a154244`): the KB and wisdom index is derived, not committed. `0367` (PR #257, `ff98e7e`): no
  fallback calibration report when Stage 5 fails.
- `0333` (PR #258, `b01c2da`): GitHub Issues replace beads as the target tracker. `0377` (PR #261, `7ab455c`): fuzz
  tests renamed after what they protect.
- `0376` child PRs #259 (`d98e518`, shared `sync_with_target` routine) and #262 (`d6dabb0`, containerised
  conflict-resolver role) merged into its plan branch; the parent flow is still running.
- Open: PR #263 (`0378`), PR #265 (`0376` child 3), PR #266 (`0374`). Logged earlier: `0368`, `0371`, `0374` to `0388`.

74. **Interrupt-safe Stage 2 plan resume (Bean 0360 / HAC PR #264, `f49340f9`, merged 2026-11-23):**
    - `0360` (PR #264, `f49340f9`): Stage 2 records pushed plan branches reliably and resumes adopt existing pushed
      `P-.../_` branches instead of duplicating plans (`flow/stages/plan_resume.py`). Consensus 3/3 APPROVED; 11/11 CI
      green; Stage 5 calibration EV predicted `42.34` / actual `58.86` (delta `+16.52`, Bug EV Drag `0.00`). Post-merge
      rebuilt Docker images, reinstalled `holon`, pruned `flow-resume-adopts-pushed-plan-branch`, refreshed PR #266
      (`0374`) calibration, and backfilled slot #4 with `0382`.
75. **Sidecar scratch stays outside worktrees (Bean 0374 / HAC PR #266, `e0251206`, merged 2026-11-23):**
    - `0374` (PR #266, `e0251206`): moved sidecar wire-log and LLM cache defaults to per-user state directories under
      `~/.holon/` (`launcher/proxy_paths.py`, `launcher/sidecar_plan.py`) and hardened Stage 3 salvage and completion
      commits against staging scratch files (`flow/partial_salvage.py`, `entrypoint/execution_workspace.py`,
      `entrypoint/executor/run.py`, `outcome.py`). Consensus 3/3 APPROVED; 11/11 CI green; Stage 5 calibration EV
      predicted `68.51` / actual `79.55` (delta `+11.04`). Post-merge synced `apps/holon-agentic-coder/main`, rebuilt
      Docker images and `holon`, pruned `flow-sidecar-scratch-outside-worktree`, refreshed PR #263 (`0378`) and PR #267
      (`0382`), and backfilled Bean `0381` across `holon-coherence` and `holon-agentic-coder`.
76. **Calibrate stale warnings and the Fable 5.2 registry entry (Beans 0378, 0382 / HAC PRs #263 and #267, `e563254e`
    and `9f57492d`):**
    - `0378` (PR #263, `e563254e`): PR-own diff fingerprint for staleness checks, stale-warning suppression while Stage
      5 regenerates, and hermetic tests. Consensus 3/3 APPROVED; 11/11 CI green.
    - `0382` (PR #267, `9f57492d`): added the `claude-fable-5-2` registry entry with aliases `fable` and `claude-fable`
      (removed from Opus), canonical model IDs in `holon doctor`, and alias-family regression tests. Consensus 3/3
      APPROVED; 11/11 CI green.
    - `0406` (harness, uncommitted on `docs/harness-20261123`): `flow_env.py` falls back to the OS secret store for the
      Claude token; 22 tests pass in `tests/test_flow_env.py`.
77. **Flow ledger worktree cleanup, end-to-end test teardown and bean-progress test refresh (Beans 0387, 0226, 0389 /
    HAC PRs #270 and #269, 2026-11-24):**

- `0387` (PR #270, `bfbd9f4`, merged 2026-11-24): the ledger step removes its temporary `holon-flow-ledger-*` worktree
  in a `finally`, and a new `flow/ledger_worktree.py` prunes stale ledger worktrees at the start of each step.
- `0226` (PR #269, `407ad39`, merged 2026-11-24 11:28Z): the flow's end-to-end test teardown landed cleanly after
  iteration 13 consensus.
- `0389` (harness, 2026-11-24): `tests/test_bean_progress.py` expectations aligned with the current bean-progress
  output; the script itself was unchanged.

78. **Burst merge, flow recovery and quota halt (Beans 0368, 0528 – 0638, 2026-11-27 and 2026-11-30):**
    - HAC PRs #428 to #456 and Coherence PRs #86 to #94 merged in one burst (2026-11-27 23:38Z to 23:45Z); `main` of
      `holon-agentic-coder` is red (`0639`).
    - Completed since the 2026-11-24 checkpoint: `0368`, `0528`, `0544`, `0599`, `0601`, `0602`, `0606`, `0607`, `0610`,
      `0611`, `0612`, `0614`, `0615`, `0616`, `0618`, `0621`, `0622`, `0623`, `0627`, `0631`, `0635`, `0638`.
    - Quota halt on 2026-11-30: antigravity-agent `QUOTA_EXHAUSTED` until about 2026-12-03T10:53Z stopped seven flows as
      `failed` with checkpoints kept; they are parked on `0535`, `0619`, `0608`, `0588`, `0632` and `0519`.

79. **Post-burst recovery, red-main repair, quota-parked resumes and Stage 2–5 hygiene (2026-12-01 to 2026-12-03, Beans
    0192, 0519, 0535, 0588, 0617, 0619, 0632, 0634, 0639, 0642 – 0691):**
    - `0639` restored green HAC `main`; quota-parked flows `0619` (`stage4-main-baseline-guard`), `0588`
      (`coherence-bookkeeping-gate`), `0632` (`coherence-root-import-cycle`), `0535` (`hac-runnerspec-single-source`),
      and `0519` (`admission-remote-in-flight`) completed and merged, followed by `0192` (`ReviewLoop` object) and
      `0617` (Stage 5 fail-closed calibration gate).
    - Stage 2–5 flow/CI reliability & hygiene: `0634` (Coherence settings & bounded wire-log disk), `0642` (squash-merge
      timestamp validation), `0643`–`0645`, `0650`, `0656` (calibration attribution, predicted EV consistency,
      Prettier/ruff formatting for plan and execution markdown), `0647`, `0659`, `0688` (`gemini-4-neon` registry,
      per-model cooldown keys, omit `--effort` on fallback), `0657` (audit brief vs main-worktree rule), `0660`, `0661`,
      `0681`, `0686`, `0689`–`0691` (Stage 4 CI wait decoupling, `FIND-CI` auto-clear, macOS relevance gate, bookkeeping
      chain).
    - Quality gates & container limits: `0662` (SHA-pinned HAC workflow actions), `0663` (split `test_review_loop.py`
      and `test_local_llm.py`), `0664`, `0665`, `0672` (held-out Pass@1 benchmark harness and Stage 5 telemetry),
      `0666`, `0675` (shallow-wrapper audit and ratchet), `0667`, `0676` (`LedgerLock` and reaper flakiness), `0673`,
      `0674` (`DEFAULT_PIDS_LIMIT` 4096 and `DEFAULT_MEMORY_LIMIT` 12g), `0677`, `0678` (CC <= 15 decomposition, 100.0%
      HAC return typing).

80. **Modularity, Coherence parity, flow/harness hardening and post-merge sweeps (2026-12-04 to 2026-12-05, Beans 0152,
    0176, 0442, 0478, 0507, 0527, 0543, 0546, 0565, 0595, 0640, 0668 – 0773):**
    - HAC sweeps through PR #610 (`aac09d5f9`): `0152` (long-file audit/decomposition umbrella), `0176` (`unittest`
      removal), `0442` (local prettier binary), `0478` (reviewers skip CI wait), `0543` (derived
      `flow/lazy_exports.py`), `0546`, `0565` (file-only `intent-check` and scope), `0640` (quota preflight park),
      `0679`, `0684` (split 8 oversized test files, `agent_defaults.py`, `entrypoint/review_loop.py`), `0682`
      (Antigravity structured JSON tokens), `0693`, `0694`, `0697`, `0699`, `0700`, `0702`, `0715`, `0716` (PR #608,
      Stage 5 handles merged PRs), `0717`, `0718`, `0720`, `0722`, `0723`, `0727` (PR #597, `test_loop_modules.py`
      green), `0737`, `0766`.
    - Coherence sweeps through PR #138 (`62c5c14`): `0527` (unified provider detection and cycle break), `0668`–`0670`
      (CI bookkeeping gate on ubuntu, 27 SHA-pinned actions, split `test_mitm_addon_sse.py`), `0706` (27 `unittest`
      imports removed), `0707`, `0741` (max CC 14, max nesting 4), `0711` (split `test_mitm_addon.py` and
      `commands/test_start.py`), `0712`, `0744` (silent `except-pass` removed, broad excepts narrowed behind ratchet),
      `0742` (proxy container `cap-drop` / `no-new-privileges` / limits), `0745` (Coherence held-out Pass@1 benchmark),
      `0757`, `0758` (import-free root `__init__.py` and unified self-doc check), `0764` (PR #138, `# why:` comments
      allowed in Makefiles/Dockerfiles/shell/YAML), `0724` (Coherence red-main fix).
    - Harness, audit and merge-sweep tooling: `0595` (locked `install_holon` sync; `0507` scrapped), `0683`, `0692`,
      `0695`, `0708`, `0710`, `0725`, `0726`, `0728`–`0732`, `0738`, `0740`, `0749`, `0750`, `0752`, `0753`, `0755`,
      `0756`, `0760`, `0761`, `0765`, `0768`, `0769` (`stamp.py`, `harness_commit.py`, `post_merge_prune.py`,
      `main_ci_check.py`, `check_main_worktrees.py`, `ecosystem_audit.py`, `invariants.yml`); `0734`, `0751`, `0773`
      scrapped as duplicates/superseded.

81. **HAC main TTL repair and Coherence return-typing / exit-boundary sweep (2026-12-06, Bean 0778 / HAC PR #613 and
    Bean 0743 slice 1 / Coherence PR #135):**
    - `0778` (HAC PR #613, `f0381695`): replaced hardcoded `2026-11-22` timestamps in
      `apps/sandbox-executor/tests/test_calibrate_full_stage5.py` with relative UTC timestamps within the 14-day Stage 5
      reconciliation TTL and removed the module docstring, restoring green HAC `main` and unparking the 5 HAC flows
      (`0714`, `0739`, `0747`, `0748`, `0754`).
    - `0743` slice 1 (Coherence PR #135, `39d62330`): reached 100% return typing across `src/` and `scripts/` (10
      functions), moved non-entry-point `sys.exit` calls onto `CommandExit` caught in `cli.main`, and added
      `test_return_annotation_ratchet.py` and `test_sys_exit_ratchet.py`, unblocking `0719`'s final
      `scripts/ci_timing_gate.py` slice; bean stays in progress for slice 2 (`commands/start.py`).
82. **Coherence parity, HAC modularity/safety wave, and ecosystem-audit self-improvement scoping (2026-12-06 to
    2026-12-07, HAC PRs #614–#629 & Coherence PRs #140–#147, Beans 0534, 0698, 0709, 0719, 0743, 0754, 0762, 0763, 0770,
    0779–0781, 0783–0785, 0787–0789):**
    - HAC PRs #614–#629 (through `f8ac0a92`): completed `0534` (`#627`, final library `sys.exit(1)` calls removed),
      `0789` (`#628`, retry transient `NOT_LOGGED_IN`), `0787` (`#625`, split `test_children.py` `<800L`), `0754`,
      `0779`, `0780`, `0781`, `0783`–`0785`, `0788`, plus partial progress on `0379` (`#626`, `runners/registry.py`) and
      `0736` (`#629`, Stage 3 resume branch adoption).
    - Coherence PRs #140–#147 (through `5cc09778`): completed `0743` (`#143`, `SYS_EXIT_ALLOWANCE = {}` in
      `commands/start.py`), `0762` (`#146`, closed all 4 `scrubbing.py` wire-log redaction gaps), `0763` (`#147`,
      preserved `tool_calls` and `None` content in `merge_consecutive_roles`), `0719` (`#141`, `ci_timing_gate.py`
      split), and `0698`, saturating Coherence held-out `pass@1` at `1.0 (35/35)`.
    - Pre-triage & audit alignment (`docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md`): closed solved `0709`
      (`normalize_anthropic_request` already decomposed under `MAX_FUNCTION_COMPLEXITY = 14`), and enforced the
      2026-12-07 maintainer directive restricting priority queues (`P0`–`P2`) strictly to ecosystem-audit
      self-improvement beans while deferring all 20 non-audit items to `P3`.
83. **Whole-tree ratchet admission guard, Coherence `_compat` & test `# why:` batch, and fifth-merge audit
    (`2026-12-07`, HAC PR #630 & Coherence PRs #150–#151, Beans `0786`, `0530`, `0608`, `0792`–`0794`):**
    - `HAC PR #630` (`83ccf7d5`, `0786` HAC slice): Stage 3 admission treats module additions/deletions/renames under
      guarded roots as conflicting with concurrent whole-tree ratchet edits.
    - `COH PR #151` (`e3cbfe3a`, `0530` v2) & `COH PR #150` (`97201a6e`, `0608` slice 12): retired
      `proxy/steps/_compat.py` + `wire_log.py` `sys.modules` probes and restored batch-2 test `# why:` comments;
      `holon/agent-antigravity` & `holon-coherence` rebuilt to `83ccf7d5` / `97201a6e`.
    - Fifth-merge audit (`docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md`): HAC mean lifted to `8.94` (`+0.05`) and
      COH at `9.22` (`-0.01`); created `0792`, `0793`, `0794`, extended 8 beans, and backfilled `0786` COH, `0733` HAC,
      and `0705` HAC.
84. **Stage 4 push-batching, `intent-check` comment guards, `HOLON_AGENT_EFFORT` alignment & complexity allowlist
    retirement (`2026-12-07`, HAC PRs #631–#634, Beans `0443`, `0533`, `0701`, `0747`):**
    - `HAC PR #632` (`ef283ab1`, `0533` slice): aligned `HOLON_AGENT_EFFORT` docs/registry with
      `AntigravityAgentRunner`.
    - `HAC PR #633` (`3fba28d8`, `0701` completed): added `is_self_doc_guard_test` / `_comment_guard_proposals`
      companion discovery in `intent_scope_check.py` and `intent_scope_graph.py`.
    - `HAC PR #634` (`5d7e1ec1`, `0747` Slice 3): decomposed the last 3 frozen functions in `agent_runner.py` &
      `turns.py`, emptying `ORIGINAL_FROZEN_FUNCTION_LIMITS`.
    - `HAC PR #631` (`473d98b1`, `0443` completed): batched Stage 4 resolver `fix(review)` and conflict-gate /
      target-sync `Merge main` pushes with `chore(review)` ledger commits (`MAIN GREEN` at `473d98b1`; `holon`
      images/CLI rebuilt to `473d98b1`).
85. **Coherence ratchet registration, pending-CI consensus verdict, bounded container removal, and deterministic
    `test_ledger_lock` backoff (`2026-12-07`, COH PR #152 & HAC PRs #635–#637, Beans `0786`, `0705`, `0733`, `0736`,
    `0704`):**
    - `COH PR #152` (`20a311a7`, `0786` completed) & fifth-merge audit
      `docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md`: registered Coherence `whole_tree_ratchets.json`, lifted HAC
      mean to `8.98` and COH mean to `9.25`, and logged `0796` / `0797`.
    - `HAC PR #635` (`42a0a752`, `0705` completed): added `ConsensusVerdict.PENDING_CI` across review
      reporting/loop/posting, updated held-out red-CI vs pending-CI tasks, and named dirty paths in Stage 5
      `restore_starting_branch`.
    - `HAC PR #636` (`3f0f9ec6`, `0733` & `0736` completed): added polled `docker inspect` exit detection, bounded
      `REMOVAL_GRACE_SECONDS` client detach, and out-of-band reaper removal with hermetic fake-docker tests.
    - `HAC PR #637` (`d3206da2`, `0704` completed): replaced tight wall-clock bounds in `test_ledger_lock.py` with
      `_install_fake_lock_clock` deterministic clamped-sleep assertions (`holon` images/CLI rebuilt to `d3206da2`).
86. **Agent-runner legacy/env cleanup, scripts CC<=15 decomposition, and scaled model stall budgets (`2026-12-07`, HAC
    PRs #638–#640, Beans `0533`, `0747`, `0384`):**
    - `HAC PR #638` (`8cd3911d`, `0533` slice): removed unreachable `sys.version_info >= (3, 12)` check in `_rmtree` and
      eliminated process-global `os.environ['HOLON_AGENT_PROVIDER']` mutation in `agent_runner.py` via scoped
      `env_overrides` (`_support_legacy_repo_dir`, `HOLON_AGENT_KEY`/`plan_support` `os.environ`, & 56-module mypy
      baseline remain).
    - `HAC PR #639` (`48ecba05`, `0747` Slice 4): decomposed `scripts/measure_ci_head_durations.py` and
      `scripts/pre_commit_credentials.py` to `CC <= 15` and `nesting <= 4` (AC1 complete; AC2 complexity `# noqa`
      retirement remains).
    - `HAC PR #640` (`7984828a`, `0384` Slice 1): scaled default `HOLON_TURN_STALL_SECONDS` (`90s -> 300s`) for
      long-thinking models/runners, counted `thinking`/`tool_call`/`keep_alive` stream events toward liveness in
      `turns.py`, and named `HOLON_TURN_STALL_SECONDS` in stall `BudgetBreach.describe()` (`holon` images/CLI rebuilt to
      `7984828a`; Slice 2 Stage 4 review-loop stall handling remains).
87. **Audit telemetry completeness, 0153 template prevention, COH wrapper listing, and harness pre-commit hygiene
    (`2026-12-07`, Beans `0776`, `0782`, `0608`, `0440`, `0626`):**
    - `0776` (AC1 completed in harness, `9dac273`): `ast_metrics` / `measure_codebase` emits sorted per-function
      `shallow_wrapper_list` (`{path, name, line}`) alongside `shallow_wrappers`, completing `0776` after COH PR `#141`.
    - `0782` (harness, `9dac273`): `measure_agent_loop.py` guards `tokens_median` on sample coverage and emits
      `NOT_MEASURED` when coverage is insufficient.
    - `0608` (AC3 completed in harness, `9dac273`): updated 0153 self-doc intent templates to require preserving deleted
      reasons as `# why:` comments and reporting kept/deleted counts in PR bodies.
    - `0440` & `0626` (pre-triage closures verified on `169af9d`): `.agents/hooks/pre-commit` (`0507140`) checks
      Prettier strictly on staged Markdown files, and `new_bean.py` (`bd24e40`) emits top-level `## Acceptance`
      validated at pre-commit by `check_beans.py` / `staged_validation.py`.
88. **Stage 4 Nit & quota step-down, Prettier parity, `ExecutionRun` composition, stall-default unshadowing, and
    per-reviewer timing (`2026-12-07`, HAC PRs `#641`–`#651` excl. `#644`, Beans `0703`, `0721`, `0397`, `0625`, plus
    slices of `0629`, `0531`, `0420`, `0384`, `0713`, `0412`):**
    - `0703` (`HAC PR #645`, `c0099752`, completed): restricted Stage 4 resolver out-of-scope Nit rejections strictly to
      files outside intent scope and required applying Nits removing docstrings or non-`# why:` comments.
    - `0721` (`HAC PR #643`, `92c171aa`, completed): removed hardcoded `prettier@3.8.4` pin from `formatting.py` and
      `apps/sandbox-executor/Dockerfile` for CI Prettier parity.
    - `0397` (`HAC PR #647`, `8d2247de`, completed): logged per-candidate adoption/rejection reasons in
      `flow/execution_recovery.py` and reported superseded execution branches in recovery summaries.
    - `0625` (`HAC PR #648`, `78c513e2`, completed): added Stage 4 resolver-turn quota classification and `quota_park` /
      ladder step-down wiring in `entrypoint/review_loop.py`.
    - Active multi-slice progress on `98aa0409`: `#641` (`0629` `CalibrationReport` optional
      `actual.tokens`/`duration_seconds`), `#642` (`0531` `ExecutionRun` collaborator composition), `#646` (`0420`
      `CancelledReruns` merged-PR guard), `#649` (`0384` Slice 1b removing `config_env.DEFAULTS` 90 s stall shadow),
      `#650` (`0713` Slice 3 inlining 7 wrappers), and `#651` (`0412` per-reviewer `elapsed_seconds` timing/logs).
89. **Redaction mount fix, Stage 4 deduplication, terminal consensus history, `experimental/` split, and shallow-wrapper
    Slices 4–8 (`2026-12-07`, HAC PRs `#644`, `#652`–`#661`, COH PR `#153`, Beans `0386`, `0798`, `0797`, `0799`,
    `0771`, `0772`, `0530`, `0804`, `0805`):**
    - Completed HAC targets: `#644` (`0386` review-test isolation), `#652` (`0798` `redaction.py` Docker `-v` path fix),
      `#654` (`0797` Stage 3 ratchet refusal clarity), `#655` (`0799` stream-JSON tool-call parser), `#659` (`0771`
      terminal Stage 4 finding history), `#661` (`0772` Stage 4 ledger deduplication), plus `0713` Slices 4–8 (`#653`,
      `#656`–`#658`, `#660`) and COH `#153` (`0530` `experimental/` package split).
    - Completed harness fixes: `0804` (`main_ci_check.py` topological tie-break for shared `merged_at` sweeps) and
      `0805` (`post_merge_prune.py` preserving unmerged `/calibrated` branches).
90. **Halted-PR draft+on-hold automation, `base_ci_gate` pending budget, Stage 4 cancel-rerun fix, and shallow-wrapper
    Slices 9–10 (`2026-12-07`, HAC PRs `#662`, `#663`, `#665`–`#667`, Beans `0795`, `0801`, `0803` [HAC half], `0806`
    scrapped):**
    - `0795` (`HAC PR #662`, `792a4086`, completed): added `flow/github/pr_halt.py` to revert halted non-draft PRs to
      draft (`gh pr ready --undo`) with idempotent on-hold/superseding PR comments.
    - `0803` (`HAC PR #665`, `a3b02765`, HAC half landed; harness `flow_base_ci.py` half logged as `0808`): updated
      `base_ci_gate.py` with `1200 s` `HOLON_BASE_CI_PENDING_SECONDS` and starting-base grace.
    - `0801` (`HAC PR #666`, `2d257319`, completed): fixed Stage 4 CI noise rerun registration wait and pre-step
      capacity `cancelled` routing in `ci_noise_rerun.py` / `ci_inspection.py`.
    - `0713` Slices 9–10 (`#663` `93fa1065`, `#667` `e5ee26ef`) inlined additional shallow wrappers; false-positive
      `0806` (`schedule` `47835136401` `Test - Unit` capacity cancels on `e5ee26ef`) scrapped and captured in
      `0807`–`0809`; fifth-merge audit `2026-12-07T15-57-19Z` logged `0807`–`0812`.

---

## Active Beans Triage and Prioritisation Matrix

| Priority | Status      | Impact | Sizing | Bean # | Title                                                                                                                                                                    | Domain                                                  | Dependencies / Notes                                                                                                                                                                                    |
| :------- | :---------- | :----: | :----: | :----- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **P0**   | in-progress |  High  |   M    | 0713   | HAC: inline or justify the 260 shallow wrapper functions (6.5%)                                                                                                          | Aspect 2: HAC Modularity (8.6, gap 0.9)                 | Slices 1–10 merged (`#663`, `#667` latest); Slice 12 (`PR #670`) READY; Slices 11 (`#673`) & 13 (`#671`) active (`<3%` target; `224` wrappers).                                                         |
| **P1**   | in-progress | Medium |   M    | 0386   | Some review tests fail when run together in one serial invocation, and test_backgrounded_sleep hangs with redirected output                                              | Aspect 7: Verification & Determinism (9.4)              | HAC PR #644 (`5c6cb3a9`, `test_backgrounded_sleep` timeout) READY / awaiting post-merge sync onto `98aa0409`; serial review-test order dependence & docs remain.                                        |
| **P0**   | in-progress |  High  |   S    | 0747   | HAC: decompose the four CC 19 functions and retire complexity noqa escapes (25)                                                                                          | Aspect 3: Complexity (HAC 9.4, gap 0.1)                 | Active Slice 5a (`PR #672`, Stage 5 running); `check_no_harness_references.py` nesting 5 & `22` `PLR0913`/`PLR0915` `# noqa` escapes remain.                                                            |
| **P0**   | todo        |  High  |   S    | 0792   | post_merge_prune refuses superseded open PRs and misses renamed v2 slugs                                                                                                 | Aspect 11 / 12: Post-Merge Prune Automation (8.1)       | `post_merge_prune.py` `--supersedes` / renamed `-v2` slug matching + `--close-superseded` (stale `COH #148/#149`, `HAC #622` now closed manually).                                                      |
| **P0**   | todo        |  High  |   M    | 0794   | Launch readiness verifies Proposed companions and split-sibling symbol references to stop intent-scope halts                                                             | Aspect 11 / 12: Harness Launch Readiness (9.4 / 8.1)    | Verify `Proposed companions`, split-sibling symbol refs, & Stage 1 `assumption_*` schema in `launch_readiness.py` (`CF-0146..0149`).                                                                    |
| **P0**   | in-progress |  High  |   S    | 0384   | The 90 s stall budget cuts long-thinking models: every Fable 5.2 reviewer failed, and the loop retried unchanged                                                         | Aspect 8 / 12: Stage 2 & Review Stall Budget (8.2)      | Slice 1c v2 (`PR #668`, `container_env` `HOLON_AGENT` + `budget_limits`) Stage 5 calibrated; Slice 2 Stage 4 review-loop stall non-iteration-counting remains.                                          |
| **P1**   | todo        | Medium |   S    | 0812   | HAC check_shallow_wrappers static ceiling 310 allows new shallow wrappers to regress                                                                                     | Aspect 2: Shallow-Wrapper Ratchet (8.6, gap 0.9)        | New (`15-57-19Z` audit): tighten `scripts/check_shallow_wrappers.py` `310` ceiling after `#662/#665` regressed `222 -> 224`.                                                                            |
| **P0**   | todo        |  High  |   S    | 0791   | pr_readiness verify-sweep checks omitted open PRs, prunes combined-check worktrees, and aligns backfill cap doc                                                          | Aspect 11 / 12: Harness Self-Improvement (9.4 / 8.1)    | Audit `07-21-49Z`: `6/6` PRs batch-certified, while detached `hac-measure-s2` remains; enforce `--verify-sweep` open-PR check, prune leaked worktrees, fix `4->8` cap doc.                              |
| **P0**   | in-progress |  High  |   M    | 0403   | No full CI run for commits that only touch bookkeeping files                                                                                                             | Aspect 12: Loop Efficiency (HAC 8.1, COH 8.7)           | Audit `07-21-49Z`: bookkeeping/sync fell `42.6% -> 34.8%` (`24/69`) with `0` cancels; `Analyze (python)` (`93s–132s`) & remaining COH gate still gate Stage 5.                                          |
| **P0**   | in-progress |  High  |   M    | 0775   | Launch-readiness script: run the scriptable pre-launch and pre-resume checks from CF-0133..CF-0141 instead of prose rules                                                | Aspect 12: Harness Pre-Flight (8.1, gap 1.4)            | Automate remaining `launch_readiness.py` checks from `CF-0134..CF-0149` (image freshness, parked touch sets, prettier pinning); `4/4` post-`02:35Z` launches clean.                                     |
| **P0**   | in-progress |  High  |   S    | 0636   | HAC: drain 303 pending ledger fragments and configure HOLON_LEDGER_BOT_TOKEN                                                                                             | Aspect 10: HAC Observability (8.1, gap 1.4)             | Largest HAC telemetry regression (`07-21-49Z`): `903` pending ledger fragments (`10,436` rows); blocked only on maintainer configuring `HOLON_LEDGER_BOT_TOKEN`.                                        |
| **P0**   | in-progress |  High  |   S    | 0620   | Coherence: drain 27 pending ledger fragments and configure HOLON_LEDGER_BOT_TOKEN                                                                                        | Aspect 10: COH Observability (7.8, gap 1.7)             | Largest Coherence gap (`1.7`): `261` pending fragments (`2,510` rows) + `16` chronological inversions; blocked on `HOLON_LEDGER_BOT_TOKEN`.                                                             |
| **P0**   | in-progress |  High  |   L    | 0746   | HAC: split the 17 non-test modules over 350 lines (local_llm 858, review_ensemble 828, turns 805 first)                                                                  | Aspect 2: HAC Modularity (8.4, gap 1.1)                 | Largest structural HAC modularity gap: `17` non-test modules `>350L` (`15` `>400L`; `turns.py` `891L`, `local_llm`, `review_ensemble` first); needs budget auth or re-scope.                            |
| **P0**   | in-progress |  High  |   L    | 0531   | Break flow/entrypoint and ledger/knowledge import cycles and decompose ExecutionRun, planner, turns                                                                      | Aspect 1: HAC Architecture (8.9, gap 0.6)               | PR #642 (`de54ca82`, Slice 9) replaced `ExecutionRun` 5-mixin inheritance with composition; sole remaining `15`-module `flow <-> entrypoint` SCC (`flow` hub `fan_in=160`) & pure `FlowContext` remain. |
| **P0**   | in-progress |  High  |   M    | 0412   | Every flow step is timed and every flow keeps its log: the steps the audit could not measure                                                                             | Aspect 10: Observability & Audit Logs (8.1 / 7.8)       | PR #651 (`98aa0409`) landed per-reviewer `elapsed_seconds` logging & serialization; Stage 3 LLM/pytest split, git push, & target PR merge step timings remain.                                          |
| **P1**   | in-progress | Medium |   M    | 0637   | Coherence: reject missing or stale module_budgets overrides and prune dashboard and aggregation                                                                          | Aspect 2: COH Modularity (9.3, gap 0.2)                 | COH holds `5` stale module-budget overrides (`9` shrinkable); needs maintainer budget authorization before flow launch.                                                                                 |
| **P1**   | todo        | Medium |   M    | 0537   | Retire legacy re-export shims, stale budget overrides, conftest allowlist, and allow # WHY comments                                                                      | Aspect 2: HAC Modularity (8.4, gap 1.1)                 | Retire HAC's legacy re-export shims, `6` stale budget overrides (`10` shrinkable), and `conftest` allowlist.                                                                                            |
| **P1**   | in-progress | Medium |   S    | 0379   | No logic in **init**.py: package files only expose public names                                                                                                          | Aspect 1 / 4: HAC Architecture & Clean Code (8.9 / 8.9) | PR #626 moved `runners/__init__.py`; only `flow/__init__.py` logic remains to complete zero-logic `__init__.py` invariant.                                                                              |
| **P1**   | in-progress | Medium |   L    | 0223   | Audit holon CLI flag / HOLON_* env var overlap: one resolution helper, logged source, uniform naming                                                                     | Aspect 4 / 6: Clean Code & Seams (8.9 / 8.9)            | Audit HAC's `75` direct `os.getenv` reads and CLI flag overlap into unified `env_registry` resolution.                                                                                                  |
| **P1**   | todo        | Medium |   M    | 0270   | Discover runner models dynamically through each harness instead of the hardcoded model table                                                                             | Aspect 6: HAC Extensibility (8.9, gap 0.6)              | Replace hardcoded runner model tables with dynamic per-harness model discovery.                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0759   | Measure test flakiness rate and patch-to-verdict latency so Verification can reach 9.5 in both repos                                                                     | Aspect 7: Verification (HAC 9.4, gap 0.1)               | Measure `test_flakiness_rate` and `patch_to_verdict_latency_seconds` (`NOT_MEASURED` in `07-21-49Z` audit) to lift HAC Verification `9.4 -> 9.5+`.                                                      |
| **P1**   | in-progress | Medium |   S    | 0748   | Claude runner token usage never reaches the ledgers; tokens per verified merge stays NOT_MEASURED                                                                        | Aspect 10: Observability & Tokens (8.1, gap 1.4)        | PR #621 merged token capture (`tokens_median` now `132,132.0` on `4.8%` HAC / `88,117.0` on `9.1%` COH); keep open for Claude spend-limit AC2 verification.                                             |
| **P1**   | in-progress | Medium |   S    | 0714   | HAC: plan EV error median 13.4 vs coherence 0.56; calibrate the planner EV estimate                                                                                      | Aspect 11: Self-Improvement Calibration (HAC 9.4)       | Calibration anchor merged; keep open for AC2 observation until HAC `ev_error_median` (`12.825` in `07-21-49Z`) drops `< 5`.                                                                             |
| **P1**   | in-progress | Medium |   M    | 0629   | Record per-stage and per-turn token usage and wall timings in checkpoints                                                                                                | Aspect 10: Observability & Tokens (8.1)                 | PR #641 (`85164a08`, Slice 3) rendered `actual.tokens` & `actual.duration_seconds` in `CalibrationReport`; `FlowContext`/checkpoint token & wall-time persistence remains.                              |
| **P1**   | todo        |  High  |   M    | 0777   | Stage 4 review loop never merges a moved base into the PR branch, so failures that only appear on the GitHub merge ref are unreproducible for the resolver               | Aspect 12: Stage 4 Loop Efficiency (7.4)                | Merge moved PR base into branch before Stage 4 resolver runs so GitHub merge-ref CI failures reproduce locally.                                                                                         |
| **P1**   | in-progress |  High  |   L    | 0630   | Holon flow self-recovers and auto-resumes broken stages instead of halting                                                                                               | Aspect 11 / 12: Flow Self-Recovery (`finish-more`)      | Tracks invariant `finish-more-than-you-start`: make `holon flow` self-recover and auto-resume broken stages without halting.                                                                            |
| **P1**   | in-progress |  High  |   L    | 0255   | Streaming per-issue resolvers during Stage 4 CI & review with single consolidated commit                                                                                 | Aspect 12: Stage 4 Streaming Resolvers (7.4)            | Launch per-issue resolvers as pipeline/review failures stream in instead of waiting for full-suite completion.                                                                                          |
| **P1**   | in-progress | Medium |   S    | 0404   | The 600 s timing ceiling on the macOS unit job fails pull requests on runner variance                                                                                    | Aspect 12: CI Timing Gate Flake (7.4)                   | Stop 600s `macos-latest` timing ceiling failing PRs on runner variance alongside `0403` and `0405`.                                                                                                     |
| **P1**   | in-progress | Medium |   M    | 0405   | Clean up unnecessary unit tests: the suite has outgrown the pipeline                                                                                                     | Aspect 12: Test Suite Pipeline Time (7.4)               | Prune slow redundant unit tests inflating Stage 4/5 CI wait times (`docs/ecosystem-audit-report` loop bottleneck).                                                                                      |
| **P1**   | in-progress | Medium |   M    | 0400   | Shorten the CI pipeline: the slowest jobs set every wait in the flow                                                                                                     | Aspect 12: Slowest CI Jobs (7.4)                        | Shorten the slowest CI workflow jobs setting Stage 4/5 wait latency across every flow.                                                                                                                  |
| **P1**   | todo        | Medium |   M    | 0408   | Every push passes the CI hygiene and lint checks locally before it leaves the machine                                                                                    | Aspect 12: Pre-Push Local Gate (7.4)                    | Run CI hygiene/lint checks locally before every push so formatting/hygiene misses stop costing full CI pipelines.                                                                                       |
| **P1**   | in-progress |  High  |   M    | 0409   | A finding the resolver rejected, or a resolver pass that changed nothing, does not start another full review                                                             | Aspect 12: No-Op Review Skip (7.4)                      | Skip redundant ensemble re-reviews after resolver rejects findings or makes zero code edits.                                                                                                            |
| **P1**   | todo        |  High  |   M    | 0410   | Remove the conflict magnets: generated README and env docs, and a module budget file that does not serialise flows                                                       | Aspect 12: Conflict Magnet Removal (7.4)                | Remove generated README/env doc conflict magnets that serialize unrelated concurrent flows.                                                                                                             |
| **P1**   | todo        |  High  |   L    | 0414   | An edit outside the plan's touch set is caught during the executor turn, not after it                                                                                    | Aspect 11 / 12: Mid-Turn Scope Guard (9.2 / 7.4)        | Catch out-of-touch-set edits during the executor turn instead of wasting Stage 3 after completion.                                                                                                      |
| **P1**   | in-progress | Medium |   M    | 0418   | Preserve passing executions on touch-set expansion and decompose re-plan failures                                                                                        | Aspect 12: Re-Plan Preservation (7.4)                   | Preserve passing execution commits on touch-set expansion and decompose re-plan failures cleanly.                                                                                                       |
| **P1**   | in-progress |  High  |   M    | 0590   | Generate flow intents from beans inside the flow; agents never hand-write intents                                                                                        | Aspect 11: Flow-Generated Intents (9.2)                 | Eliminates manual intent-drafting churn (`CF-0148`/`CF-0149` class) by deriving intents from beans inside the flow.                                                                                     |
| **P1**   | in-progress |  High  |   S    | 0589   | Pre-launch check: every bean acceptance item appears in the flow intent                                                                                                  | Aspect 11: Intent Coverage Gate                         | Completes invariant `intent-covers-bean-acceptance` check coverage in `intent_coverage.py`.                                                                                                             |
| **P1**   | todo        | Medium |   M    | 0591   | Bean coverage across split flows: one ledger, bounded exclusions, no bypass                                                                                              | Aspect 11: Split-Flow Coverage Ledger                   | Single ledger and bounded exclusions across split bean slices (`CF-0035` / `intent-coverage`).                                                                                                          |
| **P1**   | in-progress |  High  |   M    | 0592   | Slot keeper: a script with event triggers and a recorded reason for every unlaunched queue item                                                                          | Aspect 11 / 12: Automated Slot Keeper (9.2 / 7.4)       | Drive 8-slot flow backfill and unlaunchable queue reasons deterministically via `slot_keeper.py`.                                                                                                       |
| **P1**   | todo        | Medium |   M    | 0593   | Close the gaps in the assumption and risk design of intent generation (bean 0590)                                                                                        | Aspect 11: Intent Assumptions & Risks                   | Tighten schema assumption/risk validation in flow-generated intents (`0590`).                                                                                                                           |
| **P1**   | in-progress |  High  |   M    | 0562   | Every invariant has an explicit, automatic check (umbrella)                                                                                                              | Aspect 11: Harness Invariant Umbrella                   | Umbrella: back every `.agents/invariants.yml` hard rule with an automated CI/hook check.                                                                                                                |
| **P1**   | in-progress |  High  |   M    | 0566   | Check: git safety rules enforced by tooling, not only by briefs                                                                                                          | Aspect 11: Tool-Enforced Git Safety                     | Completes `git-safety` invariant checks beyond prompt preambles (`git_guard.py` / hooks).                                                                                                               |
| **P1**   | todo        |  High  |   M    | 0575   | Process invariants still without an automatic check (registry gaps)                                                                                                      | Aspect 11: Registry Check Gaps                          | Close remaining `missing` / `partial` rows in `.agents/invariants.yml` (`sole-change-path`, `flow-concurrency`, `self-improvement-audit`, etc.).                                                        |
| **P1**   | in-progress | Medium |   S    | 0579   | Timestamp helper: bean touch and ledger append read the clock, agents type no time                                                                                       | Aspect 11: Clock-Read Timestamp Tooling                 | Complete `stamp.py` coverage across any remaining hand-edited record sites.                                                                                                                             |
| **P1**   | in-progress | Medium |   M    | 0581   | Single writer for the shared harness branch: per-agent paths or a serialised commit step                                                                                 | Aspect 11: Shared Harness Writer                        | Eliminate shared-branch index collisions via `harness_commit.py` enforcement.                                                                                                                           |
| **P1**   | todo        | Medium |   S    | 0774   | main_ci_check warns 'no BATCH READY verdict' when the merged sweep is a green subset of a recorded not-ready batch                                                       | Aspect 11 / 12: Audit Sweep Subset Check                | Teach `main_ci_check.py` to accept green merged subsets of recorded batches cleanly.                                                                                                                    |
| **P2**   | todo        | Medium |   M    | 0391   | Stage 3 stops after an overlap wait when merging main into the plan branch conflicts only in the ledgers                                                                 | Aspect 12: Ledger Sync Conflicts                        | Settle ledger-only merge conflicts mechanically after overlap waits.                                                                                                                                    |
| **P2**   | todo        | Medium |   L    | 0395   | Stage 3 works during an overlap wait instead of idling until the blocking pull request merges                                                                            | Aspect 12: Overlap Pre-Execution                        | Execute Stage 3 work while waiting on an overlapping PR instead of idling.                                                                                                                              |
| **P2**   | todo        | Medium |   M    | 0396   | A flow run survives the agent session that started it                                                                                                                    | Aspect 8 / 12: Detached Flow Lifetimes                  | Ensure every flow wrapper/process stays cleanly detached from driver subagent lifecycle.                                                                                                                |
| **P2**   | todo        | Medium |   S    | 0381   | Resuming with a bare holon flow leaves token reduction on: every reviewer fails with cache_control.ttl 400                                                               | Aspect 8 / 12: Token-Reduction Resume Guard             | Prevent bare `holon flow` resume leaving incompatible token-reduction `cache_control.ttl` active.                                                                                                       |
| **P2**   | in-progress | Medium |   S    | 0390   | Two runners can drive the same flow checkpoint at once; nothing locks a flow or a bean against a second launch                                                           | Aspect 11 / 12: Single-Checkpoint Lock                  | Ensure exclusive checkpoint/bean locking against duplicate concurrent launches.                                                                                                                         |
| **P2**   | todo        | Medium |   M    | 0411   | Harness instructions contradict each other on runner switching, model ladders and file size                                                                              | Aspect 11: Contradiction-Free Instructions              | Reconcile harness guidance contradictions on runner switching, model ladders, and file sizes.                                                                                                           |
| **P2**   | todo        | Medium |   L    | 0413   | Coding rules from what the reviewers keep finding, given to the planner and executor up front                                                                            | Aspect 4 / 11: Reviewer Finding Feedforward             | Feed recurring Stage 4 reviewer findings back into planner and executor prompts.                                                                                                                        |
| **P2**   | todo        | Medium |   S    | 0416   | Fix relative quota reset tail scanning, seconds parsing, and watcher keychain lookup                                                                                     | Aspect 8 / 12: Run-247 Quota Reset Parsing              | Fix relative quota reset tail scanning, seconds parsing, and keychain watcher lookup.                                                                                                                   |
| **P2**   | todo        | Medium |   M    | 0735   | Planner and executor are not told which failures are pre-existing main-red and out of scope                                                                              | Aspect 11 / 12: Pre-Existing Failure Triage             | Inform planner and executor which failures are pre-existing on `main` and out of scope.                                                                                                                 |
| **P2**   | in-progress | Medium |   XL   | 0153   | Remove comments and docstrings from all code (Python, shell, JavaScript, build and CI files); make code self-documenting                                                 | Aspect 5: Self-Explaining Code Sweep (at 9.8 / 9.6)     | Target repos already exceed 9.5 (HAC `9.8`, COH `9.6`); sweep remaining non-`# why:` prose only on settled packages (`open_beans` in `invariants.yml`).                                                 |
| **P2**   | todo        | Medium |   M    | 0181   | Use the /_ leaf only when referencing a git branch, never on intent, plan or execution ids                                                                               | Aspect 10: Canonical Ledger Branch Leaf                 | Keep `/_` strictly on branch refs and never inside ledger IDs.                                                                                                                                          |
| **P2**   | draft       | Medium |   S    | 0340   | Revisit the module budget: implications of a strict 200-line default with no overrides                                                                                   | Aspect 2: Strict 200-Line Module Ceiling                | Draft policy decision on stepping module budget ceiling toward 200L without overrides.                                                                                                                  |
| **P2**   | todo        |  Low   |   S    | 0388   | Bean progress shows a stale 'Halted' stage while a role is live, and the triage narrative goes stale                                                                     | Aspect 10: Stale Reporting Accuracy                     | Fix `bean-progress` stale `Halted` reporting while live containers run and automate triage freshness.                                                                                                   |
| **P2**   | todo        | Medium |   M    | 0394   | No unnecessary waiting anywhere in the holon flow: recommendations                                                                                                       | Aspect 12: Wait-Elimination Epic                        | Tracking umbrella for `0395`, `0400`, `0403` pipeline wait elimination.                                                                                                                                 |
| **P2**   | todo        | Medium |   M    | 0402   | A post-merge image rebuild does not disturb flows that are running or starting                                                                                           | Aspect 8 / 12: Live-Flow-Safe Rebuilds                  | Keep post-merge image rebuilds isolated from running or starting flow containers.                                                                                                                       |
| **P1**   | todo        | Medium |   M    | 0942   | Harness: generic runtime-agnostic subagent dispatch recipes so review skills do not depend on Antigravity                                                                | Skills / Tooling                                        |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0941   | HAC: intent-creator antigravity session mounts fail on macOS Docker Desktop (tmpfs under ro bind)                                                                        | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0939   | Executor discard halt reported as no-changes and resumed unchanged                                                                                                       | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0938   | Plan stage accepts a Touch Set directory whose files are all in intent.scope                                                                                             | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0937   | HAC: scoped env instead of process-global os.environ writes, and remove _support_legacy_repo_dir                                                                         | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0936   | Stage 4 reviews a branch with no PR when the PR create fails: the failure is swallowed and the consensus post fails at the end                                           | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0934   | Promote the compatibility-plan check to the wrapper preflight and refuse same-slice add-and-remove                                                                       | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0933   | Introduce ty side by side with mypy in HAC, Coherence and the harness, then retire mypy once ty is clean                                                                 | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0931   | holon intent-check refuses a prototype whose moved or renamed symbols keep out-of-scope references                                                                       | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0928   | Engine base CI gate refuses on queued push-run legs of a main SHA the merge queue already tested green                                                                   | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0927   | Flow runs leave holon-flow-run-*.lock files behind in the target git dirs                                                                                                | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0925   | Flow wrapper and slot keeper hard-code model ladders instead of resolving tiers                                                                                          | Skills / Tooling                                        |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0923   | Audit: chrono_bad counts promotion-order rows in append-only canonical ledgers (Coherence 16, unfixable in place)                                                        | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0916   | HAC ledger re-records intent rows that differ only in created_at, blocking lossless promotion                                                                            | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0915   | Audit import-cycle check misses cycles that run through a package **init**.py                                                                                            | CLI / Telemetry                                         |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0912   | Harness scripts reach siblings through 26 sys.path inserts and 76 noqa E402: make them importable packages                                                               | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0909   | HAC calibration scores EV per PR on a capped scale, so splitting one improvement inflates EV per slot-hour                                                               | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0908   | Investigate maximising impact and expected value per slot-hour while minimising entropy and risk                                                                         | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0907   | Session-start check that the merge-queue watcher is running                                                                                                              | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0906   | Merge-queue watcher script: poll both targets for merged PRs and run post-merge per batch                                                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0904   | Engine leaves its own pending ledger rows uncommitted, so the next Stage 4 target sync and every resume refuse a dirty worktree                                          | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0902   | pr_readiness.py reports READY for a PR that has already merged                                                                                                           | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0900   | Harness: launch_readiness skips overlap checks for source files under any ledger/ directory                                                                              | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0898   | Host-wide limit of two concurrent full-suite pytest runs across drafters and flow Stage 3 (CF-0185)                                                                      | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0897   | Stage 3 executor git commands time out under host load and leave a stale index.lock that breaks the resume                                                               | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0894   | Harness has 15 source files over 350 lines and 4 over 900: take them to 0 by split or port to HAC                                                                        | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0888   | Audit flags an improvement that has taken more than 2 attempts without large increments                                                                                  | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0887   | Inventory harness learnings and their target home in holon-agentic-coder                                                                                                 | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0886   | Coordinator check: flag fewer than 8 live flows with no drafter running                                                                                                  | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0883   | Merge queue requires every macOS leg and a 'macOS gate' context two workflows share; no merge_group run has been seen yet                                                | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0882   | Ready-to-merge comment supersedes on-hold comment on halted PRs                                                                                                          | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0881   | Coherence: scrub_sensitive_data leaves headers given as name and value pairs                                                                                             | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0880   | Coherence: scrub_string leaves a private_key query value that scrub_payload redacts                                                                                      | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0879   | Coherence: scrub_payload leaves an api_key inside a JSON-encoded string value                                                                                            | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0878   | Coherence: scrub_string leaves an opaque bearer token in an Authorization header line                                                                                    | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0877   | Coherence: scrub_string leaves a JSON-quoted aws_secret_access_key value                                                                                                 | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0872   | HAC main-push macOS legs are cancelled after 15-22 min with no runner and stay red until a hand rerun                                                                    | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0870   | Coherence: run PR workflows on merge_group so main can require status checks                                                                                             | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0868   | HAC test order fragility: a test module importing flow.review.approval_fingerprint or loop_state before flow.review.loop makes 2 test_loop.py tests fail in a serial run | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0864   | Batch readiness combined check runs the full suite locally for 70 min, lands after the merge and gives a red with no failing tests                                       | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0862   | Host sleep on battery kills every running flow with no record; the wrapper detects sleep and flows resume on wake                                                        | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   L    | 0861   | Stage 3 resume fails when the partial execution branch exists only locally: it reads refs/remotes/origin/<branch> after a failed push                                    | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0860   | Flow wrapper reuses a refused launch's flow worktree at its old base, so the overlap check sees main's newer commits as another flow's changes                           | General                                                 |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0856   | HAC Stage 3 test measurement times out at 900 s on every flow based on bc9eec7d or later                                                                                 | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0853   | Flow wrapper runs an intent against the default HAC target when --target-worktree is omitted, even if none of its scope files exist there                                | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0844   | Flow wrapper probes the runner quota and honours an account-wide quota marker before Stage 1                                                                             | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0838   | Flow driver records the batch readiness row itself when two or more PRs in one target are ready (CF-0162)                                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   L    | 0813   | Auto-continue on resourcing CI/test failures and clear stale On-hold PR comments on resume                                                                               | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0687   | KB failure-mode add/add conflicts still need a hand pass: resolve_known.py skips kb/failure_modes                                                                        | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0685   | Harness: reject bean IDs, low budget headroom, and unverified ratchets in flow preflight                                                                                 | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0671   | Harness: enforce antigravity-agent default in run_holon_flow.py and probe via run_preflight_probe                                                                        | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0655   | Flow resume runs a mechanical preflight: plan-tip ancestry and the target pre-push gates on flow artifacts                                                               | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0654   | Flow state files and post-merge next recommendations are derived from live PR and checkpoint state                                                                       | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0653   | Post-merge image rebuild is single-flight and runs only when the merge changed an image input                                                                            | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0652   | Role images record their source commit and a merged engine fix that is not in the running image is reported at post-merge and at flow launch                             | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0651   | Killed flow wrapper takes holon flow down on a closed pipe and orphans its container                                                                                     | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0649   | PR review consensus degrades to COMMENTED when the bot account is also the PR author (GitHub self-approval 422)                                                          | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0648   | Pre-launch intent scope check: coordinator-drafted intents list every file a gate or reader change must touch                                                            | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0641   | Audit log entry is written once, last, with its timing table or an explicit supersede marker                                                                             | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress | Medium |   M    | 0633   | Squash merges add Co-authored-by agent trailers and Coherence lacks hook setup                                                                                           | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0628   | Pre-launch overlap guard scans all parked flow Touch Sets on disk                                                                                                        | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0624   | Stage 4 touch_set_violation strands unpushed commits and lacks bounded re-plan recovery                                                                                  | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0613   | Review loop prints zero non-defect churn and hides Reviewer 2 and 3 verdicts in flow logs                                                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0609   | Merge of main lands on every approved PR head seconds before the human merge                                                                                             | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0605   | Wrapper refuses a foreground flow run; the CF-0036 rule was broken again two hours later (CF-0038)                                                                       | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0604   | Queue order: critical and high harness beans (0590, 0596, 0600, 0579, 0581) are untouched while about 25 self-doc slices ran                                             | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0585   | Reject deleted or missing file paths in check_module_budgets.py and prune dead calibration.py cap                                                                        | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0584   | Consolidate 12 flat calibration_*.py siblings into calibration/ and break calibration_self_check cycle                                                                   | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0582   | Self-explaining gate: sweep open PR heads when the gate lands; measure by AST, not text                                                                                  | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0578   | Git guard and hooks must cover the REPL shell, not only the Bash tool                                                                                                    | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0577   | Hooks validate the working tree, not the staged commit; a staged-bad row landed (CF-0021)                                                                                | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0559   | Resolver-halt runbook and ledger line until bean 0549 lands                                                                                                              | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0552   | Flow calibration-in-diff gate fails when the PR diff exceeds GitHub's 300-file limit                                                                                     | General                                                 | Found while resuming bean 0506 (PR                                                                                                                                                                      |
| **P1**   | todo        |  High  |   M    | 0551   | Flow review stage drops uncommitted edits left in the flow worktree                                                                                                      | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0550   | Reshape the harness failure ledger into the target repositories' existing ledger and knowledge base                                                                      | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   L    | 0545   | Backfill picker launches flows that park at admission; pre-check touch sets and record each pick                                                                         | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0540   | Split conftest.py: each test module owns its setup                                                                                                                       | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0536   | Unify structured logging, bound checkpoint context.logs, and remove FlowCheckpoint dual-writes                                                                           | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0532   | Add Docker resource limits, read-only intent mount, 0o600 secret permissions, and Dockerfile pinning                                                                     | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0523   | A flow parked at Stage 3 is resumed by hand when its blocker merges; record the blocker and resume on its state change                                                   | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0522   | A rerun after a post-approval conflict restarts a full review from the review stage and keeps running after the PR merges                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0521   | Main-push gate runs the full suite when the merged PR head job is still running; wait for it instead                                                                     | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0520   | Stage 3 admission blocks on shared file paths, not on a real merge conflict; one open PR parks several flows                                                             | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0515   | Ledger reorder (0436) conflicts with every merge to main and the resolvers keep main order, silently undoing it                                                          | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0513   | Stage 5 restore of the starting branch fails on pending ledger rows and withdraws a fresh approval on a bookkeeping-only head                                            | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0509   | Verify a performance flow CI saving on main after it merges and record it                                                                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0505   | Child PRs of a decomposed plan run CI against the plan branch's stale copy of main                                                                                       | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0503   | Review loop approves a flow PR whose measured acceptance criteria are not met                                                                                            | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0502   | Planner touch set adds files outside the intent scope and blocks admission on a sibling flow                                                                             | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0499   | Calibration report records, per flow, CI runs, review iterations and how many were churn                                                                                 | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0498   | A unit test measures the live tree against the live budget file, so it duplicates the hygiene gate in three jobs and fails every open PR after a budget merge            | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0497   | Review loop re-runs the full ensemble 9 times on a CI failure the resolver reported as not fixable in code                                                               | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0495   | Resumed flow wrote no progress to its log, and Stage 5 overran its budget by counting the CI wait                                                                        | General                                                 |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0494   | A fresh iteration-4 approval was withdrawn at the merged-head gate on a stale fingerprint and then re-reported                                                           | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0493   | An approved PR shows CLEAN but breaks main's hygiene after a budget-tightening merge                                                                                     | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0492   | A flow edited a file outside its intent scope and the review passed it                                                                                                   | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0490   | holon flow resume with --checkpoint silently ignores an amended intent file                                                                                              | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0489   | Module line budget: default 400 for now, then step down by 50 per pull request to 250, decomposing at each step                                                          | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0487   | Overlap wait is silent in the flow log: the wrapper prints only 'exited with non-zero code 1' while it waits                                                             | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0485   | A flow's module_budget_change intent field does not clear the CI hygiene budget gate                                                                                     | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0483   | Measure runner and model wall time on comparable flows to choose the default                                                                                             | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0482   | Estimate a performance change's saving from history before launching its flow                                                                                            | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0481   | A flow whose intent scope overlaps a flow in flight is launched anyway and holds a concurrency slot while it waits                                                       | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0480   | A network outage at pre-flight ends the flow wrapper and the flow idles until someone relaunches it                                                                      | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0479   | Parent pull request of a decomposed plan is re-reviewed in full after every child was approved                                                                           | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0477   | Overlap-exit relaunch without --checkpoint restarts split-calibration-package from intent four times                                                                     | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0476   | Local-flow overlap polling relaunches holon flow every minute, logs false clear, and bloats checkpoint logs                                                              | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0474   | Flow integration of a plan branch into its execution branch refuses an append-only executions.jsonl merge as 'not a pure ledger append'                                  | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0473   | Flow push of a parent branch is rejected after a child PR merges into it (stale local parent, no fetch before push)                                                      | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0468   | run_holon_flow.py exits on a Stage 3 overlap refusal instead of waiting it out                                                                                           | Skills / Tooling                                        |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0467   | Per-merge record commits make up 60 of the last 92 harness commits                                                                                                       | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0466   | A flow stage that needs Docker aborts the moment the daemon is down instead of waiting                                                                                   | Build / DevEx                                           |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0465   | Harness beans, skills and the audit instruction sit uncommitted in the working tree                                                                                      | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0463   | Stage 2 planner collapses file-scoped intents into directory touch-set entries that broaden Stage 3 overlap                                                              | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0462   | Epoch-second stage and plan IDs collide across concurrent flows                                                                                                          | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0458   | Ready pull requests are hand-synced before each merge and merged before that pipeline ends                                                                               | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        | Medium |   M    | 0455   | post-pr-merge rebuilds holon-coherence on hac merges, collides on burst merges, and skips triage                                                                         | Build / DevEx                                           | Three operational defects in `.agents/skills/post_pr_merge/SKILL.md` and                                                                                                                                |
| **P1**   | todo        |  High  |   M    | 0450   | Stage 4 review_local drops TestMeasurement.output_excerpt and preempts pending GitHub CI with slow host test runs                                                        | Flow / Architecture                                     | When any reviewer objects in Stage 4 (`flow/review/loop.py:374-386`), the review loop probes GitHub CI once without                                                                                     |
| **P1**   | todo        |  High  |   M    | 0448   | end_of_flow_sync._reenter_review_and_calibrate leaves stale calibrate=SUCCESS, causing nested Stage 5 rerun and bogus consensus withdrawal                               | Flow / Architecture                                     | When `end_of_flow_sync._reenter_review_and_calibrate` re-enters Stage 4 (`FlowStage.REVIEW`) after an end-of-flow target                                                                                |
| **P1**   | todo        |  High  |   L    | 0447   | Run Workspace survival via one shared child unit pass or separate CI jobs                                                                                                | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0446   | Stage 3 admission blocks SPLIT parent plans on union touch set before decomposition                                                                                      | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0445   | End-of-flow sync leaves checkpoint stuck at completed during Stage 4/5 re-entry                                                                                          | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0441   | Stage 5 final_head_ci reports unknown on bookkeeping-gated or transient-probe heads                                                                                      | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0439   | Stage 4 resolver edits out-of-scope files and reacts to timing-gate CI failures                                                                                          | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0436   | Sort the three ledgers into chronological order once, and keep them sorted                                                                                               | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0432   | A resolver turn aborted with code -6 leaves unsalvaged edits and an error that blames a harmless warning                                                                 | Ledger / Observability                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0429   | Validate .beans/ header ID, title uniqueness, and filename consistency in pre_commit_check.py                                                                            | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0428   | Use PR-own 3-dot diff instead of 2-dot diff in ci_final_head and touch-set inspection                                                                                    | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   M    | 0426   | Fix run_holon_flow slug truncation, bean-progress truncated-slug attribution, and subagent intent rewrites                                                               | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0425   | Review iterations on claude-fable-5-2 take three times as long as on claude-opus-5-5                                                                                     | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0423   | Two agent sessions launch flows into one workspace with no shared registry, cap or log                                                                                   | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | todo        |  High  |   L    | 0422   | An --allow-overlap override is sticky: kept in the checkpoint and inherited by every later sub-intent and resume                                                         | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P1**   | in-progress |  High  |   M    | 0421   | Executor killed with exit code -9 when concurrent role containers exhaust the shared Docker VM memory                                                                    | Flow / Architecture                                     |                                                                                                                                                                                                         |
| **P2**   | in-progress |  High  |   L    | 0847   | Held-out open-task floor file cites a closed bean and the floor is not confirmed by the maintainer                                                                       | Architecture / Quality                                  |                                                                                                                                                                                                         |
| **P3**   | todo        |  Low   |   M    | 0141   | Tune vmlx prefill and decode levers for both Qwen3.8 models, crash-safe                                                                                                  | Out of Audit Scope (Local LLM)                          | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): host vMLX prefill/decode tuning.                                                                                    |
| **P3**   | todo        |  Low   |   L    | 0142   | Extensive real-workload benchmark: Qwen3.8-27B-JANG_4D vs Qwen3.8-Flash-Next-JANG_4M for agentic coding                                                                  | Out of Audit Scope (Local LLM)                          | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): local Qwen3.8 vs Flash-Next benchmark.                                                                              |
| **P3**   | in-progress |  Low   |   S    | 0215   | Deterministic beans-to-GitHub-Issues importer and real-data dry run                                                                                                      | Out of Audit Scope (Issues Migration)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): beans-to-GitHub-Issues importer.                                                                                    |
| **P3**   | in-progress |  Low   |   M    | 0216   | Holon flow references and drives GitHub Issues (assign on intent, close on merge)                                                                                        | Out of Audit Scope (Issues Migration)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): `holon flow` GitHub Issues integration.                                                                             |
| **P3**   | todo        |  Low   |   S    | 0217   | GitHub Issues tracking for holon-coherence: labels, guidance and import                                                                                                  | Out of Audit Scope (Issues Migration)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): Coherence GitHub Issues labels/import.                                                                              |
| **P3**   | todo        |  Low   |   M    | 0218   | Port harness skills and guidance to GitHub Issues and sequence the harness retirement                                                                                    | Out of Audit Scope (Issues Migration)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): harness skill port & retirement.                                                                                    |
| **P3**   | todo        |  Low   |   M    | 0317   | GitHub Projects kanban board over the target repositories' issues                                                                                                        | Out of Audit Scope (Issues Migration)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): GitHub Projects v2 kanban board.                                                                                    |
| **P3**   | in-progress |  Low   |   M    | 0435   | dev-env improvements and cross-platform fixes                                                                                                                            | Out of Audit Scope (dev-env)                            | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): dev-env dotfiles/Ansible improvements.                                                                              |
| **P3**   | todo        |  Low   |   M    | 0451   | dev-env CI lacks ci_bookkeeping_gate and runs test-unit (macos-latest) serially, causing 15+ min Stage 5 overruns                                                        | Out of Audit Scope (dev-env)                            | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): dev-env CI bookkeeping gate.                                                                                        |
| **P3**   | in-progress |  Low   |   M    | 0350   | Enable Claude Code code mode (CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1) for every Claude run                                                                                 | Out of Audit Scope (Experimental Flag)                  | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): experimental Claude Code mode flag.                                                                                 |
| **P3**   | todo        |  Low   |   M    | 0352   | Push GitHub PR events through gh webhook forward, with cheap polling as the fallback                                                                                     | Out of Audit Scope (Webhook Stopgap)                    | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): `gh webhook forward` stopgap.                                                                                       |
| **P3**   | todo        |  Low   |   M    | 0512   | Push PR-merged events to wake the agent and automatically run post-pr-merge                                                                                              | Out of Audit Scope (Webhook Automation)                 | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): PR-merged webhook push daemon.                                                                                      |
| **P3**   | todo        |  Low   |   L    | 0576   | Live web dashboard that pushes every bean and flow state, replacing on-demand progress tables                                                                            | Out of Audit Scope (Web Dashboard)                      | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): live push web UI for beans.                                                                                         |
| **P3**   | in-progress |  Low   |   S    | 0646   | install_holon image build fails on agent-pi npm TLS certificate (UNABLE_TO_VERIFY_LEAF_SIGNATURE) after PR #459 merge                                                    | Out of Audit Scope (Unused Agent)                       | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): `agent-pi` npm TLS image failure.                                                                                   |
| **P3**   | todo        |  Low   |   XS   | 0658   | gh prints an event-listen hint block on stdout, contaminating scripted reads                                                                                             | Out of Audit Scope (CLI Hint Hygiene)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): `gh` stdout event-listen hint strip.                                                                                |
| **P3**   | todo        |  Low   |   XS   | 0231   | PR #124 deferred nit: exhausted-budget error string interpolates raw (possibly negative) review_iterations_done                                                          | Out of Audit Scope (Cosmetic Nit)                       | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): PR #124 cosmetic error-string nit.                                                                                  |
| **P3**   | todo        |  Low   |   XS   | 0269   | Deferred nits from the holon-agentic-coder PR 158 review loop                                                                                                            | Out of Audit Scope (Cosmetic Nits)                      | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): PR #158 minor wording/helper nits.                                                                                  |
| **P3**   | draft       |  Low   |   M    | 0398   | A flow blocked only by an approved pull request can start from that pull request's head                                                                                  | Out of Audit Scope (Unapproved Draft)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): speculative draft stacking on unmerged PR head.                                                                     |
| **P3**   | todo        |  Low   |   XS   | 0488   | bean-progress lists a non-flow worktree as a bean row                                                                                                                    | Out of Audit Scope (Cosmetic Display)                   | Deferred (outside ecosystem-audit self-improvement scope per 2026-12-07 directive): hide non-flow worktree row in `bean-progress`.                                                                      |

---

## Recommended Next Execution Sequence

**Checkpoint (2026-12-07, post HAC #662–#667 `e5ee26ef5`, COH #153 `d64ba5740`, & audit `15-57-19Z`):** Prioritise ONLY
beans directly closing 12-aspect gaps or self-improvement bottlenecks identified by
`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md` (HAC mean `9.10/10`, COH mean `9.25/10`, target `9.5+/10`). All
`OUT_OF_AUDIT_SCOPE` beans remain deferred (`P3`) and excluded from backfill.

**Ordered ecosystem-audit self-improvement execution waves (aspect, score -> gap to 9.5):**

1. **Finish In-Flight Audit Flows (`0384` v2 `#668`, `0392` v3, `0802` `#664`, `0747` s5 `#672`, `0713` s11–s13
   `#673`/`#670`/`#671`):** Resume/land `PR #670` (READY), `#668`, `#664`, `#672`, `#673`, `#671`, and `0392` v3 cleanly
   through Stage 5.
2. **Top Audit Recommendations & Harness/CI Bottlenecks (`0807`, `0808`, `0810`, `0809`, `0790`, `0794`, `0685`, `0791`,
   `0775`, `0696`, `0739`):** Fix `0807` + `0808` (harness `main_ci_check.py`/`flow_base_ci.py` `schedule` & pre-step
   capacity-cancel handling + `1200 s` pending budget), `0810` (Stage 4 skip 3-reviewer re-run when `diff_gate_holds` +
   `HOLON_REVIEW_CI_WAIT_SECONDS`), `0809` (`ci_head_checks.py` `schedule` exclusion), `0790` (COH real open-defect
   held-out tasks), `0794`/`0685`/`0791`/`0775`/`0696`/`0739`.
3. **Aspect 10 / 12 Telemetry & Loop Closers (`0811`, `0812`, `0403`, `0383`, `0759`, `0412`, `0636`, `0620`):** `0811`
   (live `agy 1.5.25` `tool_call_count` / `tool_call_failure_rate`), `0812` (tighten `check_shallow_wrappers.py` `310`
   ceiling), `0403` (`64.9%` bookkeeping/sync + COH gate), `0383` (Stage 5 CI `Analyze (python)` + merged-head `33.3m`
   failures), `0759`, `0412`, `0636`/`0620` (`HOLON_LEDGER_BOT_TOKEN`).
4. **Aspect 1 / 2 / 3 / 4 / 6 / 7 Structural Closers (`0.1–1.1` gaps to `9.5`):** `0746` (HAC 17 modules `>350L`),
   `0531` (HAC 15-module `flow <-> entrypoint` SCC & pure `FlowContext`), `0379` (last `flow/__init__.py`), `0747`
   (remaining `check_no_harness_references.py` + `22` `PLR` `noqa`), `0223` & `0533`, `0270`, `0637` & `0537`, plus
   `0792`, `0793`, `0796`, `0800`.
