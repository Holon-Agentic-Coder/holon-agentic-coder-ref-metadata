#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import os
import secrets
import shutil
import subprocess
import sys
from collections.abc import Callable, Generator
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import harness_lock  # noqa: E402
import image_build_guard  # noqa: E402
import sync_main  # noqa: E402
from harness_shell import run_echoed  # noqa: E402

INSTALL_LOCK_NAME = "holon-install.lock"
INSTALL_LOCK_SECONDS = 3600

COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[1;32m"
COLOR_RED = "\033[1;31m"
COLOR_YELLOW = "\033[1;33m"
COLOR_RESET = "\033[0m"


def log_info(msg: str) -> None:
    print(f"{COLOR_BOLD}INFO:{COLOR_RESET} {msg}")


def log_success(msg: str) -> None:
    print(f"{COLOR_GREEN}✅ {msg}{COLOR_RESET}")


def log_warn(msg: str) -> None:
    print(f"{COLOR_YELLOW}⚠️  {msg}{COLOR_RESET}")


def log_error(msg: str) -> None:
    print(f"{COLOR_RED}❌ {msg}{COLOR_RESET}", file=sys.stderr)


def check_prerequisites() -> None:
    log_info("Validating system prerequisites...")

    if not shutil.which("uv"):
        log_error("uv package runner is not installed or not on PATH.")
        log_error("Install uv via: curl -LsSf https://astral.sh/uv/install.sh | sh")
        sys.exit(1)
    uv_ver = subprocess.run(["uv", "--version"], capture_output=True, text=True).stdout.strip()
    log_success(f"Found uv: {uv_ver}")

    if not shutil.which("docker"):
        log_error("Docker CLI is not found on PATH.")
        sys.exit(1)

    res = subprocess.run(["docker", "info"], capture_output=True, text=True)
    if res.returncode != 0:
        log_error("Docker daemon is not running. Please start Docker.")
        sys.exit(1)
    log_success("Docker daemon is active and responsive.")

    res = subprocess.run(["docker", "buildx", "version"], capture_output=True, text=True)
    if res.returncode != 0:
        log_error("Docker Buildx plugin is not installed or not working.")
        sys.exit(1)
    log_success(f"Found Docker Buildx: {res.stdout.strip()}")


def _git_out(repo_path: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=repo_path, capture_output=True, text=True, check=False)
    return res.stdout.strip() if res.returncode == 0 else ""


def sync_git_worktree(repo_path: Path, dry_run: bool = False) -> None:
    log_info(f"Syncing repository worktree at {repo_path}...")
    if dry_run:
        print(f"  [DRY-RUN] (cwd={repo_path}) git fetch origin main && git merge --ff-only origin/main")
        return
    if _git_out(repo_path, "status", "--porcelain", "--untracked-files=no"):
        log_error(f"{repo_path} has uncommitted tracked changes; the main worktree must match origin/main.")
        sys.exit(1)
    try:
        sync_main.sync_main_worktree(repo_path)
    except sync_main.SyncError as error:
        log_error(str(error))
        sys.exit(1)
    log_success(f"Synchronised {repo_path.parent.name}/main at origin/main.")


def unique_build_path(repo_path: Path, sha: str) -> Path:
    return repo_path.parent / f"build-images-{sha}-{os.getpid()}-{secrets.token_hex(3)}"


@contextlib.contextmanager
def build_worktree(repo_path: Path, dry_run: bool = False) -> Generator[Path]:
    if dry_run:
        yield repo_path
        return
    sha = _git_out(repo_path, "rev-parse", "--short", "origin/main")
    build_path = unique_build_path(repo_path, sha)
    try:
        run_echoed(
            ["git", "worktree", "add", "--detach", str(build_path), "origin/main"], cwd=repo_path, on_failure=log_error
        )
        yield build_path
    finally:
        run_echoed(
            ["git", "worktree", "remove", "--force", str(build_path)], cwd=repo_path, check=False, on_failure=log_error
        )
        run_echoed(["git", "worktree", "prune"], cwd=repo_path, check=False, on_failure=log_error)


@contextlib.contextmanager
def install_lock(workspace_root: Path, dry_run: bool = False) -> Generator[None]:
    if dry_run:
        yield
        return
    with harness_lock.exclusive_lock(
        workspace_root,
        INSTALL_LOCK_NAME,
        INSTALL_LOCK_SECONDS,
        on_wait=lambda: log_info("Another holon install is running; waiting for it to finish..."),
    ):
        yield


@contextlib.contextmanager
def runner_image_lock(builds_holon_images: bool, dry_run: bool = False) -> Generator[None]:
    # why: run_holon_flow.py holds this lock itself before it calls this script, so the child must not take it again
    if dry_run or not builds_holon_images or os.environ.get(harness_lock.RUNNER_IMAGE_LOCK_HELD_ENV) == "1":
        yield
        return
    harness_lock.RUNNER_IMAGE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with harness_lock.exclusive_file_lock(
        harness_lock.RUNNER_IMAGE_LOCK,
        INSTALL_LOCK_SECONDS,
        on_wait=lambda: log_info("A runner image rebuild is running; waiting for it to finish..."),
    ):
        yield


def _run_build_script(repo_path: Path, rel_script: Path, label: str, no_cache: bool, dry_run: bool) -> None:
    log_info(f"Building {label} Docker image(s) via Buildx Bake...")
    build_script = repo_path / rel_script
    if not build_script.exists():
        log_error(f"Build script not found: {build_script}")
        sys.exit(1)
    cmd = [str(build_script), *(["--no-cache"] if no_cache else [])]
    run_echoed(cmd, cwd=repo_path, dry_run=dry_run, on_failure=log_error)
    log_success(f"{label} Docker image(s) built and loaded.")


def build_holon_agentic_coder_images(repo_path: Path, no_cache: bool = False, dry_run: bool = False) -> None:
    _run_build_script(
        repo_path, Path("apps/sandbox-executor/build_all_images.sh"), "holon-agentic-coder", no_cache, dry_run
    )


def build_holon_coherence_images(repo_path: Path, no_cache: bool = False, dry_run: bool = False) -> None:
    _run_build_script(repo_path, Path("build_image.sh"), "holon-coherence", no_cache, dry_run)


def _install_uv_tool(package_path: Path, name: str, editable: bool, dry_run: bool) -> None:
    log_info(f"Installing {name} CLI from {package_path}...")
    cmd = ["uv", "tool", "install", "--force", "--reinstall", *(["--editable"] if editable else []), str(package_path)]
    run_echoed(cmd, dry_run=dry_run, on_failure=log_error)
    log_success(f"{name} CLI installed successfully.")


def install_holon_cli(package_path: Path, editable: bool = True, dry_run: bool = False) -> None:
    _install_uv_tool(package_path, "holon", editable, dry_run)


def install_holon_coherence_cli(package_path: Path, editable: bool = True, dry_run: bool = False) -> None:
    _install_uv_tool(package_path, "holon-coherence", editable, dry_run)


def verify_installation(dry_run: bool = False) -> None:
    if dry_run:
        log_info("[DRY-RUN] Skipping verification.")
        return

    log_info("Verifying installed tools and built images...")
    res = subprocess.run(["uv", "tool", "list"], capture_output=True, text=True)
    print(res.stdout)

    for tool_name in ["holon", "holon-coherence"]:
        tool_bin = shutil.which(tool_name)
        if tool_bin:
            log_success(f"Executable {tool_name} is resolved at: {tool_bin}")
        else:
            log_error(f"Executable {tool_name} was NOT found on PATH!")

    images = [
        "holon/base:latest",
        "holon/orchestrator:latest",
        "holon/agent-antigravity:latest",
        "holon-coherence:latest",
    ]
    for img in images:
        res = subprocess.run(["docker", "image", "inspect", img], capture_output=True, text=True)
        if res.returncode == 0:
            log_success(f"Docker image {img} is present locally.")
        else:
            log_warn(f"Docker image {img} was not found in local image store.")


class _InstallTargets(NamedTuple):
    holon_repo: Path
    coherence_repo: Path
    holon_package: Path
    build_holon: bool
    build_coherence: bool

    def holon_repo_selected(self) -> bool:
        return self.build_holon and self.holon_repo.exists()

    def coherence_repo_selected(self) -> bool:
        return self.build_coherence and self.coherence_repo.exists()

    def holon_package_selected(self) -> bool:
        return self.build_holon and self.holon_package.exists()


def _sync_sources(targets: _InstallTargets, dry_run: bool) -> None:
    if targets.holon_repo_selected():
        sync_git_worktree(targets.holon_repo, dry_run=dry_run)
    if targets.coherence_repo_selected():
        sync_git_worktree(targets.coherence_repo, dry_run=dry_run)


def _build_repo_images(
    repo_path: Path,
    spec: image_build_guard.ImageSpec,
    builder: Callable[[Path, bool, bool], None],
    *,
    no_cache: bool,
    dry_run: bool,
    force: bool,
) -> None:
    decision = image_build_guard.decide_image_build(repo_path, spec, force=force, no_cache=no_cache)
    if not decision.should_build:
        log_info(f"Skipping {spec.component} image build ({', '.join(spec.images)}): {decision.reason}.")
        return
    log_info(f"Building {spec.component} images: {decision.reason}.")
    with build_worktree(repo_path, dry_run=dry_run) as build_path:
        builder(build_path, no_cache, dry_run)
    if not dry_run:
        image_build_guard.record_built_images(spec, decision.target_commit)


def _build_images(targets: _InstallTargets, no_cache: bool, dry_run: bool, force: bool = False) -> None:
    if targets.holon_repo_selected():
        _build_repo_images(
            targets.holon_repo,
            image_build_guard.HOLON_SPEC,
            build_holon_agentic_coder_images,
            no_cache=no_cache,
            dry_run=dry_run,
            force=force,
        )
    if targets.coherence_repo_selected():
        _build_repo_images(
            targets.coherence_repo,
            image_build_guard.COHERENCE_SPEC,
            build_holon_coherence_images,
            no_cache=no_cache,
            dry_run=dry_run,
            force=force,
        )


def _install_tools(targets: _InstallTargets, editable: bool, dry_run: bool) -> None:
    if targets.holon_package_selected():
        install_holon_cli(targets.holon_package, editable=editable, dry_run=dry_run)
    if targets.coherence_repo_selected():
        install_holon_coherence_cli(targets.coherence_repo, editable=editable, dry_run=dry_run)


def _run_install_steps(args: argparse.Namespace, targets: _InstallTargets, editable: bool) -> None:
    if not args.no_sync:
        _sync_sources(targets, args.dry_run)
    if not args.skip_images:
        _build_images(targets, args.no_cache, args.dry_run, force=getattr(args, "force", False))
    if not args.skip_tools:
        _install_tools(targets, editable, args.dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build Docker images and install latest holon and holon-coherence CLIs via uv tool install."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", default=True, help="Build and install both components (default)")
    group.add_argument("--holon-only", action="store_true", help="Build and install holon-agentic-coder only")
    group.add_argument("--coherence-only", action="store_true", help="Build and install holon-coherence only")

    parser.add_argument("--skip-images", action="store_true", help="Skip Docker image builds")
    parser.add_argument("--skip-tools", action="store_true", help="Skip uv tool install steps")
    parser.add_argument("--no-cache", action="store_true", help="Build Docker images without cache")
    parser.add_argument(
        "--force", action="store_true", help="Force Docker image rebuilds even when inputs are unchanged"
    )
    parser.add_argument("--no-sync", action="store_true", help="Skip git fetch/pull")
    parser.add_argument("--non-editable", action="store_true", help="Install standard wheels instead of editable mode")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without modifying state")

    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    workspace_root = script_dir.parents[3]

    holon_agentic_coder_path = workspace_root / "apps" / "holon-agentic-coder" / "main"
    holon_coherence_path = workspace_root / "apps" / "holon-coherence" / "main"
    holon_package_path = holon_agentic_coder_path / "apps" / "sandbox-executor"

    targets = _InstallTargets(
        holon_repo=holon_agentic_coder_path,
        coherence_repo=holon_coherence_path,
        holon_package=holon_package_path,
        build_holon=not args.coherence_only,
        build_coherence=not args.holon_only,
    )
    editable = not args.non_editable

    log_info("Starting Holon Ecosystem Installation & Build Pipeline")
    check_prerequisites()

    builds_holon_images = targets.build_holon and not args.skip_images and holon_agentic_coder_path.exists()
    with (
        runner_image_lock(builds_holon_images, dry_run=args.dry_run),
        install_lock(workspace_root, dry_run=args.dry_run),
    ):
        _run_install_steps(args, targets, editable)

    verify_installation(dry_run=args.dry_run)
    log_success("All tasks completed successfully!")


if __name__ == "__main__":
    main()
