---
# holon-agentic-coder-ref-metadata-0652
title:
  "Role images record their source commit and a merged engine fix that is not in the running image is reported at
  post-merge and at flow launch"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - harness
  - flow
created_at: 2026-12-01T04:01:11Z
updated_at: 2026-12-03T11:31:40Z
---

## Notes

### Evidence (fifth-merge audit, 2026-12-01)

- `apps/sandbox-executor/Dockerfile` copies `src/` into `holon-base` (`COPY src/ /home/holon/src/`) and every `agent-*`
  image is built `FROM holon-base`, so the planner, executor, reviewer and resolver code that runs inside a stage
  container is the code baked into the agent image, not the host checkout.
- `docker images` at 2026-12-01T03:56Z: `holon/agent-claude`, `agent-codex`, `agent-opencode` and `agent-pi` were
  created 2026-11-27T23:47Z; `holon/base` and `holon/orchestrator` were rebuilt 2026-12-01T03:51Z. Every flow today ran
  on `claude-agent`, so its stage containers ran `holon/agent-claude` from before HAC #459, #460, #461, #462 and #463.
- The host `holon` CLI is an editable install of the `main` worktree, so the host half of each fix is live the moment
  `main` fast-forwards while the container half is three days old: the two halves of one engine run at different
  commits, and nothing reports it. A live flow can also import a host module lazily after `main` moved under it.
- The rebuild fails on npm TLS interception (bean `0646`), and `post-pr-merge` reported each merge as done. Five rebuild
  attempts today (`install1.log`, `install_holon_0639.log`, `install-holon-463.log`, `bake-463-excl-codex.log`,
  `install-457.log`/`bake-457.log` in the session scratchpad) ended with `agent-claude` not rebuilt.
- Exposure: #461 formats plan fences in the planner and the resolver, both of which run inside the stage container, so
  plans written on `claude-agent` since its merge (02:24Z) still come from the old planner; bean `0645` was closed as
  completed on the merge. Whether a post-merge plan has failed `ruff format` again was not checked in this audit.

### Proposed Change

1. Target repo (through the flow): the image build stamps each image with a label holding the source commit
   (`org.holon.source-commit`), and `holon flow` pre-flight compares the label of the runner's image with the host
   package commit; a mismatch is printed and recorded in the checkpoint, and fails the launch unless an explicit
   override flag is passed.
2. Harness: `install_holon.py` exits non-zero when any image in the default group was not rebuilt and prints the list of
   stale images with their commits; `post-pr-merge` Step 2 reports "merged, not deployed: <images>" and does not mark
   the bean `completed` on an engine fix whose runner image is stale; it records the pending deployment in the bean.
3. Harness: the agent images that need npm are rebuilt as soon as `0646` is unblocked; until then every flow brief names
   the fixes that are merged but not in `holon/agent-claude`.

### Expected gain and cost

- Gain: no silent split-version runs; fixes such as #461 stop being counted as active before they are (each repeat of a
  fixed defect costs a Stage 4 iteration, about 20 min on claude-fable-5-2). Cost: one label in the bake file, one
  pre-flight comparison, and a few lines in two harness scripts.

## Acceptance Criteria

- [ ] Every holon image carries a label with the commit it was built from, and a test reads it back.
- [ ] `holon flow` pre-flight reports and records a host/image commit mismatch and refuses to launch without an explicit
      override.
- [ ] `install_holon.py` exits non-zero and lists the stale images when any default-group image fails to build.
- [ ] `post-pr-merge` reports "merged, not deployed" and leaves the bean open (or marked pending deployment) when the
      merged fix is not in the runner image.

## Notes (2026-12-01T07:11:18Z)

- All holon images (agent-claude, agent-codex, agent-opencode, agent-pi, agent-antigravity, base, orchestrator) were
  rebuilt at about 2026-12-01T07:00Z from HAC `main` `3e9960ad`, after the npmjs.org TLS interception (bean `0646`)
  stopped, so today's container-side engine fixes are now live in the stage images. Scope and status unchanged.

## Resolution

- **Target-repo slice merged via [PR #482](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/482)
  (`69a6be173b1519a6e95f23dccfc60599bdfeecfe` at `2026-12-03T11:25:39Z`):** Tagged built Holon Docker role images with
  `org.holon.source-commit` in `build_all_images.sh` and added pre-flight commit-mismatch detection/override in
  `apps/sandbox-executor/src/sandbox_executor/preflight_image_commit.py`. Verified
  `org.holon.source-commit=3fdece020de128c8a8620395ccb4bc1b5bc758a5` on rebuilt `holon/base:latest`.
  - **Readiness (`pr_readiness.py 482 --record`):** Head `0c42ee760e4f39511a50f5805008cc3d813f3853`, Consensus
    `APPROVED` (`8e02ac0e`), Stage 5 calibration at
    `plans/I-1796253987-hac-image-source-commit-label/P-1796254010-CLA-CO5.5_calibration.md`, `18/18` CI `SUCCESS`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status:** Flow worktree and branches pruned; bean remains `in-progress` for the harness `install_holon.py` /
    `post-pr-merge` stale-image gate checks (Acceptance Criteria 3–4).
