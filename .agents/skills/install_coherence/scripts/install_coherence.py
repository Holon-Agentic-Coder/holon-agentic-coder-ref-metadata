#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import os
import secrets
import shutil
import subprocess
import sys
from collections.abc import Generator
from pathlib import Path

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
    print(f"{COLOR_GREEN}SUCCESS:{COLOR_RESET} {msg}")


def log_warn(msg: str) -> None:
    print(f"{COLOR_YELLOW}WARNING:{COLOR_RESET} {msg}")


def log_error(msg: str) -> None:
    print(f"{COLOR_RED}ERROR:{COLOR_RESET} {msg}", file=sys.stderr)


def check_prerequisites() -> None:
    log_info("Validating system prerequisites for holon-coherence...")

    if not shutil.which("uv"):
        log_error("uv package runner is not found on PATH.")
        log_error("Install uv via: curl -LsSf https://astral.sh/uv/install.sh | sh")
        sys.exit(1)
    uv_ver = subprocess.run(["uv", "--version"], capture_output=True, text=True).stdout.strip()
    log_success(f"Found uv: {uv_ver}")

    if not shutil.which("docker"):
        log_error("Docker CLI is not found on PATH.")
        sys.exit(1)

    res = subprocess.run(["docker", "info"], capture_output=True, text=True)
    if res.returncode != 0:
        log_error("Docker daemon is not running. Please start Docker Desktop or the Docker daemon.")
        sys.exit(1)
    log_success("Docker daemon is running.")

    res = subprocess.run(["docker", "buildx", "version"], capture_output=True, text=True)
    if res.returncode != 0:
        log_error("Docker Buildx plugin is not working.")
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


def build_image(repo_path: Path, no_cache: bool = False, dry_run: bool = False) -> None:
    log_info("Building holon-coherence Docker container image via Buildx Bake...")
    build_script = repo_path / "build_image.sh"
    if not build_script.exists():
        log_error(f"Build script not found: {build_script}")
        sys.exit(1)

    cmd = [str(build_script)]
    if no_cache:
        cmd.append("--no-cache")
    run_echoed(cmd, cwd=repo_path, dry_run=dry_run, on_failure=log_error)
    log_success("holon-coherence Docker image built and loaded.")


def install_cli(package_path: Path, editable: bool = True, dry_run: bool = False) -> None:
    log_info(f"Installing holon-coherence CLI from {package_path}...")
    cmd = ["uv", "tool", "install", "--force", "--reinstall"]
    if editable:
        cmd.append("--editable")
    cmd.append(str(package_path))
    run_echoed(cmd, dry_run=dry_run, on_failure=log_error)
    log_success("holon-coherence CLI installed into ~/.local/bin/.")


def verify_installation(dry_run: bool = False) -> None:
    if dry_run:
        log_info("[DRY-RUN] Skipping verification.")
        return

    log_info("Verifying holon-coherence installation...")
    coherence_bin = shutil.which("holon-coherence")
    if coherence_bin:
        log_success(f"Executable holon-coherence resolved at: {coherence_bin}")
    else:
        log_error("Executable holon-coherence not found on PATH!")
        sys.exit(1)

    res = subprocess.run(["docker", "image", "inspect", "holon-coherence:latest"], capture_output=True, text=True)
    if res.returncode == 0:
        log_success("Docker image holon-coherence:latest is present locally.")
    else:
        log_warn("Docker image holon-coherence:latest was not found in local Docker store.")


def _build_coherence_image(coherence_path: Path, *, no_cache: bool, dry_run: bool, force: bool) -> None:
    spec = image_build_guard.COHERENCE_SPEC
    decision = image_build_guard.decide_image_build(coherence_path, spec, force=force, no_cache=no_cache)
    if not decision.should_build:
        log_info(f"Skipping {spec.component} image build ({', '.join(spec.images)}): {decision.reason}.")
        return
    log_info(f"Building {spec.component} image: {decision.reason}.")
    with build_worktree(coherence_path, dry_run=dry_run) as build_path:
        build_image(build_path, no_cache=no_cache, dry_run=dry_run)
    if not dry_run:
        image_build_guard.record_built_images(spec, decision.target_commit)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build Docker container image and install holon-coherence CLI via uv tool install."
    )
    parser.add_argument("--skip-image", action="store_true", help="Skip Docker image build")
    parser.add_argument("--skip-tool", action="store_true", help="Skip uv tool install step")
    parser.add_argument("--no-cache", action="store_true", help="Build Docker image without cache")
    parser.add_argument(
        "--force", action="store_true", help="Force Docker image rebuild even when inputs are unchanged"
    )
    parser.add_argument("--no-sync", action="store_true", help="Skip git fetch/pull")
    parser.add_argument("--non-editable", action="store_true", help="Install standard wheel instead of editable mode")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without modifying state")

    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    workspace_root = script_dir.parents[3]
    coherence_path = workspace_root / "apps" / "holon-coherence" / "main"

    if not coherence_path.exists():
        log_error(f"holon-coherence workspace not found at {coherence_path}")
        sys.exit(1)

    log_info("Starting holon-coherence Installation Pipeline")
    check_prerequisites()

    with install_lock(workspace_root, dry_run=args.dry_run):
        if not args.no_sync:
            sync_git_worktree(coherence_path, dry_run=args.dry_run)

        if not args.skip_image:
            _build_coherence_image(coherence_path, no_cache=args.no_cache, dry_run=args.dry_run, force=args.force)

        if not args.skip_tool:
            install_cli(coherence_path, editable=not args.non_editable, dry_run=args.dry_run)

    verify_installation(dry_run=args.dry_run)
    log_success("holon-coherence installation completed successfully.")


if __name__ == "__main__":
    main()
