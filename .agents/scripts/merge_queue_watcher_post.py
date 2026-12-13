#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
FLOW_SCRIPT_DIR = SCRIPT_DIR.parent / "skills" / "holon_flow" / "scripts"
for _path in (SCRIPT_DIR, FLOW_SCRIPT_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import check_beans  # noqa: E402
import harness_root_guard  # noqa: E402
import intent_coverage  # noqa: E402
import post_merge_prune  # noqa: E402
import stamp  # noqa: E402

FLOW_HEAD_RE = re.compile(r"^I-\d+-(?P<slug>[^/]+)/")
ATTEMPT_SUFFIX_RE = re.compile(r"-v\d+$")
INTENT_FILE_RE = re.compile(r"^intent-(\d{4})-(.+)\.json$")
UNTICKED_RE = re.compile(r"^(?:[-*]|\d+[.)])\s+\[\s\]\s+\S")
TICKED_RE = re.compile(r"^(?:[-*]|\d+[.)])\s+\[[xX]\]\s+\S")
BEAN_ID_FILE_RE = re.compile(r"-(\d{4})--")
TITLE_BEAN_RE = re.compile(r"(?:\bbean\s+|#)(\d{4})(?!\d)", re.IGNORECASE)
SLUG_BEAN_RE = re.compile(r"(?<!\d)(\d{4})(?!\d)")


@dataclass(frozen=True)
class MergedPull:
    number: int
    merged_at: str
    merge_commit: str
    head_ref: str
    title: str = ""
    url: str = ""


@dataclass(frozen=True)
class BeanUpdate:
    bean_id: str
    action: str
    path: Path


@dataclass(frozen=True)
class RepoApplyResult:
    repo: str
    bean_updates: list[BeanUpdate]
    pruned: bool
    prune_exit_code: int


def flow_slug(head_ref: str) -> str | None:
    match = FLOW_HEAD_RE.match(head_ref)
    return match.group("slug") if match else None


def base_slug(slug: str) -> str:
    return ATTEMPT_SUFFIX_RE.sub("", slug)


def _intent_matches_slug(intent_path: Path, file_slug: str, slug: str) -> bool:
    target_base = base_slug(slug)
    if file_slug == slug or base_slug(file_slug) == target_base:
        return True
    try:
        payload = json.loads(intent_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    raw_slug = str(payload.get("slug") or "")
    return bool(raw_slug) and (raw_slug == slug or base_slug(raw_slug) == target_base)


def _bean_ids_from_intents(root: Path, slug: str) -> list[str]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return []
    found: list[str] = []
    for path in sorted(todo_dir.glob("intent-[0-9][0-9][0-9][0-9]-*.json")):
        match = INTENT_FILE_RE.match(path.name)
        if match and _intent_matches_slug(path, match.group(2), slug):
            found.append(match.group(1))
    return found


def find_beans_for_pr(root: Path, pr: MergedPull) -> list[Path]:
    beans_dir = root / ".beans"
    if not beans_dir.is_dir():
        return []
    slug = flow_slug(pr.head_ref)
    candidate_ids = _bean_ids_from_intents(root, slug) if slug else []
    if not candidate_ids and slug:
        candidate_ids = SLUG_BEAN_RE.findall(slug)
    if not candidate_ids and pr.title:
        candidate_ids = TITLE_BEAN_RE.findall(pr.title)
    paths: list[Path] = []
    seen: set[Path] = set()
    for raw_id in candidate_ids:
        matches = sorted(beans_dir.glob(f"*-{raw_id.zfill(4)}--*.md"))
        for match in matches:
            if match not in seen:
                seen.add(match)
                paths.append(match)
    return paths


def acceptance_checkbox_counts(text: str) -> tuple[int, int]:
    unticked = 0
    ticked = 0
    for section in check_beans.sections(text):
        if section["level"] != 2 or not check_beans.is_acceptance(section["title"]):
            continue
        for _, line in section["body"]:
            if UNTICKED_RE.match(line):
                unticked += 1
            elif TICKED_RE.match(line):
                ticked += 1
    return unticked, ticked


def set_resolution(path: Path, resolution_line: str) -> None:
    text = path.read_text(encoding="utf-8")
    entry = f"- {resolution_line}"
    if entry in text:
        return
    lines = text.split("\n")
    heading = next((i for i, line in enumerate(lines) if line.strip() == "## Resolution"), None)
    if heading is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend(["## Resolution", "", entry, ""])
        path.write_text("\n".join(lines), encoding="utf-8")
        return
    insert_at = heading + 1
    while insert_at < len(lines) and not lines[insert_at].startswith("## "):
        insert_at += 1
    while insert_at > heading + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    block = [entry] if insert_at > heading + 1 else ["", entry]
    lines[insert_at:insert_at] = block
    path.write_text("\n".join(lines), encoding="utf-8")


def update_bean_for_pr(
    root: Path,
    bean_path: Path,
    pr: MergedPull,
    stamp_fn: Callable[[], str] = stamp.current_stamp,
) -> BeanUpdate:
    refusal = harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--root", root)
    if refusal:
        raise RuntimeError(refusal)
    match = BEAN_ID_FILE_RE.search(bean_path.name)
    bean_id = match.group(1) if match else bean_path.stem
    text = bean_path.read_text(encoding="utf-8")
    parsed = check_beans.parse_frontmatter(text)
    status = parsed["fields"].get("status") if parsed else None
    if status in ("completed", "scrapped"):
        return BeanUpdate(bean_id, "already-closed", bean_path)
    unticked, _ = acceptance_checkbox_counts(text)
    ts = stamp_fn()
    short_sha = pr.merge_commit[:7] if pr.merge_commit else "unknown"
    slug = flow_slug(pr.head_ref) or ""
    closure_err = None
    if intent_coverage.has_coverage_files(bean_id, root):
        intent_coverage.record_pr_merge(bean_id, pr.number, root, slug=slug)
        closure_err = intent_coverage.bean_closure_refusal(bean_id, root)
    if unticked > 0:
        stamp.append_note(
            bean_path,
            f"PR #{pr.number} merged ({short_sha}); {unticked} acceptance item(s) remain open.",
            ts,
        )
        return BeanUpdate(bean_id, "noted", bean_path)
    if closure_err is not None:
        stamp.append_note(
            bean_path,
            f"PR #{pr.number} merged ({short_sha}); coverage ledger keeps bean open: {closure_err}",
            ts,
        )
        return BeanUpdate(bean_id, "noted", bean_path)
    suffix = "; coverage ledger verified." if intent_coverage.has_coverage_files(bean_id, root) else "."
    set_resolution(bean_path, f"Delivered via PR #{pr.number} (`{short_sha}`, `{pr.head_ref}`){suffix}")
    stamp.set_status(bean_path, "completed", ts)
    return BeanUpdate(bean_id, "closed", bean_path)


def prune_merged_prs(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
) -> int:
    refusal = harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--root", root)
    if refusal:
        raise RuntimeError(refusal)
    repo_name = repo.rsplit("/", 1)[-1]
    repo_dir = root / "apps" / repo_name
    if not prs or not repo_dir.is_dir():
        return 0
    argv = [
        "--repo",
        str(repo_dir),
        *[arg for pr in prs for arg in ("--pr", str(pr.number))],
        "--gh-repo",
        repo,
        "--harness-root",
        str(root),
        "--backup-dir",
        str(root / "todo" / "stale-worktree-backups"),
        "--no-sweep",
    ]
    if dry_run:
        argv.append("--dry-run")
    return post_merge_prune.main(argv, github=github, processes=processes)


def apply_repo_batch(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
    stamp_fn: Callable[[], str] = stamp.current_stamp,
) -> RepoApplyResult:
    updates: list[BeanUpdate] = []
    if not dry_run:
        for pr in prs:
            for bean_path in find_beans_for_pr(root, pr):
                updates.append(update_bean_for_pr(root, bean_path, pr, stamp_fn=stamp_fn))
    repo_dir = root / "apps" / repo.rsplit("/", 1)[-1]
    pruned = bool(prs and repo_dir.is_dir())
    exit_code = prune_merged_prs(root, repo, prs, dry_run=dry_run, github=github, processes=processes)
    return RepoApplyResult(repo=repo, bean_updates=updates, pruned=pruned, prune_exit_code=exit_code)
