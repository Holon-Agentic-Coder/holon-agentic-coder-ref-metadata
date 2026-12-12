---
# holon-agentic-coder-ref-metadata-0854
title:
  "Coherence flows halt in Stage 2: role images carry only prettier 3.10.2 but Coherence pins npx prettier@3.8.4, so the
  plan gate fetches the registry"
status: completed
type: bug
priority: critical
tags:
  - holon-coherence
  - holon-agentic-coder
  - resilience
created_at: 2026-12-08T23:56:49Z
updated_at: 2026-12-09T05:56:26Z
---

## Notes

Found by the flow for bean `0850` (`coh-split-openai-history`), 2026-12-08: Stage 2 halted after 13.3 min with "Plan ...
failed the repository Prettier check (write exited 1: npm error code UNABLE_TO_VERIFY_LEAF_SIGNATURE ... request to
https://registry.npmjs.org/prettier failed ...); reproduce with: npx --yes prettier@3.8.4 --check ...". The sibling flow
`coh-split-proxy-readiness` halted the same way one minute later.

### Confirmed cause

- Coherence `origin/main` `c58132cf` pins Prettier in `.github/workflows/test-hygiene.yml:111`:
  `npx --yes prettier@3.8.4 --check "**/*.md"`.
- Since HAC PR `#685` (bean `0817`) the role images install only `prettier@3.10.2` globally. Measured in
  `holon/agent-claude` (source commit `bc9eec7d`, built 2026-12-08T22:10Z): `prettier --version` prints `3.10.2`,
  `npx --yes --offline prettier@3.8.4 --version` fails `ENOTCACHED`, and `npx --yes prettier@3.8.4 --version` fails
  `UNABLE_TO_VERIFY_LEAF_SIGNATURE` (TLS interception on this network).
- The engine detects the target's pin (`detect_pinned_prettier_version` gives `3.8.4`), finds no installed Prettier of
  that release and falls back to `npx --yes prettier@3.8.4`, a registry fetch that cannot succeed here.

### Effect

Every Coherence flow halts at Stage 2 plan formatting (and would at Stage 4 Markdown repair and Stage 5 calibration)
until the pin and the image agree. Resuming from the checkpoint repeats the failure. The fix for the Coherence pin is
itself a Coherence flow, so it cannot pass its own Stage 2 while the image lacks 3.8.4.

### Options

1. Engine or image (HAC flow): make the role image able to serve a target's pinned release offline (bake the releases
   the managed targets pin, or use the installed Prettier and fail closed with a clear message), then
2. Coherence flow: move the Coherence workflow pin to the image release (`3.10.2`, installed, not `npx --yes`).
3. Network: a registry reachable without TLS interception lets the fetch succeed and unblocks at once, with no code
   change (maintainer's call).

### Option 1 slice drafted (2026-12-09, not launched)

Intent: `todo/intent-0854-hac-image-bakes-target-prettier.json` (slug `hac-image-bakes-target-prettier`). Touch set:
`apps/sandbox-executor/Dockerfile`, `apps/sandbox-executor/tests/test_container_images.py`. No engine source changes.

- Design: one layer in `holon-base`, run as the `holon` user, seeds the npx cache and smoke-checks it offline
  (`RUN npx --yes prettier@3.8.4 --version && npx --yes --offline prettier@3.8.4 --version`). The engine's existing
  resolver already accepts an npx cache entry recorded as `prettier@<pin>` ahead of the PATH install and the registry
  fallback. An unbaked pin keeps today's registry fallback and fails with the npm error and the reproduce command.
- Prototype (throwaway worktree of `bc9eec7d`, own image tag, both removed): with `--network none` the resolver returned
  the cache binary for a Coherence checkout, formatted a Markdown file with 3.8.4, and
  `npx --yes [--offline] prettier@3.8.4 --version` printed `3.8.4`. Only
  `test_no_prettier_3_8_4_pin_in_dockerfile_or_formatting` changed outcome; with the test edit 599 passed in the fifteen
  modules that read the Dockerfile or the resolver, plus the seven self-doc guard modules.
- Build-time blocker on this network: the Fortinet proxy re-signs `registry.npmjs.org` only, so the new layer cannot be
  built here (`UNABLE_TO_VERIFY_LEAF_SIGNATURE` in `docker build`; the prototype used `registry.yarnpkg.com`, which
  verifies). After the merge the images must be rebuilt from a network that reaches the registry, or the rebuild fails
  at this layer and the old images stay in place.
- Ordering against bean `0846`: touch sets are disjoint and the behaviours are independent (`0846` changes only the
  unpinned path of the review Markdown gate); launch this slice first because it unblocks every Coherence flow.
- Option 2 (Coherence pin move) is no longer needed to unblock flows; it stays optional as a way to drop the second
  baked release. Parked Coherence flows can resume from their checkpoints once the rebuilt images are installed.
- 2026-12-09T00:50:45Z: Option 1 slice launched: intent re-validated on HAC main 8a937b51 (intent-check Missing: none,
  launch_readiness no overlap, the two scope files unchanged since bc9eec7d); coverage map
  todo/intent-coverage-0854.json maps the two slice items and excludes the four post-merge items; flow
  hac-image-bakes-target-prettier on claude-agent/claude-fable-5-2.
- 2026-12-09T01:49:46Z: Option 1 slice: HAC PR #695 (head defeacce) passed all 5 stages on
  claude-agent/claude-fable-5-2: Stage 4 consensus 3/3 APPROVED at iteration 1 (0/0/0 findings), Stage 5 calibration
  plans/I-1796777463-hac-image-bakes-target-prettier/P-1796777503-CLA-CF5.2_calibration.md in the PR diff (EV predicted
  69.43, actual 63.14), 18/18 checks pass incl. the Docker build with the new layer, MERGEABLE/CLEAN on main 8a937b51;
  diff is the one Dockerfile RUN line with its why-comment plus the test class edit, no docstrings or other comments.
  Awaiting maintainer merge; bean stays in-progress until the merge, image rebuild and the offline probe in each role
  image.
- 2026-12-09T03:37:47Z: Post-merge of HAC PR #695 (main bbf2d221): option 1 slice merged; the image probe FAILED, so the
  bean stays in-progress. install_holon rebuild failed twice at the agent-codex target: Dockerfile RUN npx --yes
  prettier@3.8.4 fails with UNABLE_TO_VERIFY_LEAF_SIGNATURE on registry.npmjs.org (the TLS interception the bean
  predicted). The role images still carry org.holon.source-commit 8a937b5133431975d0fd8b5d89fe466a400e1ee4 (created
  2026-12-09T00:44Z), and the offline probe fails in all five: holon/agent-claude, agent-codex, agent-opencode, agent-pi
  and agent-antigravity print npm ENOTCACHED for prettier@3.8.4. Stays in-progress until the images are rebuilt from a
  network that reaches the registry and the probe prints 3.8.4 with --network none.
- 2026-12-09T05:21:03Z: Post-merge 2026-12-09: image rebuild skipped: registry check to
  https://registry.npmjs.org/prettier/3.8.4 printed 000 (curl exit 60, SSL certificate error), not 200, so install_holon
  was not run and the role-image probes were not run. Stays in-progress; PR #695 not yet confirmed to ship the 3.8.4
  bake in the images.
- 2026-12-09T05:56:26Z: Delivered: HAC #695 merged; images rebuilt on a registry-reachable network at main 9011e896
  (install_holon.py --holon-only exit 0). Offline probe docker run --network none <image> npx --yes --offline
  prettier@3.8.4 --version printed 3.8.4 for agent-claude, agent-codex, agent-opencode, agent-pi, agent-antigravity,
  each labelled source commit 9011e896. Note: any later image rebuild still needs registry.npmjs.org reachable without
  TLS interception.

## Acceptance

- A Coherence flow passes Stage 2 plan formatting in a role container with no network access.
- The Prettier release the engine runs for Coherence is the release Coherence CI runs.
- Option 1 slice (HAC image bake): the `holon-base` stage seeds the `holon` user's npx cache with `prettier@3.8.4` and
  the build fails when the cache cannot serve it offline; the global `prettier@3.10.2` install is unchanged.
- Option 1 slice: `test_container_images.py` pins the baked release list to `["3.8.4"]`; no file under `src` changes.
- Option 1 slice: in each rebuilt role image, `docker run --rm --network none` with a Coherence checkout mounted
  resolves `resolve_prettier_command` to a binary under `/home/holon/.npm/_npx/` reporting `3.8.4`.
- Option 1 slice: a parked Coherence flow resumed from its checkpoint passes Stage 2 plan formatting.

## Resolution

HAC PR #695 bakes prettier@3.8.4 into the role images' npx cache with a build-time offline check. After the rebuild at
main 9011e896, all five agent images print 3.8.4 offline. Parked Coherence flows resumed and merged (#162-#165).
