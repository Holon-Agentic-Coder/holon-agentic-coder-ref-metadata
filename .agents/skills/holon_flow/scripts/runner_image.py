from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import time
import urllib.request
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import engine_in_use
import harness_lock
import sync_main

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
# why: the engine pre-flight compares the image label with HEAD of this editable install's package directory
ENGINE_SOURCE_DIR = WORKSPACE_ROOT / "apps" / "holon-agentic-coder" / "main" / "apps" / "sandbox-executor"
INSTALL_SCRIPT = WORKSPACE_ROOT / ".agents" / "skills" / "install_holon" / "scripts" / "install_holon.py"
SOURCE_COMMIT_LABEL = "org.holon.source-commit"
IMAGE_BUILD_INPUTS = ("src", "entrypoint", "Dockerfile")
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
REGISTRY_PROBE_URL = "https://registry.npmjs.org/prettier"
REGISTRY_PROBE_SECONDS = 15
COMMAND_SECONDS = 15
REBUILD_WAIT_SECONDS = 20 * 60
REBUILD_SECONDS = 60 * 60

Runner = Callable[..., subprocess.CompletedProcess]


@dataclass(frozen=True)
class RunnerImageState:
    image: str
    image_commit: str | None
    host_commit: str
    stale: bool

    def describe(self) -> str:
        return f"image {self.image} built from {self.image_commit or 'unlabeled'}; host engine at {self.host_commit}"


def runner_image(agent: str) -> str:
    agent_id = agent.strip().lower().replace("-agent", "").replace("agent-", "")
    return f"holon/agent-{agent_id}"


def _quiet(run: Runner, cmd: list[str]) -> subprocess.CompletedProcess | None:
    try:
        return run(cmd, capture_output=True, text=True, timeout=COMMAND_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _succeeds(run: Runner, cmd: list[str]) -> bool:
    completed = _quiet(run, cmd)
    return completed is not None and completed.returncode == 0


def _full_sha(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and FULL_SHA.match(value.strip()) else None


def image_labels(image: str, run: Runner) -> dict | None:
    completed = _quiet(run, ["docker", "image", "inspect", "--format", "{{json .Config.Labels}}", image])
    if completed is None or completed.returncode != 0:
        return None
    try:
        labels = json.loads(completed.stdout or "")
    except json.JSONDecodeError:
        return None
    return labels if isinstance(labels, dict) else {}


def host_engine_commit(run: Runner, source_dir: Path) -> str | None:
    git = ["git", "-C", str(source_dir)]
    if not _succeeds(run, [*git, "ls-files", "--error-unmatch", "--", "Dockerfile"]):
        return None
    completed = _quiet(run, [*git, "rev-parse", "HEAD"])
    return _full_sha(completed.stdout) if completed is not None and completed.returncode == 0 else None


def build_inputs_changed(run: Runner, source_dir: Path, image_commit: str) -> bool:
    git = ["git", "-C", str(source_dir)]
    if not _succeeds(run, [*git, "cat-file", "-e", f"{image_commit}^{{commit}}"]):
        return True
    if not _succeeds(run, [*git, "diff", "--quiet", image_commit, "--", *IMAGE_BUILD_INPUTS]):
        return True
    untracked = _quiet(run, [*git, "ls-files", "--others", "--exclude-standard", "--", *IMAGE_BUILD_INPUTS])
    return untracked is None or untracked.returncode != 0 or bool(untracked.stdout.strip())


def inspect_runner_image(
    image: str, run: Runner = subprocess.run, source_dir: Path = ENGINE_SOURCE_DIR
) -> RunnerImageState | None:
    # why: mirrors the engine pre-flight, which skips when it cannot inspect and blocks only on changed build inputs
    labels = image_labels(image, run)
    if labels is None:
        return None
    host_commit = host_engine_commit(run, source_dir)
    if host_commit is None:
        return None
    image_commit = _full_sha(labels.get(SOURCE_COMMIT_LABEL))
    stale = image_commit is None or build_inputs_changed(run, source_dir, image_commit)
    return RunnerImageState(image, image_commit, host_commit, stale)


def registry_reachable(url: str = REGISTRY_PROBE_URL) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=REGISTRY_PROBE_SECONDS) as response:
            return response.status == 200
    except (OSError, ValueError, http.client.HTTPException):  # why: each means the registry is unreachable
        return False


def rebuild_runner_images() -> int:
    env = {**os.environ, harness_lock.RUNNER_IMAGE_LOCK_HELD_ENV: "1"}
    cmd = ["uv", "run", "python", str(INSTALL_SCRIPT), "--holon-only"]
    try:
        return subprocess.run(cmd, cwd=WORKSPACE_ROOT, env=env, timeout=REBUILD_SECONDS, check=False).returncode
    except (OSError, subprocess.TimeoutExpired):
        return -1


def stale_image_refusal(state: RunnerImageState, reason: str) -> str:
    return (
        f"Refusing launch: runner image {state.image} is stale (built from {state.image_commit or 'unlabeled'}, "
        f"expected host engine commit {state.host_commit}); {reason}. No branch, checkpoint or ledger was written. "
        f"Rebuild with 'uv run python .agents/skills/install_holon/scripts/install_holon.py --holon-only' and relaunch."
    )


def other_flows() -> list[str]:
    return engine_in_use.reasons(WORKSPACE_ROOT, is_launch=True)


def in_use_refusal(state: RunnerImageState, users: list[str]) -> str:
    return (
        f"Refusing launch: runner image {state.image} is stale (built from {state.image_commit or 'unlabeled'}, "
        f"expected host engine commit {state.host_commit}), and holon is in use: {', '.join(users)}. Nothing was "
        f"rebuilt or installed, because that would change the engine under a live flow. No branch, checkpoint or "
        f"ledger was written. Way out: launch again when none of them lives; "
        f"the launch then rebuilds the image by itself. Remove a named lease or container only when it is proved "
        f"that its flow has died: its process is gone on its host and no holon flow process runs for it."
    )


def useless_rebuild_refusal(state: RunnerImageState, exit_code: int, in_use: Callable[[], list[str]]) -> str:
    # why: a build script can end with the same code, so only a flow that is found makes it the cause
    if exit_code == sync_main.IN_USE_EXIT and (users := in_use()):
        return in_use_refusal(state, users)
    return stale_image_refusal(
        state, f"one rebuild (install_holon.py --holon-only, exit {exit_code}) did not refresh it"
    )


@contextmanager
def timed(log: Callable[[str], None], name: str, clock: Callable[[], float]) -> Generator[None]:
    started = clock()
    try:
        yield
    finally:
        log(f"runner-image: {name} took {clock() - started:.1f} s")


def _refresh(
    state: RunnerImageState,
    waited: bool,
    log: Callable[[str], None],
    check: Callable[[str], RunnerImageState | None],
    probe: Callable[[], bool],
    rebuild: Callable[[], int],
    clock: Callable[[], float],
    in_use: Callable[[], list[str]],
) -> str | None:
    with timed(log, "re-check under the rebuild lock", clock):
        fresh = check(state.image)
    if fresh is None or not fresh.stale:
        log("runner-image: already refreshed" + (" by the concurrent rebuild" if waited else ""))
        return None
    if users := in_use():
        return in_use_refusal(fresh, users)
    if waited:
        return stale_image_refusal(
            fresh, "the concurrent rebuild did not refresh it, so no second rebuild was attempted"
        )
    with timed(log, f"registry probe {REGISTRY_PROBE_URL}", clock):
        reachable = probe()
    if not reachable:
        return stale_image_refusal(
            fresh, f"the npm registry ({REGISTRY_PROBE_URL}) is unreachable, so no rebuild was attempted"
        )
    with timed(log, "rebuild via install_holon.py --holon-only", clock):
        exit_code = rebuild()
    with timed(log, "re-check after the rebuild", clock):
        rebuilt = check(state.image)
    if rebuilt is None or not rebuilt.stale:
        log(f"runner-image: rebuilt; {rebuilt.describe() if rebuilt else state.image}")
        return None
    return useless_rebuild_refusal(rebuilt, exit_code, in_use)


def stale_runner_image_refusal(
    agent: str,
    log: Callable[[str], None] = print,
    check: Callable[[str], RunnerImageState | None] = inspect_runner_image,
    probe: Callable[[], bool] = registry_reachable,
    rebuild: Callable[[], int] = rebuild_runner_images,
    lock_path: Path = harness_lock.RUNNER_IMAGE_LOCK,
    wait_seconds: float = REBUILD_WAIT_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    in_use: Callable[[], list[str]] = other_flows,
) -> str | None:
    image = runner_image(agent)
    with timed(log, f"label check of {image}", clock):
        state = check(image)
    if state is None:
        log(f"runner-image: {image} or the host engine checkout cannot be inspected; the engine pre-flight decides")
        return None
    if not state.stale:
        log(f"runner-image: {state.describe()}; build inputs match")
        return None
    log(f"runner-image: stale, {state.describe()}; build inputs differ")
    waited = []

    def note_wait() -> None:
        waited.append(True)
        log(f"runner-image: another rebuild holds {lock_path}; waiting up to {wait_seconds:.0f} s")

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    started = clock()
    try:
        with harness_lock.exclusive_file_lock(lock_path, wait_seconds, on_wait=note_wait):
            log(f"runner-image: rebuild lock taken after {clock() - started:.1f} s")
            return _refresh(state, bool(waited), log, check, probe, rebuild, clock, in_use)
    except harness_lock.HarnessLockTimeout:
        return stale_image_refusal(state, f"another rebuild held {lock_path} for over {wait_seconds:.0f} s")
