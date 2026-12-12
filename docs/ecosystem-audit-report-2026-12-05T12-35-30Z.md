# Holon Ecosystem Architecture & Source-Code Audit (2026-12-05T12:35:30Z)

**Trigger:** fifth-merge self-improvement audit; 7 PRs merged since
[ecosystem-audit-report-2026-12-05T11-47-50Z.md](ecosystem-audit-report-2026-12-05T11-47-50Z.md): coherence `#125`
`cff1cd0`, `#126` `b41971a`, `#127` `2695b18`, `#128` `b04a929`, `#129` `5b3e6ef`; HAC `#597` `268a5962e`, `#598`
`d2c8d6a52`.\
**Method:** `ecosystem_audit.py --ref origin/main` in script-managed throwaway detached worktrees (never `apps/*/main`);
HAC against the latched baseline `todo/ecosystem-baseline-hac.json`. JSON:
`todo/ecosystem-audit-report-2026-12-05T12-35-30Z-hac.json`,
`todo/ecosystem-audit-report-2026-12-05T12-35-30Z-coh.json`. Flow timing from the 7 `todo/flow-*.log` files of the
merged PRs, PR create/merge times and `main` workflow runs from GitHub; coordinator ledger rows CF-0128..CF-0129. Target
`9.5+ / 10` per aspect (advisory).

---

## 0. Headline

- **Both `main` branches are green.** HAC `d2c8d6a52` (#598): Unit, Integration, Hygiene, Make, Docker Build, CodeQL,
  Promote Ledger and one `Test - Stress` run passed; a second `Test - Stress` run was still running at audit time. The
  last red, `Workspace survival` on `268a5962e` (canary test pollution, run 47517285112), is the defect #598 fixed.
  Coherence `5b3e6ef`: every workflow green on the #126-#129 sweep head, and the batch readiness verdict for the sweep
  was recorded before the merge (0749 ledger, 3 rows).
- **Coherence improved on 6 aspects** (mean 8.81 -> 8.93) and now meets 9.5 on Resilience and Security. HAC code is
  unchanged (#597 and #598 touch tests only); its gains are process: green `main` and the red-`main` launch gate.
- **The single largest waste this window was HAC #597's review loop:** 4 full iterations (47.5 min, 4 CI runs) on a
  base-branch canary failure the resolver could not fix in its touch set, then a halt (0497, extended).

---

## 1. Metrics (current vs previous report)

| Metric                               | `holon-agentic-coder@d2c8d6a52`          | `holon-coherence@5b3e6ef`                     |
| ------------------------------------ | ---------------------------------------- | --------------------------------------------- |
| Non-test files / LOC                 | 479 / 67,166 (=)                         | 103 / 13,659 (+3 / +65, #125 split)           |
| Test files / LOC / tests             | 513 / 133,458 / 6,136 (=)                | 100 / 26,562 / 1,365 (+5 / +1,124 / +66)      |
| Return-typed / typechecker           | 100.0% / mypy gated                      | 98.8% / mypy (=)                              |
| Files >200 / >350 / >400 / >900      | 95 / 17 / 14 / 0 (=)                     | 14 / **5** / **2** / 0 (was 14 / 6 / 3 / 0)   |
| Max CC / max nesting / noqa          | 19 / 6 / 25 (=)                          | **14** / **5** / **5** (was 16 / 7 / 6; #128) |
| Shallow wrappers                     | 244 (5.9%) (+1)                          | 53 (6.5%)                                     |
| Budget overrides over/orphan/stale   | 0 / 1 / 6 (=)                            | 0 / 0 / 5 (=)                                 |
| Bare / broad except / silent pass    | 0 / 144 / 0 (=)                          | 0 / **5** / 0 (was 13; #129 ratchet)          |
| Docstrings / `# why:` / other prose  | 9 / 939 / 3 (=)                          | 0 / **14** / 0 (was 10)                       |
| `sys.exit` / direct env reads        | 63 / 76 (=)                              | 30 / 5 (=)                                    |
| `unittest` imports / tests >900L     | 0 / 0                                    | **0** (was 3; #127) / 0                       |
| Import SCCs / top hub / unimported   | 1 / `flow` 177 / 0                       | 0 / `holon_coherence` 136 / 0                 |
| Unpinned Actions / Docker FROM       | 0 / 0                                    | 0 / 0                                         |
| Pending fragments files/rows; chrono | 780 / 9,398 (+6); 0                      | 204 / 1,913 (+15); 16                         |
| Reverts / guardrail touches (w=50)   | 0 / 6                                    | 0 / 8                                         |
| Touch-set precision / recall         | 0.944 / 0.892                            | 0.990 / 0.989                                 |
| EV error median / bug drag           | 13.43 / 23                               | 0.59 / 0                                      |
| Held-out pass@1                      | 0.952 (40/42) at `d2c8d6a52`             | NOT_MEASURED (no entrypoint; 0745 in flight)  |
| Duration median / tokens             | 917.8 s / NOT_MEASURED                   | 287.2 s (was 273.9 s) / NOT_MEASURED (0748)   |
| `main` CI                            | **green** (one Stress run still running) | green                                         |

**Baseline latch (HAC):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files` 423 -> 780). Other
NOT_MEASURED (both): tool-call failure rate, context compaction loss, test flakiness rate, patch-to-verdict latency,
tokens per verified merge (new bean **0759** for flakiness and latency).

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory): gap to 9.5 and the bean that closes it

| #   | Aspect                        | HAC (delta)      | gap | COH (delta)      | gap | Bean that moves it to 9.5                                                                                                                                                                            |
| --- | ----------------------------- | ---------------- | --- | ---------------- | --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.8 (=)          | 0.7 | 9.3 (=)          | 0.2 | HAC: **0531** (last SCC `entrypoint.execution_workspace` <-> `flow`, `flow` fan-in 177). COH: **0758** (new: root `__init__` eagerly imports 7 subsystems, fan-in 136).                              |
| 2   | Modularity & sizing           | 8.5 (=)          | 1.0 | 8.9 (+0.2)       | 0.6 | HAC: **0746** (17 files >350), **0713** (244 wrappers), **0537** (6 stale + 1 orphan). COH: **0719** (`ci_timing_gate.py` 486, `start.py` 428 in flight, 3 more >350), **0637** (5 stale).           |
| 3   | Complexity & control flow     | 9.2 (=)          | 0.3 | 9.3 (+0.4)       | 0.2 | HAC: **0747** (four CC 19, 25 noqa). COH: **0741** (CC 14 meets the bar; nesting 5 > 4).                                                                                                             |
| 4   | Clean code & idiomatic Python | 8.7 (=)          | 0.8 | 8.6 (=)          | 0.9 | HAC: **0223** (76 env reads), **0534** (63 `sys.exit`), **0533**. COH: **0743** (98.8% typing, 30 `sys.exit`).                                                                                       |
| 5   | Self-documenting code         | 9.8 (=)          | —   | 9.0 (+0.1)       | 0.5 | HAC at bar. COH: **0757** (new: a per-scope test forbids `# why:`), **0608** (restore lost reasons).                                                                                                 |
| 6   | Extensibility & seams         | 8.6 (=)          | 0.9 | 8.9 (=)          | 0.6 | HAC: **0533** / **0223** (runtime env from `env_registry`). COH: **0758** (import-light root so subsystems plug in independently); 0527 done; CLI already uses per-command `set_defaults(handler=)`. |
| 7   | Verification & determinism    | 9.4 (+0.2)       | 0.1 | 9.3 (+0.4)       | 0.2 | Both: **0759** (new: flake rate and patch-to-verdict latency are NOT_MEASURED). HAC: **0737** (#598 merged, closing), **0704**.                                                                      |
| 8   | Resilience & failure modes    | 9.5 (=)          | —   | 9.5 (+0.4)       | —   | Both at bar. HAC's next lever: 144 broad excepts (ratcheted).                                                                                                                                        |
| 9   | Security & guardrails         | 9.5 (=)          | —   | 9.5 (+0.2)       | —   | Both at bar (#126 proxy container: `--cap-drop ALL`, `no-new-privileges`, limits).                                                                                                                   |
| 10  | Observability & knowledge     | 8.1 (=)          | 1.4 | 7.8 (-0.1)       | 1.7 | HAC: **0636** (780 pending), **0748** (tokens null), **0412**. COH: **0620** (204 pending, 16 chrono), **0748**. Both pending beans wait on the maintainer setting `HOLON_LEDGER_BOT_TOKEN`.         |
| 11  | Self-improvement efficacy     | 9.2 (=)          | 0.3 | 8.6 (=)          | 0.9 | HAC: **0714** (EV error 13.43), **0715** (held-out open-defect tasks). COH: **0745** (benchmark entrypoint, flow in flight).                                                                         |
| 12  | Loop efficiency & economics   | 6.8 (+0.4)       | 2.7 | 8.5 (-0.1)       | 1.0 | HAC: **0497** (#597: 47.5 min re-reviews on a base failure), **0754** (base-CI in the engine), **0409**, **0414**, **0478**. COH: **0409** (#129), **0716** (#125 exit 1), **0748**.                 |
|     | **Mean (12 aspects)**         | **8.84** (+0.05) |     | **8.93** (+0.12) |     | At or above 9.5: HAC Self-doc, Resilience, Security; coherence Resilience, Security (new).                                                                                                           |

### What moved and why

- **COH Resilience 9.1 -> 9.5:** #129 narrowed broad excepts 13 -> 5 and added a symbol-keyed shrink-only ratchet; each
  kept boundary carries a `# why:` reason.
- **COH Security 9.3 -> 9.5:** #126 runs the proxy container (which holds the CA key) with all capabilities dropped,
  `no-new-privileges` and resource limits (0742 closed).
- **COH Complexity 8.9 -> 9.3:** #128 cut max CC 16 -> 14 and nesting 7 -> 5; nesting is still 1 above the bar (0741).
- **COH Verification 8.9 -> 9.3:** #127 removed the last 3 `unittest` imports (0706 closed); +66 tests; `main` green.
- **COH Modularity 8.7 -> 8.9:** #125 split `commands/agents.py` 451 -> 310 (>350 6 -> 5, >400 3 -> 2).
- **COH Self-doc 8.9 -> 9.0:** `# why:` reasons 10 -> 14 (from #129).
- **COH Observability 7.9 -> 7.8:** pending fragments 189 -> 204 with promotion still unconfigured.
- **COH Loop 8.6 -> 8.5:** 2/5 first-pass approvals (8/8 last window); 9 iterations for 5 PRs, 8 of them answering real
  findings (#126 critical, #127 wrapper, #129 nit); 1 full re-review on an unchanged diff (#129); #125 exited 1 after a
  successful calibration because it was merged during Stage 5. Median 5-stage wall time 18.4 min (was ~13).
- **HAC Verification 9.2 -> 9.4:** `main` green again after about 2.7 h red (#597 restored the import, #598 fixed the
  canary pollution).
- **HAC Loop 6.4 -> 6.8:** the 0740 pre-flight gate (`preflight:main-ci`, about 1 s) now stops launches and resumes on
  red `main`, the class that cost 236 min last window; #598 went through all 5 stages in 25 min with a first-pass
  approval. Held back by #597's 47.5 min of churn iterations.
- **Unchanged:** every HAC static metric (code untouched); coherence Architecture, Clean code, Extensibility,
  Self-improvement.

---

## 3. Per-step timing (flows of the 7 merged PRs)

Minutes. COH: #125-#129. HAC: #597 (`hac-main-red-batch-fix`), #598 (`hac-review-cli-patch-pollution`).

| Step                                     | COH n / median / longest                          | HAC #597 / #598                               | Class              |
| ---------------------------------------- | ------------------------------------------------- | --------------------------------------------- | ------------------ |
| Pre-flight incl. `main-ci` gate          | 5 / 0.02 / 0.02                                   | 0.0 / 0.02                                    | working            |
| Stage 1 intent                           | 5 / 0.3 / 0.3                                     | 0.3 / 0.3                                     | working            |
| Stage 2 plan                             | 5 / 2.6 / 3.3                                     | 2.0 / 1.9                                     | working            |
| Stage 3 execute                          | 5 / 6.0 / 9.3                                     | 13.5 / 12.2                                   | working            |
| Stage 4 review                           | 5 / 7.0 / 16.0                                    | ~90 (halted) / 8.2                            | working + CI wait  |
| Review iterations (total / first-pass)   | 9 / 2 of 5                                        | 5 / 1                                         |                    |
| Iterations on findings                   | 4 (#126 x2, #127, #129)                           | 0 / 0                                         | working            |
| Full re-review with no reviewable change | 1 (#129, 1.6)                                     | 4 (#597, 47.5 incl. 4 CI runs)                | churn (0409, 0497) |
| Stage 5 calibrate                        | 5 / 1.9 / 4.9                                     | refused on resume (review not recorded) / 2.3 | working / churn    |
| End-of-flow sync                         | #125 exit 1 on a merged PR (UNKNOWN x3)           | —                                             | churn (0716)       |
| Flow end to human merge                  | #125 merged mid-Stage 5; #126 2.6; #127-#129 8-13 | #597 ~8 after the halt; #598 ~1               | waiting on a human |
| Per-reviewer turn, resolver vs CI split  | NOT_MEASURED                                      | NOT_MEASURED                                  | 0412               |

Churn to reach both gates (pipeline pass + consensus pass): coherence 1 extra review iteration in 5 flows (1.6 min), 0
extra pipeline runs; HAC #597 4 extra iterations and 4 extra CI runs (47.5 min), #598 none.

---

## 4. Process changes since the last audit

- **Batch readiness ledger** (0749, `76a5145`): `.agents/ledger/batch-readiness.jsonl` recorded 3 verdicts for the
  #126-#129 sweep on base `cff1cd0`, and `main` stayed green after the 4-PR merge. Working as intended.
- **Base-CI pre-flight gate** (0740, `4b17b67`; renamed `--main-red-fix` -> `--repairs-base`, 0755, `67c8144`): every
  launch now logs `preflight:main-ci (ok, ~1 s)`; the engine half (per-intent `repairs_base` field, child intents) is
  0754 (todo). The wrapper also logs a spurious `preflight (stopped, 0.0 s)` before the gate (0412, extended).
- **Post-merge prune script** (0730/0732): branch pruning runs through `post_merge_prune.py`, fail-closed.
- **`main_ci_check` dedupe** (0752, `9768630`): appends to the open main-red bean instead of logging a duplicate (0751
  was scrapped as a duplicate of 0737 before the fix).
- **`todo/` and `.subagent/` cleanup** (0756, in progress): the bean was created at 12:33Z with an empty Notes and
  Acceptance; `check_main_worktrees.py` now fails on untracked `todo/` in a main worktree (0753).
- **Bean acceptance layout** (0750, `bd24e40`): `intent_coverage.py` reads Acceptance headings at levels 2-4 and
  `new_bean.py` emits a top-level `## Acceptance`. Two refused launches (CF-0128, caused by the previous audit's beans,
  and CF-0129) show the layout is still only checked at launch: **0760** (new) checks it at commit and adds
  `stamp.py note`.
- **Coherence `pull --ff-only` failure (#126-#129 post-merge):** the coherence git config is clean (one
  `branch.main.merge`, one `remote.origin.fetch`), so this is not a duplicate-merge config bug. It is the shared
  `FETCH_HEAD` race already logged as 0595 (0507 is its duplicate): four coherence flows and an image build were
  fetching into the same common git directory. 0595 is extended: all five skills that run `pull --ff-only origin main`
  must switch to `fetch` + `merge --ff-only origin/main`.

---

## 5. Done well

- Coherence closed four beans in one sweep (0742, 0706, 0744, plus 0711 earlier) with every finding in review a real
  defect, and the merge sweep was checked as a batch first.
- HAC `main` was repaired by two small, single-purpose flows; #598 was first-pass in 25 min.
- No flow was launched on red `main` after the 0740 gate landed (0 discarded executions, against 5 runs / 236 min last
  window).
- Every flow kept a wrapper log; 0 reverts in both repos; no `--skip-review` use.

## 6. Could be better

- A base-branch failure still drives full review iterations until the loop halts (0497 + 0754).
- A merged PR still ends the flow as failed (0716: #573, #124, #125).
- A coherence test forbids the `# why:` comments the invariant allows (0757).
- The coherence package root imports every subsystem (0758).
- Flakiness and patch-to-verdict latency are still unmeasured, so Verification cannot be scored at 9.5 (0759).
- Observability is the lowest aspect in both repos and is blocked on one maintainer action (`HOLON_LEDGER_BOT_TOKEN`,
  0636 / 0620).

## 7. Remediation matrix

| Gap                                                           | Bean                               |
| ------------------------------------------------------------- | ---------------------------------- |
| Coherence self-doc test forbids `# why:`                      | **0757** (new, high)               |
| Coherence root `__init__` eager imports (hub 136)             | **0758** (new)                     |
| Flake rate and patch-to-verdict latency NOT_MEASURED (both)   | **0759** (new)                     |
| Bean layout checked only at launch (CF-0128, CF-0129)         | **0760** (new, high)               |
| Re-reviews on an unfixable base failure (#597, 47.5 min)      | 0497 (extended), 0754              |
| Full re-review after a rejected nit (#129)                    | 0409 (extended)                    |
| Coherence `pull --ff-only` "multiple branches"                | 0595 (extended)                    |
| Pending fragments 780 / 204                                   | 0636, 0620 (extended; maintainer)  |
| Coherence files >350 incl. `scripts/ci_timing_gate.py` 486    | 0719 (extended), 0637              |
| Coherence nesting 5                                           | 0741 (extended)                    |
| Spurious pre-flight step, unmeasured reviewer/resolver splits | 0412 (extended)                    |
| Merged PR ends the flow as failed (#125)                      | 0716 (evidence already recorded)   |
| HAC modularity, complexity, env reads, cycle, EV error        | 0746, 0747, 0223, 0534, 0531, 0714 |
| Tokens null on the Claude runner                              | 0748                               |
