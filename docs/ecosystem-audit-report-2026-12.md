# Holon Ecosystem Architecture & Source-Code Audit (2026-12)

**Refreshed:** 2026-12-01 (`holon-agentic-coder@4f46380e5`, +7 PRs `#457–#463`; `holon-coherence@5e24c3b`, +3 PRs
`#95, #97, #98`)  
**Previous snapshot:** [ecosystem-audit-report-2026-11.md](ecosystem-audit-report-2026-11.md) (2026-11-28,
`holon-agentic-coder@27b4197e77`, `holon-coherence@bcad21c86e`)  
**Remediation beans added or extended by this refresh:** `0652`–`0655` (new), `0424`, `0412`, `0648` (extended)

**Method note:** the metrics below were re-measured read-only against the two `main` worktrees with one AST and
tokenizer script (`ast` walk for functions, return annotations, handlers and docstrings; `tokenize` for comments). The
broad-catch counter matches `except Exception` and `except BaseException` and reads `140` at both `27b4197e77` and
`4f46380e5`; the 2026-11 report's `131` came from a narrower counter, so the figure is unchanged, not a regression.
Import cycles were not re-measured by tool in this refresh; the cycle statements rest on the merged PRs and their
ratchet tests.

---

## 0. Refresh 2026-12-01T07:36:03Z (session start)

> **2026-12-01T12:48:01Z session-start check:** `0` target commits landed since `07:36:03Z` (`holon-agentic-coder`
> remains at `1ecfcee68`, `holon-coherence` at `3ef4677`), so all `src/` metrics and aspect scores below (`7.8 / 10`
> HAC, `8.4 / 10` Coherence) are unchanged. Operational/runtime inspection added remediation bean **`0659`** (high:
> `preflight_cooldown.py` provider-only key locks out `claude-opus-5-5` after a `claude-fable-5-2` model spend limit)
> and confirmed root-cause details on `0647` (`runners/antigravity.py` hardcoded `gemini-3.8-flash*` vs `agy models`),
> `0658`, and `0416`.

Re-measured with the same AST and tokenizer script at `holon-agentic-coder@1ecfcee68` (+5 PRs `#465–#469`) and
`holon-coherence@3ef4677` (+4 PRs `#96`, `#101–#103`).

| Metric (`src/`)                     | `holon-agentic-coder`                        | `holon-coherence`             |
| ----------------------------------- | -------------------------------------------- | ----------------------------- |
| Source files / LOC                  | 395 / 55,559 (was 391 / 55,125)              | 70 / 11,274 (was 68 / 11,243) |
| Functions / return-typed            | 3,282 / 99.5%                                | 614 / 98.7%                   |
| Files > 200L / > 350L / > 400L      | 64 / 19 / 16 (was 64 / 20 / 16)              | 16 / 10 / 7 (unchanged)       |
| Largest module / max CC             | `flow/review/loop.py` 950L / 215 (unchanged) | `evaluation.py` 642L / 24     |
| Bare / broad `except`               | 0 / 140 (unchanged)                          | 0 / 26 (unchanged)            |
| Docstrings / `# why:` / other prose | 94 / 676 / 80 (`# why:` was 645)             | 0 / 0 / 0                     |
| Pending ledger fragments (files)    | 413 (was 393)                                | 131 (was 114)                 |

| Aspect                        | HAC            | Coherence      | What moved                                                                                                                                    |
| ----------------------------- | -------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 4 Clean code                  | 7.5            | 8.1 (+0.1)     | Coherence `#103` removed the last direct env reads.                                                                                           |
| 5 Self-doc code               | 8.7 (+0.1)     | 8.5            | HAC `#466` restored 22 reason comments (`# why:` 645→676).                                                                                    |
| 7 Testability                 | 8.1            | 8.6 (+0.2)     | Coherence `#102` adds a pinned mypy gate over `src`; `#96` a fail-closed bookkeeping CI gate.                                                 |
| 8 Error handling & resilience | 8.6 (+0.1)     | 8.3            | HAC `#465` quota stop record, `#469` resolver push waits for the whole CI run.                                                                |
| 10 Observability & provenance | 8.1 (+0.1)     | 7.9 (+0.1)     | HAC `#468` names the evaluating agent in ACT-CAL rows; Coherence `#101` bounds wire logs.                                                     |
| **Overall**                   | **7.8 (+0.1)** | **8.4 (+0.1)** | Other aspects unchanged. Open gaps: `run_review_loop` (`0192`), fragments (`0636`, `0620`), flow artifacts failing Prettier (`0650`, `0656`). |

---

## 1. Scorecard

| Metric (`src/`)                        |                                                               `holon-agentic-coder` |                             `holon-coherence` |
| -------------------------------------- | ----------------------------------------------------------------------------------: | --------------------------------------------: |
| Source files / LOC                     |                                               391 `.py` / 55,125 (was 388 / 54,039) |           68 `.py` / 11,243 (was 68 / 11,183) |
| Test files / LOC / `test_*`            |                                   437 / 115,822 / 5,369 (was 432 / 112,592 / 5,226) | 70 / 21,953 / 1,137 (was 69 / 21,195 / 1,097) |
| Functions / return-typed               |                                                                       3,217 / 99.5% |                                   603 / 98.7% |
| Files > 200L / > 350L / > 400L         |                                                     64 / 20 / 16 (was 61 / 20 / 17) |                 16 / 10 / 7 (was 16 / 10 / 7) |
| Largest module                         |                                            `flow/review/loop.py` 950L (budget 950L) |               `ab_testing/evaluation.py` 645L |
| Max cyclomatic complexity              | 215 (`run_review_loop`), then 49 (`planner.py:main`), 47 (`_run_review_stage_body`) |            24 (`normalize_anthropic_request`) |
| Bare `except:` / broad / silent pass   |                                                                         0 / 140 / 2 |                                    0 / 26 / 0 |
| Docstrings (function / module / class) |                                                             73 / 17 / 6 (unchanged) |                                     0 / 0 / 0 |
| Comments: `# why:` / other prose       |                                                             645 / 80 (was 608 / 82) |                                         0 / 0 |
| Pending ledger fragments (files/rows)  |                                                       393 / 5,310 (was 372 / 4,985) |                   114 / 1,042 (was 105 / 881) |

|  #  | Aspect                                     | `holon-agentic-coder` |  `holon-coherence`  | What moved                                                                                                                                                                             |
| :-: | ------------------------------------------ | :-------------------: | :-----------------: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | Clean Architecture & Layer Boundaries      |    6.9 / 10 (+0.1)    |   8.3 / 10 (+0.2)   | HAC `#459` removed the `preflight↔preflight_cooldown` cycle that broke `main`. Coherence `#95` extended the cycle ratchet to root modules and `#97` put the cleaner behind a protocol. |
|  2  | Modularity, Cohesion & File Sizing         |       7.4 / 10        |      8.0 / 10       | No movement: HAC still has 20 modules over 350L and `loop.py` sits at its 950L cap (`0585`, `0192`); Coherence has 10 over 350L (`0637`).                                              |
|  3  | Complexity & Control Flow                  |       6.0 / 10        |      8.0 / 10       | `run_review_loop` stays at CC 215; every Stage 4 fix this week (`#462`, `#463`) had to work around it (`0192`, `0531`).                                                                |
|  4  | Clean Code & Idiomatic Python              |       7.5 / 10        |   8.0 / 10 (+0.1)   | Coherence `#98` routed the remaining command, container and host env reads through settings (`0634`).                                                                                  |
|  5  | Intention-Revealing & Self-Doc Code        |    8.6 / 10 (+0.1)    |      8.5 / 10       | HAC `#457` and `#458` restored reason comments (`# why:` 608→645); 96 docstrings and 80 non-why comments remain in `src/` (`0608`).                                                    |
|  6  | Extensibility & Plug-in Seams              |    7.3 / 10 (+0.2)    |   8.1 / 10 (+0.1)   | HAC `#460` made `RunnerSpec` the single source for mounts, defaults and model discovery (`0535` completed). Coherence `#97` added the cleaner protocol (`0527`).                       |
|  7  | Testability & Verification Quality         |    8.1 / 10 (+0.2)    |      8.4 / 10       | HAC `main` is green again after `#459` (`0639`); `test_*` 5,226→5,369. `test_review_loop.py` is 2578L.                                                                                 |
|  8  | Error Handling, Resilience & Failure Modes |    8.5 / 10 (+0.1)    |      8.3 / 10       | `#462` (main-baseline guard) and `#463` (Stage 5 fails closed) landed; a Docker engine restart still ends every live stage (`0424`, `0630`).                                           |
|  9  | Security, Isolation & Secret Hygiene       |       8.4 / 10        |      8.7 / 10       | No movement (`0532`, `0633`).                                                                                                                                                          |
| 10  | Observability, Provenance & Config         |    8.0 / 10 (-0.1)    |   7.8 / 10 (+0.1)   | HAC: images carry no source commit, so merged fixes ran undeployed unseen (`0652`); pending fragments grew (`0636`); 6 of 11 flows kept no log (`0412`).                               |
|     | **Overall**                                |  **7.7 / 10 (+0.1)**  | **8.3 / 10 (+0.1)** | Both repositories improve by 0.1; the largest open risk is operational, not structural: the role images are three days behind `main` (`0646`, `0652`).                                 |

---

## 2. Done Well and Could Be Better

### `holon-agentic-coder`

- **Done well:** `main` returned to green (`#459`); two fail-closed guards landed in Stage 4 and Stage 5 (`#462`,
  `#463`); `RunnerSpec` became single-source (`#460`); plan and calibration fences are formatted at write time (`#461`);
  reason comments restored (`#457`, `#458`); no new docstrings and no new bare catches.
- **Could be better:** `run_review_loop` (CC 215, 950L, at its budget) is where every Stage 4 change collides (`0192`);
  role images are not stamped with a commit and are three days stale (`0652`, `0646`); the engine writes flow artifacts
  that fail its own target gates (`0650`); 393 pending ledger fragments (`0636`); six of eleven flows kept no log
  (`0412`).

### `holon-coherence`

- **Done well:** three small single-purpose PRs (`#95`, `#97`, `#98`), zero docstrings and zero prose comments across
  138 Python files, return typing at 98.7%, no silent catches.
- **Could be better:** PR `#96` has run 11 review iterations without consensus (`0588`, `0650`); the mypy gate is parked
  on a false scope assumption (`0530`, `0648`); 10 modules over 350L (`0637`); 114 pending fragments (`0620`).

---

## 3. Remediation Matrix (changes since 2026-11-28)

| Area                               | Priority | Status at `4f46380e5` / `5e24c3b`                                                                    | Bean                      |
| ---------------------------------- | :------: | ---------------------------------------------------------------------------------------------------- | ------------------------- |
| Burst-merge `main` breakage        |  `high`  | Closed by `#459`; speculative recheck before burst merges still open.                                | ~~`0639`~~, `0458`        |
| Runner registration                | `normal` | Closed by `#460`.                                                                                    | ~~`0535`~~                |
| Stage 4/5 baseline and fail-closed |  `high`  | `#462` closed `0619`; `#463` landed the first slice of `0617`.                                       | ~~`0619`~~, `0617`        |
| Flow artifacts fail target gates   |  `high`  | `#461` closed the plan-fence case; executions Prettier case open.                                    | ~~`0645`~~, `0650`        |
| Deployed image provenance          |  `high`  | New: images carry no source commit; `agent-claude` predates `#459`–`#463`.                           | **`0652`** (new), `0646`  |
| Post-merge rebuild                 | `normal` | New: one rebuild per merge, run concurrently, each failing the same way.                             | **`0653`** (new), `0595`  |
| Flow state and next recommendation |  `high`  | New: four state files disagree with GitHub; stale resume recommendations.                            | **`0654`** (new)          |
| Resume preflight                   |  `high`  | New: ledger repeats `CF-0061`/`CF-0086` and `CF-0084`/`CF-0085`/`CF-0088` need a script, not a rule. | **`0655`** (new)          |
| Engine restart resilience          |  `high`  | Two Docker engine restarts ended seven stage runs (71.6 min of planner and executor work discarded). | `0424` (extended), `0630` |
| Timing and logs                    | `normal` | Six of eleven flows unlogged; resolver, push and CI waits inside Stage 4 not logged as steps.        | `0412` (extended), `0629` |
| Intent drafting                    |  `high`  | Intent files grew from about 7 KB to 17–24 KB; size check added to the scope-check bean.             | `0648` (extended)         |
| Review loop decomposition          |  `high`  | Unchanged: CC 215, 950L.                                                                             | `0192`, `0531`            |
| Pending ledger fragments           |  `high`  | HAC 393 files / 5,310 rows; Coherence 114 / 1,042; bot token still not configured.                   | `0636`, `0620`            |

All other rows of the 2026-11 matrix are unchanged.
