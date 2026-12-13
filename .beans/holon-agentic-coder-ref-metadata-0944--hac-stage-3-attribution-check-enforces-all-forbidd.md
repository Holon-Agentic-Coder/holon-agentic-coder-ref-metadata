---
# holon-agentic-coder-ref-metadata-0944
title: "HAC: Stage 3 attribution check enforces all forbidden trailer prefixes and fails closed before push"
status: todo
type: bug
priority: high
tags:
  - holon-agentic-coder
  - git
  - ci
created_at: 2026-12-13T13:41:26Z
updated_at: 2026-12-13T13:42:00Z
---

## Notes

- Evidence (`CF-0216`, `todo/flow-coh-ty-beside-mypy-v2.log`, Coherence PR #184,
  `apps/sandbox-executor/src/sandbox_executor/attribution_check.py`,
  `apps/sandbox-executor/src/sandbox_executor/entrypoint/executor/pre_push.py`):
  - Coherence PR #184 (`0bcfca8ec2caff400cd3b2a74d43b0b1e2e7804f`, `2026-12-12T12:34:25Z`) carried three
    `Co-authored-by: Holon Intent/Planner/Executor Agent` trailers in its code commit. Both HAC
    (`scripts/check_commit_trailers.py:10-16`) and Coherence (`scripts/check_commit_trailers.py:9-15`) forbid all
    `co-authored-by`, `co-developed-by`, `generated-by`, `assisted-by`, and `generated with [claude code` prefixes.
  - Yet HAC's `attribution_check.py:13-16` (`ATTRIBUTION_PATTERN`) only matches
    `co-authored-by:.*noreply@anthropic\.com|.*generated with \[claude code\]`, and `HOLON_ATTRIBUTION_STRICT`
    (`config_env_keys.py:92`) defaults to `"unset"` so `attribution_allows_publish` (`pre_push.py:257`) only warns and
    still returns `True`.
  - Cost: Stage 3 pushed an unmergeable commit, Stage 4 ran 3 review iterations (`2,026.6 s + 706.6 s = 45.5 min` slot
    time + orphaned PR #184) before halting on out-of-touch-set `scripts/check_commit_trailers.py`, forcing a full v3
    re-cut (`PR #185`, another `1,512.6 s`).
- Proposed change: align `attribution_check.py` with the target repos' `scripts/check_commit_trailers.py`
  forbidden-prefix set (including any `co-authored-by`, `co-developed-by`, `generated-by`, `assisted-by`,
  `generated with [claude code`, with robot-emoji prefix handling), make `attribution_allows_publish` fail closed by
  default (or run target `scripts/check_commit_trailers.py` when present) before `pre_push.py` publishes the execution
  branch, and add a `git commit-msg` hook or check inside the Stage 3 executor workspace so forbidden trailers are
  blocked at commit time rather than pushed.
- Expected gain / cost: prevents unmergeable PRs from reaching Stage 4 (~70 min wasted on PR #184 + v3); small change in
  `attribution_check.py` and `entrypoint/executor/pre_push.py` + unit tests.

## Acceptance

- [ ] `attribution_check.py` detects all forbidden trailer prefixes (`co-authored-by`, `co-developed-by`,
      `generated-by`, `assisted-by`, `generated with [claude code`, including leading robot-emoji prefix), matching
      `scripts/check_commit_trailers.py`.
- [ ] Stage 3 `pre_push.py` (`attribution_allows_publish`, and target `scripts/check_commit_trailers.py` when present)
      fails closed before publishing an execution branch that introduces any forbidden trailer on `base_ref..HEAD`.
- [ ] Unit tests cover `Co-authored-by: Holon Executor Agent` and the other forbidden prefixes failing
      `attribution_allows_publish` and preventing branch publish under `uv run pytest`.

## Resolution
