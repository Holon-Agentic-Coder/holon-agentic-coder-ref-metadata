---
# holon-agentic-coder-ref-metadata-0696
title: "Flow resume aborts at preflight on stale runner image after batch post-merge"
status: completed
type: task
priority: high
created_at: 2026-12-04T03:03:40Z
updated_at: 2026-12-09T12:56:42Z
---

## Notes

- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): on 2026-12-07T10:40Z-10:49Z right after HAC #654
  merged, 0772 waited 493.8s (8.2m) in preflight:base-ci and 0392 waited 124.6s before holon flow immediately aborted in
  2.2s on stale holon/agent-antigravity image (image vs host engine). Check org.holon.source-commit before waiting on
  preflight:base-ci and auto-rebuild once (recommend bump to high).
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): stale-image preflight aborts recurred right after
  merges: resolver-historical-plans waited 124.6s in preflight:base-ci then aborted in 2.2s (10:49:00Z);
  halted-pr-draft-on-hold (31.6s -> 2.1s, 11:31:49Z), container-agent-stall-env (1.3s -> 2.6s, 11:31:40Z), and
  resolver-hist-plans-v2 (62.5s -> 2.3s, 11:31:45Z) all aborted on stale holon/agent-antigravity after #655-#660 merged;
  COH #153 also aborted 2.2s at 10:08:08Z. Recommend bump to high.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): 0795/#662 (31.6s -> 2.1s, 11:31:49Z), 0384v1 (1.3s ->
  2.6s, 11:31:40Z), and 0392v2/#669 (62.5s -> 2.3s, 11:31:45Z) all hit stale-image preflight aborts before image rebuild
  (recommend bump to high).
- 2026-12-09T12:46:38Z: Fifth-merge audit (2026-12-09T12:42:32Z): repeated after HAC #707-#711 merged at 12:25-12:26Z.
  At 12:38:20Z three launches (0865 hac-detached-removal-in-progress, 0861 hac-resume-one-adoption-line, 0428
  hac-timing-rerun-pr-own-paths) were refused by the engine pre-flight: image holon/agent-claude built from f1b8ee97f,
  host engine at fb5e8073b. 0428 first spent 209.4 s in preflight:base-ci, then aborted. All three relaunched at
  12:41:30Z. This is a repeat of CF-0143 and CF-0144 (2026-12-05): their rule (compare org.holon.source-commit with the
  host engine before a launch) was broken again in CF-0174, which records one row for three refusals. Rule text has not
  prevented it in four days. Raise to high: make run_holon_flow.py compare the image label with the host engine before
  preflight:base-ci, and rebuild once or wait for the post-merge rebuild, instead of leaving it to the brief.
- 2026-12-09T12:56:42Z: run_holon_flow.py now runs preflight:runner-image before preflight:base-ci (new
  runner_image.py): it mirrors the engine's preflight_image_commit check (label vs HEAD of
  apps/holon-agentic-coder/main/apps/sandbox-executor, build inputs src/entrypoint/Dockerfile), and on a stale image
  takes ~/.holon/locks/runner-image-rebuild.lock (waits up to 20 min if held; install_holon.py holds it while building
  holon images), re-checks, probes registry.npmjs.org, rebuilds once via install_holon.py --holon-only, re-checks, else
  refuses naming both commits. Each step logs its duration. Replayed against fb5e8073b (match, 0.1 s, no
  lock/probe/rebuild).

## Resolution

Both acceptance items are met. post-pr-merge already runs `install_holon.py` with image builds, so the images are
rebuilt whenever it reinstalls the CLI; `install_holon.py` now also holds the host-wide
`~/.holon/locks/runner-image-rebuild.lock` while it builds holon images, so a launch arriving mid-rebuild waits for it.
`run_holon_flow.py` no longer reaches the engine pre-flight with a stale image: the new
`.agents/skills/holon_flow/scripts/runner_image.py` runs as `preflight:runner-image` before `preflight:base-ci`, makes
the same comparison as the engine (`org.holon.source-commit` against HEAD of the editable engine checkout, stale only
when src, entrypoint or Dockerfile changed), and on a stale image waits for a running rebuild (20 min bound) or rebuilds
once through `install_holon.py --holon-only` after a registry probe, then re-checks and refuses with both commits named.
Concurrent launches share exactly one rebuild (tested with eight threads). Tests: `tests/test_runner_image.py`.

## Problem

After the batch post-merge of HAC PRs #542-#567 the host `holon` CLI tracked main at 693f81789, but the runner images
were still labelled `org.holon.source-commit` 063d0f67. Resuming the flow hac-split-review-loop-entry (PR #568) from its
checkpoint then aborted at pre-flight with
`UNKNOWN: image holon/agent-antigravity built from 063d0f67...; host engine at 693f8178...; build inputs differ`. A
manual `install_holon.py --holon-only --skip-tools --no-sync` fixed it.

## Acceptance Criteria

- post-pr-merge rebuilds the holon images whenever it reinstalls the holon CLI after merges that change src, entrypoint
  or the Dockerfile, so the image source-commit label matches the host engine.
- run_holon_flow.py, on a pre-flight UNKNOWN caused only by a stale image label, rebuilds the images once (through
  install_holon.py, never restarting Docker) and retries instead of exiting 1.
