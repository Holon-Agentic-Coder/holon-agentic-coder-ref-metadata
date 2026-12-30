---
name: install-coherence
description:
  Builds the holon-coherence container image via Docker Buildx Bake and installs or updates the latest version of the
  holon-coherence CLI tool via uv tool install. Activate this skill whenever the user asks to install, update, rebuild,
  or upgrade holon-coherence or its Docker image.
---

# Install Holon-Coherence Skill (`install-coherence`)

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill provides an automated workflow for building the `holon-coherence` container image using Docker Buildx Bake
and installing or updating the host-side `holon-coherence` CLI tool via `uv tool install`.

---

## Architecture & Operational Principles

1. **Holon-Coherence Overview**:
   - `holon-coherence` is the network optimization proxy and telemetry gateway for the Holon ecosystem.
   - It packages a Docker image built via `build_image.sh` (`docker-bake.hcl`).
   - Its host CLI entrypoint is defined in `pyproject.toml` (`holon-coherence = "holon_coherence.cli:main"`).

2. **Hermetic Host Tool Installation (`uv tool install`)**:
   - The CLI binary must be installed via `uv tool install --force --reinstall --editable apps/holon-coherence/main`.
   - `--editable` ensures executables placed in `~/.local/bin/` reflect live repository changes without manual
     re-packaging.

---

## Execution Phases

### Phase 1: Prerequisite Validation

Verify the local environment satisfies all execution requirements:

1. `uv` is installed and reports its version (`uv --version`).
2. Docker CLI is installed (`docker --version`).
3. Docker daemon is running and responsive (`docker info`).
4. Docker Buildx plugin is installed (`docker buildx version`).

### Phase 2: Upstream Git Synchronization (Optional)

Unless `--no-sync` is specified, fetch the latest references and fast-forward trunk. The `main` worktree must be on
`main`, free of tracked changes and identical to `origin/main`; the script stops with an error otherwise:

```bash
uv run python .agents/scripts/sync_main.py apps/holon-coherence/main
```

While a flow, wrapper, lease or container lives on this host, the installer moves nothing, installs nothing, names what
lives (`POSTPONED`) and exits 4. Run it again when nothing named lives.

Never `git pull` here: concurrent fetches in the same worktree rewrite its `FETCH_HEAD` between the pull's fetch and its
merge ("Cannot fast-forward to multiple branches"). `sync_main.py` fetches `main` into `origin/main` without writing
`FETCH_HEAD` (retrying on ref-lock contention), then runs `git merge --ff-only origin/main`; by hand that is
`git fetch --no-write-fetch-head origin +refs/heads/main:refs/remotes/origin/main` followed by
`git merge --ff-only origin/main`. Concurrent installs (this skill and `install-holon`) serialise on
`holon-install.lock`.

### Phase 3: Docker Image Build via Docker Buildx Bake

Rebuild the `holon-coherence` Docker image with latest source and dependencies. The build never runs in the `main`
worktree: the script builds from a temporary detached worktree (`build-images-<sha>-<pid>-<token>`, unique per run) at
`origin/main` and removes it. By hand:

```bash
git -C apps/holon-coherence/main worktree add --detach ../build-images-<sha> origin/main
./apps/holon-coherence/build-images-<sha>/build_image.sh
git -C apps/holon-coherence/main worktree remove --force ../build-images-<sha>
```

### Phase 4: CLI Tool Installation via `uv tool install`

Install or update the `holon-coherence` executable in `~/.local/bin/`. The editable install points at the `main`
worktree, which is why it must stay on `main`, identical to `origin/main`:

```bash
uv tool install --force --reinstall --editable apps/holon-coherence/main
```

### Phase 5: Verification & Health Checks

1. Verify registered tools:
   ```bash
   uv tool list
   ```
2. Verify binary path and help output:
   ```bash
   which holon-coherence && holon-coherence -h
   ```
3. Inspect local Docker image:
   ```bash
   docker image inspect holon-coherence:latest
   ```

---

## Automated Orchestrator Script

A dedicated Python orchestrator is available at [install_coherence.py](scripts/install_coherence.py):

```bash
# Run full build and installation for holon-coherence
uv run python .agents/skills/install_coherence/scripts/install_coherence.py

# Dry-run to preview actions
uv run python .agents/skills/install_coherence/scripts/install_coherence.py --dry-run

# Skip Docker build (reinstall CLI only)
uv run python .agents/skills/install_coherence/scripts/install_coherence.py --skip-image

# Skip CLI install (rebuild Docker image only)
uv run python .agents/skills/install_coherence/scripts/install_coherence.py --skip-tool

# Force image rebuild even if image already matches origin/main or no image input changed
uv run python .agents/skills/install_coherence/scripts/install_coherence.py --force
```

Image rebuilds share `holon-install.lock` with `install-holon`: concurrent callers serialize and reuse a build that
already matches `origin/main`, and merges touching no Coherence image input (`src/`, `Dockerfile`, `docker-bake.hcl`,
`build_image.sh`, `pyproject.toml`, `uv.lock`, `.dockerignore`) skip the image build unless `--force` or `--no-cache` is
passed.
