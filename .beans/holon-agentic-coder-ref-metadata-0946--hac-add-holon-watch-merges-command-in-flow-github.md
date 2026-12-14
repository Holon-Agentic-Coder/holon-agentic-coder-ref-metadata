---
# holon-agentic-coder-ref-metadata-0946
title: "HAC: add holon watch-merges command in flow/github"
status: todo
type: feature
priority: normal
tags:
  - holon-agentic-coder
created_at: 2026-12-13T14:08:37Z
updated_at: 2026-12-13T14:08:46Z
---

## Notes

- 2026-12-13T14:08:46Z: HAC home for the merge-queue watcher (ported from harness bean 0906): add holon watch-merges in
  apps/sandbox-executor/src/sandbox_executor/flow/github/ reusing its PR client so target repos run post-merge
  independently of the harness.

## Acceptance

- [ ] `holon watch-merges` in `apps/sandbox-executor/src/sandbox_executor/flow/github/` reuses the engine's GitHub PR
      client to poll `main` merges by `mergedAt` with cursor pagination (never a fixed small limit) and read merge-queue
      length.
- [ ] All GitHub calls are strictly read-only (never merge, enqueue, or comment), state is persisted outside tracked
      repository trees, and `--status` exits non-zero when no poll succeeded within 10 minutes.
- [ ] Hermetic tests under `apps/sandbox-executor/tests/` cover multi-PR batch detection, pagination, read-only GitHub
      calls, and `--status` freshness checks via `uv run pytest`.

## Resolution
