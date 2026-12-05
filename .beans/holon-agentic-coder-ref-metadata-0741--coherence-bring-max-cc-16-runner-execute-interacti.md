---
# holon-agentic-coder-ref-metadata-0741
title:
  "Coherence: bring max CC 16 (runner.execute_interactive_process) and max nesting 7
  (openai._extract_messages_system_texts) to CC 15 and nesting 4"
status: completed
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - complexity
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T14:50:44Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

`holon-coherence@55c0576`: max CC **16** in `src/holon_coherence/commands/runner.py` `execute_interactive_process` (line
94); max nesting **7** in `src/holon_coherence/providers/openai.py` `_extract_messages_system_texts` (line 227; next is
`providers/_common.py` `extract_item_text` at 6). Bean 0707 (completed) cleared `evaluation.py` and 0709's
`normalize_anthropic_request` is no longer in the top ten (now CC 13 or lower), so the hotspots moved. Complexity &
control flow stays at 8.9 (bar: CC <= 15, nesting <= 4).

Audit (self-improvement audit 2026-12-05T12:40:21Z, fifth merge), coherence `5b3e6ef` after #128: max CC 14
(`proxy/addon.server_connect`), max nesting 5, noqa 5. The CC bar (<= 15) is met; nesting 5 is still above the bar of 4.

## Acceptance

- No function in `src/` or `scripts/` above CC 15 or nesting 4, by early returns and extracted helpers, no behaviour
  change.
- A shrink-only complexity ratchet test covers coherence (mirror HAC's), and `uv run pytest` is green.

## Gain and cost

Moves coherence Complexity from 8.9 to about 9.5. Two small flows (runner, openai) of about 12 min each.

## Progress

- Progress (`2026-12-05T11:59:09Z`): flow `coh-flatten-complexity-hotspots` (claude-agent/opus) launched on coherence
  main `cff1cd0` (main CI green). Audit-metric pass finds 11 functions over the bar (runner CC 16; nesting 5-7 in openai
  x2, _common, gemini x2, check_no_harness_references, rag_indexer, proxy/metrics, sse_tap, wire_log).
  `proxy/wire_log.py` is held by the 0744 flow, so `is_flow_passive` stays under a shrink-only, symbol-keyed nesting
  allowance; follow-up after 0744 merges. Ratchet: audit-definition CC <= 15 and nesting <= 4 added to
  `tests/test_function_complexity_ratchet.py`.
- Progress (`2026-12-05T12:16:17Z`):
  [coherence PR #128](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/128)
  (`coh-flatten-complexity-hotspots`, intent `I-1796472008`, head `cab756e2`) READY: review APPROVED 3/3 at iteration 1
  (0 critical/important/nit), Stage 5 calibration
  `plans/I-1796472008-coh-flatten-complexity-hotspots/P-1796472029-CLA-CO5.5_calibration.md` in the PR diff (EV
  predicted -1.29, actual -0.51), 12/12 CI green, MERGEABLE/CLEAN; flow 16 min. Audit-metric re-measure on the PR head:
  every function in `src/` and `scripts/` at CC <= 15 and nesting <= 4 except `proxy/wire_log.py` `is_flow_passive`
  (nesting 5, symbol-keyed shrink-only allowance in `tests/test_function_complexity_ratchet.py`). New modules
  `commands/process_signals.py` plus tests `test_process_signals.py`, `test_system_text_extraction.py`,
  `test_nesting_refactors.py`, `test_rag_indexer.py`. No docstrings/non-why comments in the .py diff. Awaiting
  maintainer merge. Remaining after merge: flatten `is_flow_passive` and drop its allowance once the 0744 flow (holds
  `wire_log.py`) merges.
- Progress (`2026-12-05T12:30:37Z`): follow-up flow `coh-flatten-flow-passive` (claude-agent/opus) launched on coherence
  main `5b3e6ef` (after #129 released `wire_log.py`): flatten `is_flow_passive` (nesting 5) with characterisation tests
  first and empty `NESTING_ALLOWANCE`; bean item 2 excluded as delivered by PR #128.
- Progress (`2026-12-05T12:33:38Z`):
  [coherence PR #128](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/128) merged into `main` (`b04a929`,
  2026-12-05T12:28:56Z; head `c4b8ce7c`, review `APPROVED` on `0c8b30c0`, 12/12 CI `SUCCESS`; main CI green on sweep
  head `5b3e6efd`; flow branches pruned). Coherence ratchet now enforces CC <= 15 and nesting <= 4 in `src/` and
  `scripts/`, but main still carries `NESTING_ALLOWANCE = {"holon_coherence.proxy.wire_log.is_flow_passive": 5}`, so the
  first acceptance item is not met. Not closed: the follow-up slice `coh-flatten-flow-passive` (launched on `5b3e6ef`
  now that #129 released `wire_log.py`) flattens it and empties the allowance; close this bean when that PR merges.
- Progress (`2026-12-05T12:44:41Z`):
  [coherence PR #131](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/131) (`coh-flatten-flow-passive`,
  intent `I-1796473954`, head `e435dbc`) READY: review APPROVED 3/3 at iteration 1 (0 critical/important/nit), Stage 5
  calibration `plans/I-1796473954-coh-flatten-flow-passive/P-1796473982-CLA-CO5.5_calibration.md` in the PR diff (EV
  predicted -0.54, actual 0), 12/12 CI green, MERGEABLE/CLEAN; flow 12 min. `is_flow_passive` split into
  `_passive_header_vote` and `_first_passive_header_vote` (single except handler kept), `NESTING_ALLOWANCE` now empty,
  characterisation tests in `tests/proxy/test_wire_log.py`. No docstrings/non-why comments in the .py diff. Awaiting
  maintainer merge.

## Resolution

Delivered via [PR #128](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/128) (`b04a929`) and
[PR #131](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/131), merged into `main` as `cde584a`
(2026-12-05T14:43:43Z):

- **Key Architectural Deliverables**: runner CC 16 and the nesting 5-7 hotspots flattened (#128);
  `wire_log.is_flow_passive` split into `_passive_header_vote` / `_first_passive_header_vote` (#131), so
  `NESTING_ALLOWANCE` in `tests/test_function_complexity_ratchet.py` is now `{}` on main.
- **Verification & Tests**: the shrink-only ratchet enforces CC <= 15 and nesting <= 4 over `src/` and `scripts/`;
  `ecosystem_audit.py` on main `50f52d0`: max CC 14 (`proxy/addon.server_connect`), max nesting 4. Post-merge:
  push-to-main CI `MAIN GREEN` on sweep head `50f52d0d` (sweep #130 #131 #132 #133 #134 #136);
  `pr_readiness.py --record` merge-time CI all `SUCCESS`; holon-coherence image and CLI reinstalled from `50f52d0`.
- **Holon Flow Traversal**: all 5 stages completed (review 3/3 APPROVED at iteration 1, calibrated).
