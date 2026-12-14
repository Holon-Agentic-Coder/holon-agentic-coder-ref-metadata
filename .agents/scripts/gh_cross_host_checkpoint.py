#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import socket
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import timestamps
from flow_worktree import clean_slug
from harness_shell import Runner, gh, utc_stamp

MARKER_PREFIX = "<!-- HOLON_CHECKPOINT "
MARKER_RE = re.compile(r"<!--\s*HOLON_CHECKPOINT\s+(\{.*?\})\s*-->", re.DOTALL)
STAGE_ORDER = ("intent", "plan", "execute", "review", "calibrate")


@dataclass(frozen=True)
class CrossHostCheckpoint:
    slug: str
    current_stage: str
    completed_stages: tuple[str, ...] = ()
    repo: str = ""
    intent_branch: str = ""
    plan_branch: str = ""
    exec_branch: str = ""
    head_sha: str = ""
    base_sha: str = ""
    host: str = ""
    lease_until: str = ""
    halt_reason: str = ""
    issue_number: int | None = None
    pr_number: int | None = None
    updated_at: str = ""
    schema_version: int = 1


def _opt_int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _s(*sources: object) -> str:
    return next((str(s) for s in sources if s not in (None, "")), "")


def _cp_from_dict(raw: Mapping[str, Any], stage: str, host: str, updated_at: str) -> CrossHostCheckpoint:
    completed = tuple(str(s) for s in (raw.get("completed_stages") or []) if isinstance(s, str))
    return CrossHostCheckpoint(
        slug=_s(raw.get("intent_slug"), raw.get("slug")),
        current_stage=stage,
        completed_stages=completed,
        repo=_s(raw.get("repo")),
        intent_branch=_s(raw.get("intent_branch")),
        plan_branch=_s(raw.get("plan_branch")),
        exec_branch=_s(raw.get("exec_branch")),
        head_sha=_s(raw.get("head_sha")),
        base_sha=_s(raw.get("base_sha")),
        host=host,
        lease_until=_s(raw.get("lease_until")),
        halt_reason=_s(raw.get("halt_reason"), raw.get("error")),
        issue_number=_opt_int(raw.get("issue_number")),
        pr_number=_opt_int(raw.get("pr_number")),
        updated_at=updated_at,
        schema_version=_opt_int(raw.get("schema_version")) or 1,
    )


def from_local_checkpoint(
    data: Mapping[str, Any],
    *,
    host: str = "",
    lease_until: str = "",
    repo: str = "",
    issue_number: int | None = None,
    pr_number: int | None = None,
) -> CrossHostCheckpoint:
    ctx = data["context"] if isinstance(data.get("context"), Mapping) else {}
    adm = data["admission"] if isinstance(data.get("admission"), Mapping) else {}
    merged: dict[str, Any] = {**data, **ctx}
    for k, v in (
        ("repo", repo),
        ("lease_until", lease_until),
        ("issue_number", issue_number),
        ("pr_number", pr_number),
    ):
        if v not in ("", None):
            merged[k] = v
    if not merged.get("base_sha") and adm.get("base_sha"):
        merged["base_sha"] = adm["base_sha"]
    completed = [str(s) for s in (data.get("completed_stages") or []) if isinstance(s, str)]
    stage = _s(data.get("current_stage"), next((s for s in STAGE_ORDER if s not in completed), "intent"))
    return _cp_from_dict(
        merged, stage, host or _s(data.get("host"), socket.gethostname()), _s(data.get("updated_at"), utc_stamp())
    )


def format_checkpoint_marker(checkpoint: CrossHostCheckpoint) -> str:
    payload = {k: v for k, v in asdict(checkpoint).items() if v not in ("", None)}
    payload["completed_stages"] = list(checkpoint.completed_stages)
    return f"{MARKER_PREFIX}{json.dumps(payload, separators=(',', ':'), sort_keys=True)} -->"


def format_checkpoint_comment(cp: CrossHostCheckpoint) -> str:
    lines = [
        format_checkpoint_marker(cp),
        f"Holon cross-host checkpoint for `{cp.slug}`: stage `{cp.current_stage}`",
        f"- Host: `{cp.host or 'unassigned'}` (lease until `{cp.lease_until or 'none'}`)",
        f"- Refs: intent=`{cp.intent_branch or '-'}` plan=`{cp.plan_branch or '-'}` exec=`{cp.exec_branch or '-'}`",
        f"- Head: `{cp.head_sha or '-'}` (base `{cp.base_sha or '-'}`)",
    ]
    return "\n".join(lines + ([f"- Halt reason: {cp.halt_reason}"] if cp.halt_reason else [])) + "\n"


def parse_checkpoint_marker(text: str) -> CrossHostCheckpoint | None:
    if not (matches := MARKER_RE.findall(text)):
        return None
    try:
        raw = json.loads(matches[-1])
    except ValueError:
        return None
    if not isinstance(raw, dict) or not raw.get("slug") or not raw.get("current_stage"):
        return None
    return _cp_from_dict(raw, str(raw["current_stage"]), _s(raw.get("host")), _s(raw.get("updated_at")))


def latest_checkpoint_from_comments(comments: Sequence[str | Mapping[str, Any]]) -> CrossHostCheckpoint | None:
    parsed: list[tuple[float, int, CrossHostCheckpoint]] = []
    for idx, entry in enumerate(comments):
        body = entry if isinstance(entry, str) else str(entry.get("body") or "")
        if cp := parse_checkpoint_marker(body):
            dt = timestamps.parse_strict(cp.updated_at) if cp.updated_at else None
            parsed.append((dt.timestamp() if dt is not None else 0.0, idx, cp))
    return max(parsed, key=lambda item: (item[0], item[1]))[2] if parsed else None


def reconstruct_local_checkpoint(
    remote: CrossHostCheckpoint,
    target_worktree: Path,
    *,
    intent_data: Mapping[str, Any] | None = None,
    agent: str = "antigravity-agent",
    model: str = "",
) -> dict[str, Any]:
    refs = {
        "intent_branch": remote.intent_branch,
        "plan_branch": remote.plan_branch,
        "exec_branch": remote.exec_branch,
        "head_sha": remote.head_sha,
    }
    context = {
        "schema_version": 1,
        "target_worktree": str(target_worktree.resolve()),
        "agent": agent,
        "model": model,
        "intent_data": dict(intent_data) if intent_data is not None else {"slug": remote.slug},
        **refs,
    }
    payload: dict[str, Any] = {
        "schema_version": 1,
        "intent_slug": remote.slug,
        "current_stage": remote.current_stage,
        "completed_stages": list(remote.completed_stages),
        "status": "interrupted",
        "base_sha": remote.base_sha,
        "halt_reason": remote.halt_reason,
        "resumed_from_host": remote.host,
        "updated_at": remote.updated_at or utc_stamp(),
        "context": context,
        **refs,
    }
    for k, v in (("issue_number", remote.issue_number), ("pr_number", remote.pr_number)):
        if v is not None:
            payload[k] = v
    return payload


def write_reconstructed_checkpoint(
    remote: CrossHostCheckpoint,
    target_worktree: Path,
    *,
    intent_data: Mapping[str, Any] | None = None,
    agent: str = "antigravity-agent",
    model: str = "",
) -> Path:
    dest = target_worktree / ".holon" / "flow" / f"checkpoint-{clean_slug(remote.slug)}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(
            reconstruct_local_checkpoint(remote, target_worktree, intent_data=intent_data, agent=agent, model=model),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    tmp.replace(dest)
    return dest


def resume_command(
    remote: CrossHostCheckpoint,
    intent_path: Path,
    target_worktree: Path,
    *,
    agent: str | None = None,
    model: str | None = None,
) -> list[str]:
    cmd = [
        "uv",
        "run",
        "python",
        ".agents/skills/holon_flow/scripts/run_holon_flow.py",
        str(intent_path),
        "--target-worktree",
        str(target_worktree),
        "--from-stage",
        remote.current_stage,
    ]
    for flag, val in (("--agent", agent), ("--model", model)):
        if val:
            cmd.extend([flag, val])
    return cmd


def publish_checkpoint_comment(
    repo: str, number: int, cp: CrossHostCheckpoint, *, kind: str = "pr", runner: Runner = subprocess.run
) -> str:
    return gh(
        "pr" if kind == "pr" else "issue",
        "comment",
        str(number),
        "--repo",
        repo,
        "--body",
        format_checkpoint_comment(cp),
        runner=runner,
    )


def fetch_latest_checkpoint(
    repo: str, number: int, *, kind: str = "pr", runner: Runner = subprocess.run
) -> CrossHostCheckpoint | None:
    raw = gh(
        "pr" if kind == "pr" else "issue", "view", str(number), "--repo", repo, "--json", "body,comments", runner=runner
    )
    data = json.loads(raw or "{}")
    entries: list[str | Mapping[str, Any]] = ([data["body"]] if isinstance(data.get("body"), str) else []) + (
        data["comments"] if isinstance(data.get("comments"), list) else []
    )
    return latest_checkpoint_from_comments(entries)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cross-host Holon checkpoints.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("encode", "decode", "reconstruct"):
        sp = sub.add_parser(name)
        sp.add_argument("--checkpoint" if name == "encode" else "--input", type=Path, required=True)
        for opt in ("--host", "--lease-until", "--repo") if name == "encode" else ():
            sp.add_argument(opt, default="")
        if name == "reconstruct":
            sp.add_argument("--worktree", type=Path, required=True)
            sp.add_argument("--intent", type=Path, default=None)
            sp.add_argument("--write", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "encode":
        raw = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        sys.stdout.write(
            format_checkpoint_comment(
                from_local_checkpoint(raw, host=args.host, lease_until=args.lease_until, repo=args.repo)
            )
        )
        return 0
    if (cp := parse_checkpoint_marker(args.input.read_text(encoding="utf-8"))) is None:
        print("no HOLON_CHECKPOINT marker found", file=sys.stderr)
        return 1
    if args.command == "decode":
        print(json.dumps(asdict(cp), indent=2))
        return 0
    intent_data = json.loads(args.intent.read_text(encoding="utf-8")) if args.intent else None
    print(
        write_reconstructed_checkpoint(cp, args.worktree, intent_data=intent_data)
        if args.write
        else json.dumps(reconstruct_local_checkpoint(cp, args.worktree, intent_data=intent_data), indent=2)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
