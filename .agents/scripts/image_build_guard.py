#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
SOURCE_COMMIT_LABEL = "org.holon.source-commit"
DEFAULT_STATE_PATH = Path.home() / ".holon" / "state" / "install-image-builds.json"

HOLON_IMAGES: tuple[str, ...] = (
    "holon/base:latest",
    "holon/agent-claude:latest",
    "holon/agent-codex:latest",
    "holon/agent-opencode:latest",
    "holon/agent-pi:latest",
    "holon/agent-antigravity:latest",
    "holon/orchestrator:latest",
)
HOLON_IMAGE_INPUTS: tuple[str, ...] = (
    "apps/sandbox-executor/src",
    "apps/sandbox-executor/entrypoint",
    "apps/sandbox-executor/Dockerfile",
    "apps/sandbox-executor/docker-bake.hcl",
    "apps/sandbox-executor/build_all_images.sh",
    "apps/sandbox-executor/pyproject.toml",
    "apps/sandbox-executor/uv.lock",
    "uv.lock",
)

COHERENCE_IMAGES: tuple[str, ...] = ("holon-coherence:latest",)
COHERENCE_IMAGE_INPUTS: tuple[str, ...] = (
    "src",
    "Dockerfile",
    "docker-bake.hcl",
    "build_image.sh",
    "pyproject.toml",
    "uv.lock",
    ".dockerignore",
)

Runner = Callable[..., subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class ImageSpec:
    component: str
    images: tuple[str, ...]
    inputs: tuple[str, ...]


@dataclass(frozen=True)
class InspectedImage:
    id: str
    source_commit: str | None


@dataclass(frozen=True)
class BuildDecision:
    should_build: bool
    reason: str
    reused: bool
    target_commit: str | None
    built_commit: str | None
    changed_inputs: tuple[str, ...] = ()


HOLON_SPEC = ImageSpec("holon", HOLON_IMAGES, HOLON_IMAGE_INPUTS)
COHERENCE_SPEC = ImageSpec("coherence", COHERENCE_IMAGES, COHERENCE_IMAGE_INPUTS)


def _sha(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped if FULL_SHA.match(stripped) else None


def _run_quiet(run: Runner, cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str] | None:
    try:
        return run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError:
        return None


def inspect_images(images: Sequence[str], run: Runner = subprocess.run) -> dict[str, InspectedImage] | None:
    inspected: dict[str, InspectedImage] = {}
    for image in images:
        res = _run_quiet(
            run,
            ["docker", "image", "inspect", "--format", '{"id":{{json .Id}},"labels":{{json .Config.Labels}}}', image],
        )
        if res is None or res.returncode != 0:
            return None
        try:
            payload = json.loads(res.stdout or "")
        except json.JSONDecodeError:
            return None
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), str):
            return None
        raw_labels = payload.get("labels")
        labels: dict[str, object] = raw_labels if isinstance(raw_labels, dict) else {}
        inspected[image] = InspectedImage(id=payload["id"], source_commit=_sha(labels.get(SOURCE_COMMIT_LABEL)))
    return inspected


def read_state(state_path: Path = DEFAULT_STATE_PATH) -> dict[str, dict[str, object]]:
    if not state_path.is_file():
        return {}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_state(state: dict[str, dict[str, object]], state_path: Path = DEFAULT_STATE_PATH) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = state_path.with_name(f".{state_path.name}.{os.getpid()}.tmp")
    tmp_path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp_path.replace(state_path)


def record_built_images(
    spec: ImageSpec,
    commit: str | None,
    run: Runner = subprocess.run,
    state_path: Path = DEFAULT_STATE_PATH,
) -> None:
    target = _sha(commit)
    if target is None:
        return
    inspected = inspect_images(spec.images, run=run)
    if inspected is None:
        return
    state = read_state(state_path)
    state[spec.component] = {
        "commit": target,
        "image_ids": {name: item.id for name, item in inspected.items()},
    }
    write_state(state, state_path)


def _built_commit_for(
    spec: ImageSpec,
    inspected: dict[str, InspectedImage],
    state_path: Path,
) -> str | None:
    non_null = [item.source_commit for item in inspected.values() if item.source_commit is not None]
    if non_null and len(non_null) == len(inspected) and len(set(non_null)) == 1:
        return non_null[0]
    entry = read_state(state_path).get(spec.component)
    if not isinstance(entry, dict):
        return None
    commit = _sha(entry.get("commit"))
    recorded_ids = entry.get("image_ids")
    if commit is None or not isinstance(recorded_ids, dict):
        return None
    current_ids = {name: item.id for name, item in inspected.items()}
    return commit if recorded_ids == current_ids else None


def resolve_target_commit(repo_path: Path, run: Runner = subprocess.run) -> str | None:
    for ref in ("origin/main", "HEAD"):
        res = _run_quiet(run, ["git", "rev-parse", "--verify", ref], cwd=repo_path)
        if res is not None and res.returncode == 0:
            sha = _sha(res.stdout)
            if sha is not None:
                return sha
    return None


def matches_image_input(rel_path: str, inputs: Sequence[str]) -> bool:
    normalized = rel_path.strip().lstrip("./")
    for prefix in inputs:
        clean = prefix.rstrip("/")
        if normalized == clean or normalized.startswith(f"{clean}/"):
            return True
    return False


def changed_image_inputs(
    repo_path: Path,
    built_commit: str,
    target_commit: str,
    inputs: Sequence[str],
    run: Runner = subprocess.run,
) -> tuple[str, ...] | None:
    exists = _run_quiet(run, ["git", "cat-file", "-e", f"{built_commit}^{{commit}}"], cwd=repo_path)
    if exists is None or exists.returncode != 0:
        return None
    diff = _run_quiet(
        run,
        ["git", "diff", "--name-only", "--no-renames", built_commit, target_commit],
        cwd=repo_path,
    )
    if diff is None or diff.returncode != 0:
        return None
    return tuple(line for line in diff.stdout.splitlines() if line.strip() and matches_image_input(line, inputs))


def decide_image_build(
    repo_path: Path,
    spec: ImageSpec,
    *,
    force: bool = False,
    no_cache: bool = False,
    run: Runner = subprocess.run,
    state_path: Path = DEFAULT_STATE_PATH,
) -> BuildDecision:
    target_commit = resolve_target_commit(repo_path, run=run)
    inspected = inspect_images(spec.images, run=run)
    built_commit = _built_commit_for(spec, inspected, state_path) if inspected is not None else None
    if force or no_cache:
        reason = "--force requested" if force else "--no-cache requested"
        return BuildDecision(True, reason, False, target_commit, built_commit)
    if target_commit is None:
        return BuildDecision(True, "origin/main commit unavailable", False, None, built_commit)
    if inspected is None:
        return BuildDecision(True, "one or more local images are missing", False, target_commit, None)
    if built_commit is None:
        return BuildDecision(True, "local image source commit is unknown or inconsistent", False, target_commit, None)
    if built_commit == target_commit:
        return BuildDecision(
            False,
            f"reused existing build already at {target_commit[:12]} (matches origin/main)",
            True,
            target_commit,
            built_commit,
        )
    touched = changed_image_inputs(repo_path, built_commit, target_commit, spec.inputs, run=run)
    if touched is None:
        return BuildDecision(
            True,
            f"unable to inspect diff {built_commit[:12]}..{target_commit[:12]}",
            False,
            target_commit,
            built_commit,
        )
    if not touched:
        return BuildDecision(
            False,
            f"no image inputs changed in {built_commit[:12]}..{target_commit[:12]}",
            False,
            target_commit,
            built_commit,
        )
    preview = ", ".join(touched[:5]) + ("..." if len(touched) > 5 else "")
    return BuildDecision(
        True,
        f"changed image input(s) in {built_commit[:12]}..{target_commit[:12]}: {preview}",
        False,
        target_commit,
        built_commit,
        touched,
    )
