from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import IO, Any

import flow_recovery
import flow_registry
from flow_worktree import clean_slug

DEFAULT_STATE_DIR = Path(__file__).resolve().parents[4] / ".subagent"
STATE_DIR_ENV = "HOLON_FLOW_STATE_DIR"
DockerRunner = Callable[[list[str]], subprocess.CompletedProcess[str] | None]


def effective_state_dir() -> Path:
    override = os.environ.get(STATE_DIR_ENV)
    return Path(override) if override else DEFAULT_STATE_DIR


def _default_docker(args: list[str]) -> subprocess.CompletedProcess[str] | None:
    if not shutil.which("docker"):
        return None
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=30, check=False)
    return None


def _pid_alive_on_host(pid: object, host: object, is_dead: Callable[[int], bool]) -> bool:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 1:
        return False
    if isinstance(host, str) and host and host != socket.gethostname():
        return True
    return not is_dead(pid)


def _live_run_containers(run_id: str, docker_run: DockerRunner | None = None) -> list[str]:
    runner = docker_run or _default_docker
    listed = runner(["ps", "-q", "--filter", f"label={flow_recovery.FLOW_RUN_LABEL}={run_id}"])
    if listed is None or listed.returncode != 0:
        return []
    return [cid.strip() for cid in listed.stdout.splitlines() if cid.strip()]


def _live_claim_refusal(state_dir: Path | None, slug: str, my_pid: int, is_dead: Callable[[int], bool]) -> str | None:
    if state_dir is None:
        return None
    claim = _read_json_dict(flow_registry.claim_file_path(state_dir, slug))
    if claim is None or claim.get("pid") == my_pid:
        return None
    if not _pid_alive_on_host(claim.get("pid"), claim.get("host"), is_dead):
        return None
    return (
        f"Flow '{slug}' is already running (pid={claim.get('pid')}, "
        f"session={claim.get('session')}, runtime={claim.get('runtime')})."
    )


def _live_lock_refusal(
    target_worktree: Path,
    slug: str,
    my_pid: int,
    docker_run: DockerRunner | None,
    is_dead: Callable[[int], bool],
) -> str | None:
    flow_wt = flow_recovery.candidate_flow_worktree(target_worktree, slug)
    holder = flow_recovery.lock_holder_for_slug(flow_wt, slug)
    if holder is None and flow_wt != target_worktree.resolve():
        holder = flow_recovery.lock_holder_for_slug(target_worktree, slug)
    if holder is None:
        return None
    holder_pid = holder.get("pid")
    if holder_pid == my_pid or not _pid_alive_on_host(holder_pid, holder.get("host"), is_dead):
        return None
    run_id = str(holder.get("run_id") or "").strip()
    cids = _live_run_containers(run_id, docker_run) if run_id else []
    extra = f", containers={','.join(cids)}" if cids else ""
    return f"Flow '{slug}' is already running under engine lock (pid={holder_pid}, run_id={run_id}{extra})."


def active_runner_refusal(
    target_worktree: Path,
    slug: str,
    state_dir: Path | None = None,
    *,
    current_pid: int | None = None,
    docker_run: DockerRunner | None = None,
    is_dead: Callable[[int], bool] | None = None,
) -> str | None:
    dead_check = is_dead or flow_recovery.is_pid_dead
    my_pid = os.getpid() if current_pid is None else current_pid
    return _live_claim_refusal(state_dir, slug, my_pid, dead_check) or _live_lock_refusal(
        target_worktree, slug, my_pid, docker_run, dead_check
    )


def _read_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    return None


def _resolve_entry_log_path(
    slug: str, claim_map: Mapping[str, Any], state_map: Mapping[str, Any], root: Path | None
) -> object:
    log_path = claim_map.get("log_path") or state_map.get("log_path")
    if log_path or root is None:
        return log_path
    candidate = root / "todo" / f"flow-{clean_slug(slug)}.log"
    return str(candidate) if candidate.is_file() else None


def _entry_liveness(
    claim_map: Mapping[str, Any], state_map: Mapping[str, Any], is_dead: Callable[[int], bool]
) -> tuple[bool, object, str]:
    claim_pid = claim_map.get("pid")
    claim_alive = bool(claim_map and _pid_alive_on_host(claim_pid, claim_map.get("host"), is_dead))
    state_pid = state_map.get("pid")
    state_running = state_map.get("status") == "running" and state_map.get("exit_code") is None
    state_alive = bool(state_running and _pid_alive_on_host(state_pid, None, is_dead))
    alive = claim_alive or state_alive
    pid = claim_pid if claim_alive else (state_pid if state_map else claim_pid)
    status = "running" if alive else str(state_map.get("status") or "stopped")
    if alive and claim_map.get("phase") == "waiting":
        status = "waiting"
    return alive, pid, status


def _flow_entry_from_sources(
    slug: str,
    claim: Mapping[str, Any] | None,
    state: Mapping[str, Any] | None,
    root: Path | None,
    is_dead: Callable[[int], bool],
) -> dict[str, Any]:
    claim_map = claim or {}
    state_map = state or {}
    alive, pid, status = _entry_liveness(claim_map, state_map, is_dead)
    return {
        "slug": slug,
        "status": status,
        "alive": alive,
        "pid": pid,
        "phase": claim_map.get("phase"),
        "runtime": claim_map.get("runtime"),
        "session": claim_map.get("session"),
        "bean": claim_map.get("bean"),
        "stage": state_map.get("current_stage") or state_map.get("stage_reached"),
        "pr_number": state_map.get("pr_number"),
        "worktree": claim_map.get("worktree") or state_map.get("worktree"),
        "log_path": _resolve_entry_log_path(slug, claim_map, state_map, root),
    }


def list_supervised_flows(
    state_dir: Path,
    *,
    root: Path | None = None,
    is_dead: Callable[[int], bool] | None = None,
) -> list[dict[str, Any]]:
    dead_check = is_dead or flow_recovery.is_pid_dead
    claims: dict[str, dict[str, Any]] = {}
    reg_dir = flow_registry.registry_dir(state_dir)
    if reg_dir.is_dir():
        for path in sorted(reg_dir.glob("*.json")):
            data = _read_json_dict(path)
            if data is not None:
                slug = str(data.get("slug") or path.stem)
                claims[slug] = data
    states: dict[str, dict[str, Any]] = {}
    if state_dir.is_dir():
        for path in sorted(state_dir.glob("flow_*_state.json")):
            data = _read_json_dict(path)
            if data is not None:
                slug = str(data.get("slug") or path.name.removeprefix("flow_").removesuffix("_state.json"))
                states[slug] = data
    all_slugs = sorted(set(claims) | set(states))
    entries = [
        _flow_entry_from_sources(slug, claims.get(slug), states.get(slug), root, dead_check) for slug in all_slugs
    ]
    entries.sort(key=lambda item: (not bool(item["alive"]), str(item["slug"])))
    return entries


def _find_flow_entry(
    state_dir: Path,
    slug: str,
    *,
    root: Path | None = None,
    is_dead: Callable[[int], bool] | None = None,
) -> dict[str, Any] | None:
    for entry in list_supervised_flows(state_dir, root=root, is_dead=is_dead):
        if entry["slug"] == slug:
            return entry
    return None


def _resolve_log_path(
    state_dir: Path, slug: str, root: Path | None, entry: Mapping[str, Any] | None
) -> Path | None:
    if entry and entry.get("log_path"):
        return Path(str(entry["log_path"]))
    base = root or state_dir.parent
    candidate = base / "todo" / f"flow-{clean_slug(slug)}.log"
    return candidate if candidate.is_file() else None


def _follow_log(
    handle: IO[str],
    pid: int,
    stream: IO[str],
    poll_seconds: float,
    sleep: Callable[[float], None],
    dead_check: Callable[[int], bool],
) -> None:
    with contextlib.suppress(KeyboardInterrupt):
        while not dead_check(pid):
            if chunk := handle.read():
                stream.write(chunk)
                stream.flush()
            sleep(poll_seconds)
        if tail := handle.read():
            stream.write(tail)
            stream.flush()


def attach_flow_log(
    state_dir: Path,
    slug: str,
    *,
    root: Path | None = None,
    follow: bool = True,
    tail_lines: int = 50,
    out: IO[str] | None = None,
    poll_seconds: float = 0.25,
    sleep: Callable[[float], None] = time.sleep,
    is_dead: Callable[[int], bool] | None = None,
) -> int:
    dead_check = is_dead or flow_recovery.is_pid_dead
    stream = sys.stdout if out is None else out
    entry = _find_flow_entry(state_dir, slug, root=root, is_dead=dead_check)
    log_path = _resolve_log_path(state_dir, slug, root, entry)
    if log_path is None or not log_path.is_file():
        print(f"No flow log found for '{slug}'.", file=sys.stderr)
        return 1
    with log_path.open("r", encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()
        shown = lines[-tail_lines:] if tail_lines > 0 else lines
        if shown:
            stream.write("".join(shown))
            stream.flush()
        pid = entry.get("pid") if entry and entry.get("alive") else None
        if follow and isinstance(pid, int):
            _follow_log(handle, pid, stream, poll_seconds, sleep, dead_check)
    return 0


def stop_supervised_flow(
    state_dir: Path,
    slug: str,
    *,
    wait_seconds: float = 15.0,
    poll_seconds: float = 0.1,
    kill_fn: Callable[[int, int], None] = os.kill,
    is_dead: Callable[[int], bool] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[bool, str]:
    dead_check = is_dead or flow_recovery.is_pid_dead
    entry = _find_flow_entry(state_dir, slug, is_dead=dead_check)
    pid = entry.get("pid") if entry and entry.get("alive") else None
    if not isinstance(pid, int) or isinstance(pid, bool) or dead_check(pid):
        return False, f"Flow '{slug}' has no live supervised process."
    try:
        kill_fn(pid, signal.SIGTERM)
    except ProcessLookupError:
        return False, f"Flow '{slug}' process {pid} already exited."
    except PermissionError as exc:
        return False, f"Could not signal flow '{slug}' (pid={pid}): {exc}"
    deadline = clock() + max(0.0, wait_seconds)
    while clock() < deadline:
        if dead_check(pid):
            return True, f"Stopped flow '{slug}' (pid={pid})."
        sleep(poll_seconds)
    if dead_check(pid):
        return True, f"Stopped flow '{slug}' (pid={pid})."
    return True, f"Sent SIGTERM to flow '{slug}' (pid={pid}); still shutting down."


def format_flow_list(entries: Sequence[Mapping[str, Any]]) -> str:
    if not entries:
        return "No supervised flows recorded."
    lines = []
    for item in entries:
        lines.append(
            f"{item['slug']}: status={item['status']} alive={item['alive']} pid={item['pid']} "
            f"stage={item['stage']} pr={item['pr_number']} runtime={item['runtime']} log={item['log_path']}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="List, attach to logs of, or stop supervised Holon flows.")
    parser.add_argument("--state-dir", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)
    list_p = sub.add_parser("list", help="List supervised flows.")
    list_p.add_argument("--json", action="store_true", dest="as_json")
    attach_p = sub.add_parser("attach", help="Attach to a supervised flow log.")
    attach_p.add_argument("slug")
    attach_p.add_argument("--no-follow", action="store_true")
    attach_p.add_argument("--lines", type=int, default=50)
    stop_p = sub.add_parser("stop", help="Ask a supervised flow to stop cleanly via SIGTERM.")
    stop_p.add_argument("slug")
    stop_p.add_argument("--wait", type=float, default=15.0)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state_dir = args.state_dir or effective_state_dir()
    if args.command == "list":
        entries = list_supervised_flows(state_dir, root=state_dir.parent)
        print(json.dumps(entries, indent=2) if args.as_json else format_flow_list(entries))
        return 0
    if args.command == "attach":
        return attach_flow_log(
            state_dir, args.slug, root=state_dir.parent, follow=not args.no_follow, tail_lines=args.lines
        )
    ok, msg = stop_supervised_flow(state_dir, args.slug, wait_seconds=args.wait)
    print(msg, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
