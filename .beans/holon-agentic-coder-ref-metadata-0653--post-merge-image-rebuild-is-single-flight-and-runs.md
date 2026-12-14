---
# holon-agentic-coder-ref-metadata-0653
title: "Post-merge image rebuild is single-flight and runs only when the merge changed an image input"
status: completed
type: task
priority: normal
tags:
  - harness
created_at: 2026-12-01T04:01:11Z
updated_at: 2026-12-13T14:27:02Z
---

## Notes

### Evidence (fifth-merge audit, 2026-12-01)

- HAC #461 (02:24:55Z), Coherence #98 (02:25:17Z) and HAC #463 (02:28:35Z) merged within four minutes; three
  `post-pr-merge` subagents ran at once and each started `install_holon.py`, which syncs both `main` worktrees, cuts a
  `build-images-<sha>` worktree and runs Buildx Bake over all eight images. Each attempt failed on the same npm TLS
  error (bean `0646`); one retried per target (`bake-463-excl-codex.log.*`, 02:48Z to 02:57Z).
- Five rebuild attempts were made today for seven merges; none rebuilt `holon/agent-claude`.
- A Coherence-only merge (#98) does not change any `holon-agentic-coder` image input, and an HAC merge does not change
  the `holon-coherence` image; both are rebuilt every time.
- Related: bean `0595` (concurrent `install_holon.py` runs race on `FETCH_HEAD`).

### Proposed Change

1. `install_holon.py` takes the harness lock (or its own lock file) for the build phase; a second caller waits and then
   skips the build if the images already carry the current `origin/main` commit.
2. The script builds a repository's images only when the merged range touches an image input
   (`apps/sandbox-executor/src/`, `entrypoint/`, `Dockerfile`, `docker-bake.hcl`, lock files; the Coherence
   equivalents), and says which images it skipped and why.
3. `post-pr-merge` runs Step 2 once per batch when several merges are handled together.

### Expected gain and cost

- Gain: one build per batch instead of one per merge (a full bake is about 4 to 9 min and loads the Docker engine that
  live flows share); no duplicated failure reports. Cost: a lock and a path filter in one harness script, plus tests.

## Acceptance Criteria

- [x] Two concurrent `install_holon.py` runs produce one image build; the second reports that it reused it.
- [x] A merge that touches no image input skips the image build and says so.
- [x] Tests cover the lock and the path filter under `uv run pytest`.

## Resolution

Implemented single-flight image rebuild reuse and input-path filtering across both `install_holon.py` and
`install_coherence.py`:

- Added `.agents/scripts/image_build_guard.py` (`decide_image_build`, `record_built_images`, `changed_image_inputs`,
  `matches_image_input`) to inspect `org.holon.source-commit` labels on `holon/*` images and `.Id`-verified build state
  (`~/.holon/state/install-image-builds.json`) for `holon-coherence:latest`.
- Updated `.agents/skills/install_holon/scripts/install_holon.py` and
  `.agents/skills/install_coherence/scripts/install_coherence.py` to evaluate `decide_image_build` under `install_lock`
  after syncing: concurrent callers skip the build when the local images already match `origin/main` (logging reuse),
  and merges touching no image input skip the build (logging skipped images and reason), with `--force` (and
  `--no-cache`) overriding unconditionally.
- Updated `.agents/skills/install_holon/SKILL.md`, `.agents/skills/install_coherence/SKILL.md`, and
  `.agents/skills/post_pr_merge/SKILL.md` to document single-flight batch execution, input filtering, and `--force`.
- Added unit tests in `tests/test_install_holon.py` covering concurrent reuse under `install_lock`, image-input path
  filtering for both `holon-agentic-coder` and `holon-coherence`, missing/mismatched image detection, and `--force` /
  `--no-cache` overrides.
