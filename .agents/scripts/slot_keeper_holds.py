from __future__ import annotations

import fnmatch
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from slot_keeper_queue import (
    CLOSED_BEAN_STATUSES,
    FLOW_SCRIPT_PATH,
    STAMP_FORMAT,
    TOUCH_SET_HEADING,
    Entry,
    Environment,
    Holder,
    OpenPrFiles,
    stamp,
)


def scope_of(intent_path: Path) -> list[str]:
    return list(json.loads(intent_path.read_text()).get("scope", []))


def slug_of(intent_path: Path) -> str:
    return str(json.loads(intent_path.read_text()).get("slug", intent_path.stem))


def _epoch_ts(epoch: Path) -> int:
    try:
        return int(epoch.name[2:].split("-", 1)[0])
    except ValueError:
        return -1


def current_epoch_dir(plans: Path, slug: str) -> Path | None:
    epochs = [d for d in plans.glob("I-*") if d.is_dir() and d.name.endswith(f"-{slug}")]
    return max(epochs, key=_epoch_ts, default=None)


def plan_touch_set(root: Path, slug: str) -> set[str]:
    files: set[str] = set()
    for plans in root.glob(f"apps/*/flow-{slug}/plans"):
        epoch = current_epoch_dir(plans, slug)
        if epoch is None:
            continue
        for plan in epoch.glob("P-*.md"):
            if plan.name.endswith("_calibration.md"):
                continue
            files |= touch_set_in_plan(plan.read_text())
    return files


def touch_set_in_plan(text: str) -> set[str]:
    section = text.split(TOUCH_SET_HEADING, 1)
    if len(section) < 2:
        return set()
    body = re.split(r"^## ", section[1], maxsplit=1, flags=re.MULTILINE)[0]
    return set(re.findall(r"^\s*[-*]\s+`([^`]+)`", body, flags=re.MULTILINE))


def flow_files(root: Path, intent_path: Path) -> set[str]:
    resolved = intent_path if intent_path.is_absolute() else root / intent_path
    if not resolved.exists():
        return set()
    return set(scope_of(resolved)) | plan_touch_set(root, slug_of(resolved))


def paths_overlap(first: str, second: str) -> bool:
    return first == second or fnmatch.fnmatch(first, second) or fnmatch.fnmatch(second, first)


def first_overlap(files: Iterable[str], holders: Iterable[Holder]) -> tuple[str, str] | None:
    for holder in holders:
        for held in sorted(holder.files):
            for mine in sorted(files):
                if paths_overlap(mine, held):
                    return mine, holder.label
    return None


def intent_failure(root: Path, entry: Entry) -> str | None:
    path = Path(entry.intent_path)
    resolved = path if path.is_absolute() else root / path
    if not resolved.exists():
        return "check:intent-missing"
    try:
        scope = scope_of(resolved)
    except (json.JSONDecodeError, OSError):
        return "check:intent-unreadable"
    if not scope:
        return "check:scope-empty"
    if any(item.endswith("/") for item in scope):
        return "check:scope-has-directory"
    if entry.kind == "resume" and not (entry.checkpoint and (root / entry.checkpoint).exists()):
        return "check:checkpoint-missing"
    return None


def open_blocker(root: Path, entry: Entry) -> str | None:
    for bean in entry.blocked_by:
        status = bean_status(root, bean)
        if status not in CLOSED_BEAN_STATUSES:
            return bean
    return None


def bean_status(root: Path, bean: str) -> str | None:
    for path in sorted((root / ".beans").glob(f"*-{bean}-*.md")):
        match = re.search(r"^status:\s*(\S+)", path.read_text(), flags=re.MULTILINE)
        if match:
            return match.group(1).strip("\"'")
    return None


def flow_argv(environment: Environment, entry: Entry) -> list[str]:
    argv = [
        "uv",
        "run",
        "python",
        FLOW_SCRIPT_PATH,
        entry.intent_path,
        "--target-worktree",
        entry.target_worktree,
        "--agent",
        environment.agent,
        "--model",
        environment.model,
        "--no-wait-on-overlap",
    ]
    if entry.kind == "resume":
        return [*argv, "--checkpoint", str(entry.checkpoint)]
    return [*argv, "--bean", entry.bean]


def flow_log_path(environment: Environment, entry: Entry) -> Path:
    intent = Path(entry.intent_path)
    resolved = intent if intent.is_absolute() else environment.root / intent
    slug = slug_of(resolved) if resolved.exists() else entry.bean
    return environment.root / "todo" / f"flow-{slug}.log"


def parked_holders(environment: Environment, entries: list[Entry], live_keys: set[str]) -> list[tuple[Entry, Holder]]:
    return [
        (entry, Holder(f"parked:{entry.bean}", frozenset(flow_files(environment.root, Path(entry.intent_path)))))
        for entry in entries
        if entry.kind == "resume" and entry.intent_path not in live_keys
    ]


def live_holders(environment: Environment, keys: set[str]) -> list[Holder]:
    return [
        Holder(f"live:{Path(key).stem}", frozenset(flow_files(environment.root, Path(key)))) for key in sorted(keys)
    ]


def target_repo_name(target_worktree: str) -> str | None:
    parts = Path(target_worktree).parts
    if "apps" in parts:
        idx = parts.index("apps")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return None


def _repo_pr_holders(prs: Mapping[int, Sequence[str]], own_pr: int | None) -> list[Holder]:
    return [Holder(f"pr:{number}", frozenset(files)) for number, files in prs.items() if number != own_pr]


def pull_request_holders(pr_files: OpenPrFiles, entry: Entry) -> list[Holder]:
    target_repo = target_repo_name(entry.target_worktree)
    holders: list[Holder] = []
    legacy: dict[int, Sequence[str]] = {}
    for key, value in pr_files.items():
        if isinstance(key, int) and not isinstance(value, Mapping):
            legacy[key] = value
        elif (
            isinstance(key, str)
            and isinstance(value, Mapping)
            and (target_repo is None or key.rsplit("/", 1)[-1] == target_repo)
        ):
            holders.extend(_repo_pr_holders(value, entry.own_pr))
    if legacy:
        holders.extend(_repo_pr_holders(legacy, entry.own_pr))
    return holders


def checkpoint_path(root: Path, entry: Entry) -> Path | None:
    if entry.kind != "resume" or not entry.checkpoint:
        return None
    path = Path(entry.checkpoint)
    return path if path.is_absolute() else root / path


def quota_resume_after(root: Path, entry: Entry) -> datetime | None:
    path = checkpoint_path(root, entry)
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("status") != "parked_quota":
        return None
    try:
        return datetime.strptime(str(data.get("resume_after")), STAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def hold_reason(
    environment: Environment,
    entry: Entry,
    live_keys: set[str],
    launched_count: int,
    reserved: list[Holder],
    pr_holders: list[Holder],
) -> str | None:
    if entry.intent_path in live_keys or entry.checkpoint in live_keys:
        return "already-live"
    resume_after = quota_resume_after(environment.root, entry)
    if resume_after is not None and environment.now() < resume_after:
        return f"parked_quota:until:{stamp(resume_after)}"
    if len(live_keys) + launched_count >= environment.cap:
        return "cap"
    blocker = open_blocker(environment.root, entry)
    if blocker:
        return f"blocked_by:{blocker}"
    failure = intent_failure(environment.root, entry)
    if failure:
        return failure
    overlap = first_overlap(flow_files(environment.root, Path(entry.intent_path)), [*reserved, *pr_holders])
    return f"overlap:{overlap[0]}:{overlap[1]}" if overlap else None


def ordered(entries: list[Entry]) -> list[Entry]:
    return sorted(entries, key=lambda entry: entry.kind != "resume")
