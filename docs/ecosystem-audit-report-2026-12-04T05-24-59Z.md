# Holon Ecosystem Architecture & Source-Code Audit (2026-12-04T05:24:59Z)

**Trigger:** fifth-merge self-improvement audit; 10 target PRs merged since
[ecosystem-audit-report-2026-12-04T02-53-39Z.md](ecosystem-audit-report-2026-12-04T02-53-39Z.md): HAC `#566`, `#569`,
`#570`, `#572`, `#573`, `#574`, `#575`, `#576` (`693f81789 -> 6e62edc5e`); coherence `#106`, `#107`
(`28507d433 -> 74d5864`).  
**Method:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees (script-managed, removed after run),
HAC compared with the latched baseline `todo/ecosystem-baseline-hac.json`; JSON snapshots
`todo/ecosystem-audit-report-2026-12-04T05-24-59Z-hac.json` and `-coh.json`. Flow timing from `todo/flow-*.log`, branch
commit times and GitHub workflow runs. Target `9.5+ / 10` per aspect (advisory).

---

## 1. Metrics (current vs previous report)

| Metric                               | `holon-agentic-coder@6e62edc5e`                                   | `holon-coherence@74d5864`                   |
| ------------------------------------ | ----------------------------------------------------------------- | ------------------------------------------- |
| Non-test files / LOC                 | 462 / 66,250 (+362L)                                              | 83 / 13,140 (=)                             |
| Test files / LOC / tests             | 493 / 129,811 / 5,938 (+5 / +1,285L / +70)                        | 79 / 24,082 / 1,239 (+2 / +140L / +1)       |
| Return-typed / static typechecker    | 100.0% (4,020) / **mypy, now gated in hygiene CI (#572)**         | 98.7% / mypy configured                     |
| Files >200 / >350 / >400 / >900      | 94 / 18 / 15 / 2 (`loop.py` 945, `entrypoint/review_loop.py` 904) | 16 / 10 / 7 / 0                             |
| Max CC / max nesting / noqa          | 19 / 6 / 25 (=)                                                   | 24 (`normalize_anthropic_request`) / 7 / 11 |
| Shallow wrappers                     | 260 (6.5%, =)                                                     | 52 (6.9%)                                   |
| Budget overrides over/orphan/stale   | 0 / 1 / 5 (=)                                                     | 0 / 0 / 3                                   |
| Bare / broad except / silent pass    | 0 / 145 / 0 (=)                                                   | 0 / 26 / 5                                  |
| Docstrings / `# why:` / other prose  | 286 / 754 / 43 (-1 / +8 / =)                                      | 0 / 0 / 0                                   |
| `unittest` imports / tests >900L     | **0** (was 1; #575 guard) / 0                                     | 27 / **2** (was 3; #107)                    |
| Import SCCs / hubs / unimported      | 3 / 10 (`flow` fan-in 172) / 0                                    | 1 (`commands.*`) / 10 / 2                   |
| Unpinned Actions / Docker FROM       | 0 / 2                                                             | **29** (was 27) / 0                         |
| Pending fragments files/rows; chrono | **714 / 8,609** (was 690 / 8,335); 0                              | 138 / 1,424 (was 132); 16 violations        |
| Reverts / guardrail touches (w=50)   | 0 / 4 (#570, #572, #554, #550; all in scope)                      | 0 / 10                                      |
| Touch-set precision / recall         | 0.948 / 0.886 (+0.003)                                            | 0.988 / 0.985                               |
| EV error median / bug drag           | 13.415 (493 rows) / 23                                            | 0.56 (69 rows) / 0                          |
| Held-out pass@1                      | **MEASURED: 1.0 (8/8)** (was NOT_MEASURED; 0683)                  | NOT_MEASURED (no benchmark entrypoint)      |
| Duration median / tokens             | 917.2s / NOT_MEASURED                                             | 380.2s / NOT_MEASURED                       |

**Baseline latch (HAC, `c176d4a3a -> 6e62edc5e`):** 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files` 423
-> 714). New non-latched wins: `unittest_imports` 1 -> 0, CI type gate present.

---

## 2. 12-Aspect Scorecard (target 9.5+, advisory)

| #   | Aspect                        | HAC (delta)      | COH (delta)      | Gap to 9.5 and closing beans                                                                                                                                                                         |
| --- | ----------------------------- | ---------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Architecture & boundaries     | 8.5 (0.0)        | 8.7 (0.0)        | HAC: 3 SCCs -> 0 and cut `flow` hub fan-in (0531 in flight, 0543 in flight). COH: 1 SCC + 2 unimported packages (0527).                                                                              |
| 2   | Modularity & sizing           | 8.2 (0.0)        | 8.0 (0.0)        | HAC: >350L 18 -> <=5, >900L 2 -> 0 (0152, 0684 in flight), 6 stale/orphan overrides (0537), wrappers 6.5% -> <3% (**0713**). COH: 10 files >350 vs default 200 (0707 in flight), 3 stale (0637).     |
| 3   | Complexity & control flow     | 9.2 (0.0)        | 8.0 (0.0)        | HAC: max CC 19 -> <=15, nesting 6 -> 4, noqa 25 -> 0 (0531, 0152). COH: CC 24 is `normalize_anthropic_request`, not evaluation.py (**0709**, plus 0707).                                             |
| 4   | Clean code & idiomatic Python | 8.4 (+0.5)       | 8.1 (0.0)        | HAC: mypy CI gate landed (#572); shrink its ignore_errors baseline (0533), env reads 91 (0223), `sys.exit` 74 (0534 in flight). COH: typing 98.7%, sys.exit 37 (0530 in flight).                     |
| 5   | Self-documenting code         | 9.4 (0.0)        | 8.5 (0.0)        | HAC: docstrings 286 / prose 43 -> 0 (0153). COH: restore deleted `# why:` reasons and prune self-doc tests (0608, 0530).                                                                             |
| 6   | Extensibility & seams         | 8.4 (+0.1)       | 8.1 (0.0)        | HAC: #574 classifies code-scanning vs core workflows, #566 ranks intent-check proposals; derive lazy exports (0543), runner ladder from `agy models` (0697). COH: provider registry (0527).          |
| 7   | Verification & determinism    | 9.7 (0.0)        | 8.8 (+0.2)       | HAC above bar (unittest 0, guard test #575) but 2 resolver flake halts (0702, 0704). COH: 27 unittest imports (0706 in flight), 2 files >900L (**0711**).                                            |
| 8   | Resilience & failure modes    | 9.4 (-0.2)       | 8.4 (0.0)        | HAC: 4 flows halted on the gemini-4-argon step-down (0697 in flight), 3 flows idle 2h+ without a driver (0630), broad except 145 (0534). COH: 5 silent pass, 26 broad (**0712**).                    |
| 9   | Security & guardrails         | 9.3 (+0.1)       | 8.7 (-0.1)       | HAC: #574 closed the CodeQL-only Stage 4 gap (0694); pin 2 Dockerfile FROMs by digest (0532). COH: 29 unpinned actions, up 2 via #106 (0669, PR #108 open).                                          |
| 10  | Observability & knowledge     | 8.0 (+0.1)       | 7.9 (0.0)        | HAC: 7/8 flows kept logs (was 3/21); pending 714 (0636); tokens null (0682 in flight); logs double after resume (**0710**). COH: 16 chrono violations, 138 pending (0620, 0436).                     |
| 11  | Self-improvement efficacy     | 9.1 (+0.2)       | 8.5 (0.0)        | HAC: held-out pass@1 now measured but saturated 8/8 (**0715**); EV error 13.4 (**0714**). COH: no held-out measure (**0715**).                                                                       |
| 12  | Loop efficiency & economics   | 6.6 (-0.6)       | 7.0 (+0.2)       | HAC: median flow wall 45 -> ~114m, 21.2% cancelled runs, 5/8 PRs needed review fixes (0443, 0478, 0413, 0703, 0697, 0640). COH: 1 review iteration each, 0 cancelled, but 2h driverless idle (0630). |
|     | **Mean (12 aspects)**         | **8.68** (+0.01) | **8.23** (+0.03) | Aspects at or above 9.5: HAC Verification only (Resilience fell to 9.4). Coherence: none.                                                                                                            |

---

## 3. Flow timing (10 flows)

| Step                                       | Count |      Median (min) | Longest (min) | Class / note                                                                     |
| ------------------------------------------ | ----: | ----------------: | ------------: | -------------------------------------------------------------------------------- |
| Stage 1 intent (launch -> intent commit)   |     8 |               0.2 |           8.4 | working (#575 8.4m)                                                              |
| Stage 2 plan                               |    10 |               3.0 |          40.3 | working; #574 40m incl. lazy_exports refusal (CF-0107); #573 4m halt (no CF row) |
| Quota step-down halt (argon rejected)      |     4 |               6.5 |           7.0 | wasted; #569, #570, #572, #574 at 03:10-03:12Z, manual switch to claude (0697)   |
| Driverless idle                            |     3 |              ~125 |           132 | idle; coh #106/#107 PR open -> Stage 4, HAC #569 plan -> Stage 3 (0630, CF-0105) |
| Stage 3 execute                            |    10 |              20.0 |          33.1 | working (claude-opus-5-5 on HAC; coherence ~7m)                                  |
| Stage 4 review iteration 1                 |     9 |              27.0 |          52.4 | working + CI wait (0478)                                                         |
| Stage 4 total iterations                   |    10 | 1 (coh) / 2 (HAC) |      4 (#570) | 5/8 HAC needed `fix(review)` commits (0413)                                      |
| CI settle wait (engine)                    |    13 |               2.2 |           4.6 | waiting on CI                                                                    |
| Post-calibration manual fix + re-review    |     1 |              12.0 |          12.0 | churn; #570 Nit (0703)                                                           |
| Flow wall (first commit -> Stage 5)        | 8 HAC |              ~114 |           218 | was 45.4m median                                                                 |
| Calibrated -> merged (human)               |    10 |                17 |           131 | waiting on human (not flow cost)                                                 |
| Pipeline heads / runs / cancelled (HAC)    |     8 |           heads 5 |     10 (#570) | 42 heads, 420 runs, 89 cancelled (21.2%, was 8.0%; 0443 — #573 lands the fix)    |
| Pre-flight, per-reviewer turns, push times |     — |      not measured |  not measured | 0412                                                                             |

---

## 4. Done well / could be better

- **Done well:** `unittest` reached 0 with a guard (#575, bean 0176); mypy runs on every HAC PR (#572, 0533 part); the
  Stage 4 CI gate no longer accepts CodeQL-only results (#574, 0694); the bookkeeping chain walks past missing runs
  (#570, 0693); Stage 4/5 pushes are batched (#573, 0443 slice); resume keeps work across target-sync merges (#576);
  coherence's macOS gate moved to ubuntu and its last >1000L test was split (#106, #107) with 1 review iteration each
  and 0 CI failures. 0 reverts in both repos; held-out pass@1 is now measured.
- **Could be better:** antigravity quota exhaustion plus the unknown `gemini-4-argon` model halted 4 flows at once;
  three flows idled ~2h without a driver; first-pass review defects rose to 5/8 on the claude executor; cancelled CI
  runs rose to 21%; pending ledger fragments keep growing (714); coherence's real CC hotspot is untargeted (0707 aims at
  evaluation.py, CC 18); coherence unpinned actions rose to 29.
- **NOT_MEASURED:** tokens per merge (0682), tool-call failure rate (0680), context compaction loss, test flakiness
  rate, patch-to-verdict latency, coherence held-out pass@1 (0715), pre-flight and per-reviewer timings (0412).

## 5. Coordinator failure ledger

108 rows, repeat rate 89.8%. Since the last audit: CF-0105 (resume-checkpoint: subagents launched into a spend limit,
drivers died with the session), CF-0106 and CF-0107 (intent-scope, both repeats). The #573 Stage 2 scope halt has no
row. Intent-scope (35 rows) is flagged high on 0648.

## 6. Ranked beans to reach 9.5+

1. 0697 (in flight) and 0640: quota ladder uses only models `agy models` lists; launches gated on quota — Aspects 8, 12.
2. 0630: engine self-resume, no driverless idle — Aspects 8, 12 (~6h of wall this wave).
3. 0443 (verify #573), 0478, 0703, 0413: cut cancelled runs and review iterations — Aspect 12.
4. **0709** + 0707: coherence max CC 24 -> <15 — coherence Aspect 3.
5. 0531, 0543, 0152, 0684, 0537, **0713**: SCCs, hub fan-in, >350L files, wrappers — HAC Aspects 1-3.
6. 0636, 0620, 0682, **0710**: pending fragments, tokens, clean logs — Aspect 10.
7. 0669, 0532: pin actions and Docker digests — Aspect 9.
8. 0706, **0711**, **0712**, 0527, 0530: coherence tests, resilience, providers, typing — coherence Aspects 4, 6-8.
9. **0714**, **0715**: EV calibration and a non-saturated held-out benchmark — Aspect 11.
10. 0153, 0608, 0533, 0223, 0534: docstrings, `# why:` restore, typing baseline, env reads, exits — Aspects 4-5.
