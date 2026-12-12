---
# holon-agentic-coder-ref-metadata-0820
title:
  "HAC calibration reads tool_call_failures but execution summary rows write tool_call_failure_count so ACT-CAL stays
  null"
status: completed
type: bug
priority: normal
tags:
  - hac
  - calibration
  - observability
created_at: 2026-12-08T10:12:38Z
updated_at: 2026-12-08T12:38:04Z
---

## Notes

Logged by the session-start self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md`). Target:
`holon-agentic-coder` (through the Holon flow only). Follow-up to completed beans `0665`, `0680`, `0799`, `0811`.

- **Evidence:** the first two post-`#677` executions on `origin/main@f238db021` record live tool telemetry in their
  execution summary rows: `E-1796676893-ANA-G4N` (`#679`) `tool_call_count = 69`, `tool_call_failure_count = 0`;
  `E-1796678214-ANA-G4N` (`#680`) `tool_call_count = 38`, `tool_call_failure_count = 0`
  (`holon-knowledge/ledger/pending/executions/I-1796676600-...jsonl`, `I-1796677854-...jsonl`).
- The Stage 5 calibration rows of the same two executions still carry `actual_metrics.tool_call_failures = None`.
- **Cause (read from `origin/main`):** `apps/sandbox-executor/src/sandbox_executor/calibration/actual_evidence.py:92-93`
  `measured_tool_call_failures` reads `row.get("tool_call_failures")`, but the summary row is written with the key
  `tool_call_failure_count` (and `tool_call_count`), so the lookup never matches and the calibration never sees the
  measured value.
- **Proposed change:** `measured_tool_call_failures` reads `tool_call_failure_count` (keeping `tool_call_failures` as an
  accepted legacy key), and the calibration actual metrics also carry `tool_call_count` so a failure rate can be
  computed per calibrated execution.
- **Expected gain:** `tool_call_failure_rate` becomes a calibrated per-merge metric (Aspect 10 and 12 signal) instead of
  a permanent null; closes the last gap of the `0665` -> `0811` chain.
- **Cost:** one small flow (`actual_evidence.py`, `actual.py`, their tests).
- 2026-12-08T10:24:23Z: Readiness on origin/main f238db021: all 3 acceptance items undelivered (actual_evidence.py:93
  still reads tool_call_failures; ActualMetrics has no tool_call_count). Intent hac-cal-tool-call-count-key scoped to 5
  files (calibration/actual_evidence.py, calibration/actual.py, tests/test_calibration_metrics.py,
  test_calibration_commit.py, test_calibration.py); none is a whole-tree ratchet path or held by another flow. holon
  intent-check: Missing none; 12 proposed companions not added (ExecutionEvidence is built only in actual_evidence.py,
  other importers use read_git_file/parse_numstat/measured_tokens only). launch_readiness exit 0. Launching
  antigravity-agent/gemini-4-neon.
- 2026-12-08T10:43:11Z: Stages 1-3 ok on gemini-4-neon (plan 3.4 min, execute ~14 min, 5 changed paths, no touch-set
  violation); PR opened, Stage 4 review loop running. PR #
- 2026-12-08T11:12:08Z: Flow hac-cal-tool-call-count-key completed all 5 stages on antigravity-agent/gemini-4-neon (no
  fallback, no halt). PR #683 head e4d1fcee4584307b36cbe1a6c7285a8a1259ecfb: Stage 4 consensus APPROVED 3/3 at iteration
  1 (0 critical/important/nit); Stage 5 calibration
  plans/I-1796725480-hac-cal-tool-call-count-key/P-1796725510-ANA-G4N_calibration.md in the PR diff (EV predicted 72.81,
  actual 72.86); final-head CI green; MERGEABLE/CLEAN. Code diff is the 5 scoped files only, one '# why:' comment, no
  docstrings. Awaiting maintainer merge.

## Acceptance

- Stage 5 `actual_metrics.tool_call_failures` equals the latest execution summary row's `tool_call_failure_count` when
  that row records one, and `actual_metrics` carries the matching `tool_call_count`.
- A hermetic test builds an execution summary row with `tool_call_count` and `tool_call_failure_count` and asserts both
  reach the calibration actual metrics; rows with neither key still yield `None`.
- `uv run pytest` and `uv run task lint` pass; no docstrings and no explanatory comments, only `# why:` where needed.

## Resolution

Delivered via [PR #683](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/683) and merged into `main`
(`9f071fa5`, merged `2026-12-08T12:23:31Z`):

- **Key Architectural Deliverables**: `calibration/actual_evidence.py` reads the measured tool-call failures from
  `tool_call_failure_count` first and keeps `tool_call_failures` as a legacy key (`_TOOL_CALL_FAILURE_KEYS`,
  `_row_tool_call_failures`); a new `measured_tool_call_count` reads `tool_call_count` into `ExecutionEvidence`, and
  `calibration/actual.py` carries it as `ActualMetrics.tool_call_count`, so a failure rate can be computed per
  calibrated execution.
- **Verification & Tests**: `tests/test_calibration_metrics.py`, `test_calibration_commit.py` and `test_calibration.py`
  cover a summary row with both keys reaching the actual metrics and rows with neither key yielding `None`.
  `pr_readiness.py --record`: head `e4d1fcee4584307b36cbe1a6c7285a8a1259ecfb`, `APPROVED` on `b291f770`, Stage 5
  calibration `plans/I-1796725480-hac-cal-tool-call-count-key/P-1796725510-ANA-G4N_calibration.md`, 18/18 merge-time
  checks `SUCCESS`, no outstanding gates. Push-to-main CI on the sweep head `4aa9dc52`: `MAIN GREEN`.
- **Holon Flow Traversal**: flow `hac-cal-tool-call-count-key` completed all 5 stages on
  `antigravity-agent`/`gemini-4-neon` (3/3 approved at iteration 1, no fallback, no halt).
- **Post-merge**: `post_merge_prune.py` `PRUNED CLEAN` (worktree and intent branches gone locally and on origin); role
  images rebuilt and `holon` reinstalled from `main@4aa9dc52`.
