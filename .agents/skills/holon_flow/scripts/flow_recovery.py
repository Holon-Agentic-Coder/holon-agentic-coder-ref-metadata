from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import socket
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from flow_worktree import clean_slug
from harness_shell import git_stdout, utc_stamp

FLOW_RUN_LABEL = "holon.flow.run"
STAGE_ORDER = ("intent", "plan", "execute", "review", "calibrate")
LOCK_SLUG_INVALID = re.compile(r"[^A-Za-z0-9_-]+")
DEFAULT_STATE_DIR = Path(__file__).resolve().parents[4] / ".subagent"
STATE_DIR_ENV = "HOLON_FLOW_STATE_DIR"
DockerRunner = Any


def _effective_state_dir(state_dir: Path | None = None) -> Path:
    if state_dir is not None:
        return state_dir
    override = os.environ.get(STATE_DIR_ENV)
    return Path(override) if override else DEFAULT_STATE_DIR


def candidate_flow_worktree(target_worktree: Path, slug: str) -> Path:
    resolved = target_worktree.resolve()
    if resolved.name == "main":
        return resolved.parent / f"flow-{clean_slug(slug)}"
    return resolved


def checkpoint_file(worktree: Path, slug: str) -> Path:
    return worktree / ".holon" / "flow" / f"checkpoint-{clean_slug(slug)}.json"


def legacy_run_record_path(worktree: Path, slug: str) -> Path:
    return worktree / ".holon" / "flow" / f"run-{clean_slug(slug)}.json"


def run_record_path(worktree: Path, slug: str, state_dir: Path | None = None) -> Path:
    del worktree
    return _effective_state_dir(state_dir) / "runs" / f"run-{clean_slug(slug)}.json"


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _is_resumable_checkpoint_data(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("status") in {"completed", "superseded"} or data.get("superseded") or data.get("superseded_by"):
        return False
    if data.get("current_stage") == "completed":
        return False
    completed = data.get("completed_stages")
    if isinstance(completed, list) and ("calibrate" in completed or len(completed) >= len(STAGE_ORDER)):
        return False
    if data.get("status") in {"interrupted", "parked", "parked_quota", "parked_outage"}:
        return True
    admission = data.get("admission")
    if isinstance(admission, dict) and (
        admission.get("state") in {"blocked", "parked"} or admission.get("status") in {"blocked", "parked"}
    ):
        return True
    if data.get("current_stage") in STAGE_ORDER[1:]:
        return True
    return isinstance(completed, list) and len(completed) > 0


def resumable_checkpoint_for_launch(target_worktree: Path, slug: str) -> Path | None:
    path = checkpoint_file(candidate_flow_worktree(target_worktree, slug), slug)
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(path.read_text(encoding="utf-8"))
        if _is_resumable_checkpoint_data(data):
            return path
    return None


def interrupted_checkpoint_for_launch(target_worktree: Path, slug: str) -> Path | None:
    return resumable_checkpoint_for_launch(target_worktree, slug)


def _update_existing_checkpoint(path: Path, active_stage: str | None) -> Path | None:
    with contextlib.suppress(OSError, ValueError):
        existing = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            return None
        if existing.get("current_stage") == "completed":
            return None
        existing["status"] = "interrupted"
        existing["interrupted_at"] = utc_stamp()
        done = existing.get("completed_stages") or []
        if active_stage and active_stage not in done:
            existing["interrupted_stage"] = active_stage
        _atomic_write_json(path, existing)
        return path
    return None


def save_interrupted_checkpoint(
    worktree: Path,
    slug: str,
    intent_data: Mapping[str, Any],
    agent: str,
    model: str,
    completed_stages: list[str],
    active_stage: str | None,
) -> Path | None:
    path = checkpoint_file(worktree, slug)
    if path.is_file():
        return _update_existing_checkpoint(path, active_stage)
    if not completed_stages and not active_stage:
        return None
    done = [stage for stage in STAGE_ORDER if stage in completed_stages]
    current = (
        active_stage
        if active_stage in STAGE_ORDER and active_stage not in done
        else next((stage for stage in STAGE_ORDER if stage not in done), "intent")
    )
    payload = {
        "schema_version": 1,
        "intent_slug": slug,
        "current_stage": current,
        "completed_stages": done,
        "status": "interrupted",
        "interrupted_at": utc_stamp(),
        "interrupted_stage": active_stage,
        "context": {
            "intent_data": dict(intent_data),
            "target_worktree": str(worktree),
            "agent": agent,
            "model": model,
        },
    }
    _atomic_write_json(path, payload)
    return path


def is_pid_dead(pid: int) -> bool:
    if pid <= 1:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False


def _git_common_dir(worktree: Path) -> Path | None:
    if not worktree.is_dir() or not (worktree / ".git").exists():
        return None
    raw = (git_stdout(worktree, "rev-parse", "--git-common-dir") or "").strip()
    if not raw:
        return None
    common = Path(raw)
    return common if common.is_absolute() else (worktree / common).resolve()


def lock_holder_for_slug(worktree: Path, slug: str) -> dict[str, Any] | None:
    common = _git_common_dir(worktree)
    if common is None:
        return None
    lock_key = LOCK_SLUG_INVALID.sub("-", slug).strip("-") or "task"
    lock_path = common / f"holon-flow-run-{lock_key}.lock"
    if not lock_path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(lock_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    return None


def _read_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    return None


def _read_run_record(worktree: Path, slug: str, state_dir: Path | None = None) -> dict[str, Any] | None:
    for path in (
        run_record_path(worktree, slug, state_dir=state_dir),
        legacy_run_record_path(worktree, slug),
    ):
        data = _read_json_dict(path)
        if data is not None:
            return data
    return None


def record_active_run_id(worktree: Path, slug: str, child_pid: int, state_dir: Path | None = None) -> str | None:
    holder = lock_holder_for_slug(worktree, slug)
    if holder is None:
        return None
    run_id = str(holder.get("run_id") or "").strip()
    if not run_id:
        return None
    holder_pid = holder.get("pid")
    if isinstance(holder_pid, int) and holder_pid != child_pid and not is_pid_dead(holder_pid):
        return None
    _atomic_write_json(
        run_record_path(worktree, slug, state_dir=state_dir),
        {"pid": child_pid, "run_id": run_id, "slug": slug},
    )
    return run_id


def clear_run_record(worktree: Path, slug: str, state_dir: Path | None = None) -> None:
    with contextlib.suppress(OSError):
        run_record_path(worktree, slug, state_dir=state_dir).unlink()
    legacy = legacy_run_record_path(worktree, slug)
    if legacy.is_file():
        with contextlib.suppress(OSError):
            legacy.unlink()


def _holder_is_reapable(holder: Mapping[str, Any], target_pid: int | None) -> bool:
    pid = holder.get("pid")
    host = holder.get("host")
    if not isinstance(pid, int):
        return False
    if target_pid is not None and pid == target_pid:
        return True
    if host is not None and host != socket.gethostname():
        return False
    return is_pid_dead(pid)


def dead_run_ids(worktree: Path, slug: str, target_pid: int | None = None, state_dir: Path | None = None) -> list[str]:
    found: list[str] = []
    entries = (
        _read_json_dict(run_record_path(worktree, slug, state_dir=state_dir)),
        _read_json_dict(legacy_run_record_path(worktree, slug)),
        lock_holder_for_slug(worktree, slug),
    )
    for entry in entries:
        if entry is None:
            continue
        run_id = str(entry.get("run_id") or "").strip()
        if run_id and run_id not in found and _holder_is_reapable(entry, target_pid):
            found.append(run_id)
    return found


def _default_docker(args: list[str]) -> subprocess.CompletedProcess[str] | None:
    if not shutil.which("docker"):
        return None
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=60, check=False)
    return None


def reap_orphaned_containers(
    worktree: Path,
    slug: str,
    docker_run: DockerRunner | None = None,
    target_pid: int | None = None,
    state_dir: Path | None = None,
) -> list[str]:
    run_ids = dead_run_ids(worktree, slug, target_pid=target_pid, state_dir=state_dir)
    if not run_ids:
        return []
    docker = docker_run or _default_docker
    reaped: list[str] = []
    for run_id in run_ids:
        listed = docker(["ps", "-aq", "--filter", f"label={FLOW_RUN_LABEL}={run_id}"])
        if listed is None or listed.returncode != 0:
            continue
        ids = [cid for cid in listed.stdout.split() if cid.strip()]
        if not ids:
            continue
        docker(["stop", "--time", "5", *ids])
        docker(["rm", "-f", *ids])
        reaped.extend(ids)
    clear_run_record(worktree, slug, state_dir=state_dir)
    return reaped
