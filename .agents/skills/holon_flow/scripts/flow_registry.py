from __future__ import annotations

import contextlib
import json
import os
import re
import socket
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import flow_recovery
import issue_ref
from harness_shell import utc_stamp
from slot_keeper_queue import configured_cap

FLOWS_SUBDIR = "flows"
RELEASED_SLOTS_SUBDIR = "released_slots"
TIMING_MEASURE_RE = re.compile(
    r"\b(?:timing\s+measurement|measure\s+(?:wall[- ]clock|runtime|elapsed|latency|execution\s+time)"
    r"|wall[- ]clock\s+benchmark|suite\s+timing)\b",
    re.IGNORECASE,
)


class FlowClaimError(RuntimeError):
    pass


def registry_dir(state_dir: Path) -> Path:
    return state_dir / FLOWS_SUBDIR


def claim_file_path(state_dir: Path, slug: str) -> Path:
    return registry_dir(state_dir) / f"{slug}.json"


RUNTIME_ENV_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("antigravity", ("ANTIGRAVITY_CONVERSATION_ID", "ANTIGRAVITY_CLI", "AGY_SESSION_ID", "ANTIGRAVITY_AGENT")),
    ("claude-code", ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_SESSION_ID")),
    ("codex", ("CODEX_THREAD_ID", "CODEX_SESSION_ID")),
    ("pi", ("PI_CODING_AGENT_DIR", "PI_PROVIDER", "PI_MODEL", "PI_SESSION_ID", "PI_CODING_AGENT_SESSION_DIR")),
    ("slot-keeper", ("HOLON_SLOT_KEEPER",)),
)


def detect_runtime(environ: Mapping[str, str] | None = None) -> str:
    env = os.environ if environ is None else environ
    if explicit := env.get("HOLON_RUNTIME", "").strip():
        return explicit
    return next((runtime for runtime, keys in RUNTIME_ENV_MARKERS if any(env.get(key) for key in keys)), "cli")


def detect_session(environ: Mapping[str, str] | None = None) -> str:
    env = os.environ if environ is None else environ
    for key in (
        "HOLON_SESSION_ID",
        "ANTIGRAVITY_CONVERSATION_ID",
        "CLAUDE_SESSION_ID",
        "PI_SESSION_ID",
        "CODEX_SESSION_ID",
        "CODEX_THREAD_ID",
        "TERM_SESSION_ID",
    ):
        if value := env.get(key, "").strip():
            return value
    return f"ppid:{os.getppid()}"


def extract_issue(issue: str | None, intent_path: Path | str | None) -> str | None:
    if issue:
        return str(issue).strip()
    if intent_path is None:
        return None
    return issue_ref.issue_ref_from_intent_name(Path(intent_path).name)


def is_timing_measurement_intent(intent_data: Mapping[str, Any], *, exclusive_flag: bool = False) -> bool:
    if exclusive_flag or bool(intent_data.get("exclusive_host_slot")) or bool(intent_data.get("timing_measurement")):
        return True
    chunks: list[str] = [str(intent_data.get("goal") or "")]
    criteria = intent_data.get("acceptance_criteria")
    if isinstance(criteria, list):
        chunks.extend(str(item) for item in criteria)
    elif isinstance(criteria, str):
        chunks.append(criteria)
    return bool(TIMING_MEASURE_RE.search("\n".join(chunks)))


def _read_claim(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _claim_is_live(
    claim: Mapping[str, Any] | None,
    *,
    is_dead: Callable[[int], bool] | None = None,
    hostname: str | None = None,
) -> bool:
    if not claim:
        return False
    pid = claim.get("pid")
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 1:
        return False
    host = claim.get("host")
    current_host = hostname or socket.gethostname()
    if isinstance(host, str) and host and host != current_host:
        return True
    dead_check = is_dead or flow_recovery.is_pid_dead
    return not dead_check(pid)


def _format_claim(claim: Mapping[str, Any]) -> str:
    return (
        f"slug={claim.get('slug')} pid={claim.get('pid')} session={claim.get('session')} "
        f"runtime={claim.get('runtime')} issue={claim.get('issue')} worktree={claim.get('worktree')} "
        f"log={claim.get('log_path')}"
    )


def _write_exclusive(path: Path, payload: Mapping[str, Any]) -> None:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, indent=2) + "\n")
    except BaseException:
        with contextlib.suppress(OSError):
            path.unlink()
        raise


def _atomic_replace(path: Path, payload: Mapping[str, Any]) -> None:
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def claim_flow(
    state_dir: Path,
    slug: str,
    *,
    pid: int | None = None,
    issue: str | None = None,
    worktree: Path | str | None = None,
    intent_path: Path | str | None = None,
    log_path: Path | str | None = None,
    phase: str = "running",
    timing_exclusive: bool = False,
    environ: Mapping[str, str] | None = None,
    is_dead: Callable[[int], bool] | None = None,
) -> Path:
    reg_dir = registry_dir(state_dir)
    reg_dir.mkdir(parents=True, exist_ok=True)
    path = claim_file_path(state_dir, slug)
    owner_pid = os.getpid() if pid is None else pid
    now_stamp = utc_stamp()
    host = socket.gethostname()
    payload: dict[str, Any] = {
        "slug": slug,
        "issue": extract_issue(issue, intent_path),
        "session": detect_session(environ),
        "runtime": detect_runtime(environ),
        "pid": owner_pid,
        "host": host,
        "worktree": str(worktree) if worktree is not None else None,
        "intent_path": str(intent_path) if intent_path is not None else None,
        "log_path": str(log_path) if log_path is not None else None,
        "phase": phase,
        "timing_exclusive": timing_exclusive,
        "claimed_at": now_stamp,
        "updated_at": now_stamp,
    }
    for _ in range(3):
        try:
            _write_exclusive(path, payload)
            with contextlib.suppress(OSError):
                released_slot_path(state_dir, slug).unlink()
            return path
        except FileExistsError:
            existing = _read_claim(path)
            if existing and existing.get("pid") == owner_pid and existing.get("host") in (None, host):
                payload["claimed_at"] = existing.get("claimed_at") or now_stamp
                _atomic_replace(path, payload)
                with contextlib.suppress(OSError):
                    released_slot_path(state_dir, slug).unlink()
                return path
            if _claim_is_live(existing, is_dead=is_dead, hostname=host):
                assert existing is not None
                raise FlowClaimError(f"Flow '{slug}' is already claimed ({_format_claim(existing)}).") from None
            with contextlib.suppress(OSError):
                path.unlink()
    raise FlowClaimError(f"Could not acquire flow claim for '{slug}' after dead-claim takeover.")


def update_flow_claim_phase(state_dir: Path, slug: str, phase: str, *, pid: int | None = None) -> None:
    path = claim_file_path(state_dir, slug)
    existing = _read_claim(path)
    if existing is None:
        return
    owner_pid = os.getpid() if pid is None else pid
    if existing.get("pid") != owner_pid:
        return
    existing["phase"] = phase
    existing["updated_at"] = utc_stamp()
    _atomic_replace(path, existing)


def _unlink_owned_record(path: Path, *, pid: int | None = None) -> bool:
    existing = _read_claim(path)
    owner_pid = os.getpid() if pid is None else pid
    if existing is not None and existing.get("pid") not in (None, owner_pid):
        return False
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False


def release_flow_claim(state_dir: Path, slug: str, *, pid: int | None = None) -> bool:
    return _unlink_owned_record(claim_file_path(state_dir, slug), pid=pid)


def _live_records(directory: Path, *, is_dead: Callable[[int], bool] | None = None) -> list[dict[str, Any]]:
    if not directory.is_dir():
        return []
    host = socket.gethostname()
    live = [
        rec
        for path in sorted(directory.glob("*.json"))
        if (rec := _read_claim(path)) is not None and _claim_is_live(rec, is_dead=is_dead, hostname=host)
    ]
    live.sort(key=lambda item: (str(item.get("claimed_at") or ""), str(item.get("slug") or "")))
    return live


def list_live_claims(
    state_dir: Path,
    *,
    is_dead: Callable[[int], bool] | None = None,
) -> list[dict[str, Any]]:
    return _live_records(registry_dir(state_dir), is_dead=is_dead)


def waiting_claim_slugs(state_dir: Path, *, is_dead: Callable[[int], bool] | None = None) -> set[str]:
    return {
        str(claim["slug"])
        for claim in list_live_claims(state_dir, is_dead=is_dead)
        if claim.get("phase") == "waiting" and claim.get("slug")
    }


def registry_admission_refusal(
    state_dir: Path,
    slug: str,
    *,
    cap: int | None = None,
    timing_exclusive: bool = False,
    current_pid: int | None = None,
    is_dead: Callable[[int], bool] | None = None,
) -> str | None:
    my_pid = os.getpid() if current_pid is None else current_pid
    others = [
        claim
        for claim in list_live_claims(state_dir, is_dead=is_dead)
        if claim.get("slug") != slug and claim.get("pid") != my_pid
    ]
    running = [claim for claim in others if claim.get("phase") != "waiting"]
    for holder in running:
        if holder.get("timing_exclusive"):
            return (
                f"Refusing launch '{slug}': exclusive timing flow '{holder.get('slug')}' "
                f"(pid={holder.get('pid')}, session={holder.get('session')}, runtime={holder.get('runtime')}) "
                "holds the host slot."
            )
    if timing_exclusive and running:
        summary = ", ".join(f"{item.get('slug')} (pid={item.get('pid')}, {item.get('runtime')})" for item in running)
        return (
            f"Refusing timing-measurement launch '{slug}': exclusive host slot requires no other live engine "
            f"(blocked by {len(running)}: {summary})."
        )
    cap = configured_cap(cap)
    if len(running) >= cap:
        summary = ", ".join(
            f"{item.get('slug')} (pid={item.get('pid')}, session={item.get('session')}, {item.get('runtime')})"
            for item in running
        )
        return f"Refusing launch: {len(running)}/{cap} live engines in registry: {summary}."
    return None


def released_slot_path(state_dir: Path, slug: str) -> Path:
    return state_dir / RELEASED_SLOTS_SUBDIR / f"{slug}.json"


def mark_slot_released(
    state_dir: Path, slug: str, *, pid: int | None = None, intent_path: Path | str | None = None
) -> Path:
    path = released_slot_path(state_dir, slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "slug": slug,
        "pid": os.getpid() if pid is None else pid,
        "host": socket.gethostname(),
        "intent_path": str(intent_path) if intent_path is not None else None,
        "released_at": utc_stamp(),
    }
    _atomic_replace(path, payload)
    return path


def clear_released_slot(state_dir: Path, slug: str, *, pid: int | None = None) -> bool:
    return _unlink_owned_record(released_slot_path(state_dir, slug), pid=pid)


def filter_active_flow_keys(
    state_dir: Path,
    live_keys: set[str],
    *,
    exclude_waiting: bool = False,
    exclude_released: bool = True,
    is_dead: Callable[[int], bool] | None = None,
) -> set[str]:
    records: list[dict[str, Any]] = []
    if exclude_waiting:
        records.extend(c for c in list_live_claims(state_dir, is_dead=is_dead) if c.get("phase") == "waiting")
    if exclude_released:
        records.extend(_live_records(state_dir / RELEASED_SLOTS_SUBDIR, is_dead=is_dead))
    if not records:
        return live_keys
    intents = {str(r["intent_path"]) for r in records if r.get("intent_path")}
    slugs = {str(r["slug"]) for r in records if r.get("slug")}
    return {
        k
        for k in live_keys
        if k not in intents and not any(k.endswith((f"checkpoint-{s}.json", f"/{s}.json")) for s in slugs)
    }
