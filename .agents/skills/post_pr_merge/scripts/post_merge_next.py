#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bean_layout  # noqa: E402
import launch_readiness_parked as parked_helper  # noqa: E402

DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
)
ACTIVE_BEAN_STATUSES = frozenset({"todo", "in-progress"})
CLOSED_BEAN_STATUSES = frozenset({"completed", "scrapped"})
PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
BEAN_FILENAME_RE = re.compile(r"-(\d{4})--([a-z0-9-]+)\.md$")
INTENT_FILE_RE = re.compile(r"^intent-(\d{4})-(.+)\.json$")
ATTEMPT_SUFFIX_RE = re.compile(r"-v\d+$")
PR_REF_RE = re.compile(r"\bPR\s*#(\d+)\b|#(\d+)\b", re.IGNORECASE)
FLOW_SLUG_NOTE_RE = re.compile(r"\bflow-([a-z0-9][a-z0-9-]+)\b")
TITLE_BEAN_RE = re.compile(r"(?:\bbean\s+|#)(\d{4})(?!\d)", re.IGNORECASE)
PARKED_NOTE_RE = re.compile(r"\bparked\b|\bresume\b|--checkpoint", re.IGNORECASE)

PrListFetcher = Callable[[str, str], list[dict[str, Any]]]
ContainerLister = Callable[[], list[str]]


@dataclass(frozen=True)
class Recommendation:
    kind: str
    bean_id: str
    slug: str
    priority: str
    title: str
    evidence: str


def fetch_prs(repo: str, state: str) -> list[dict[str, Any]]:
    limit = "200" if state == "merged" else "100"
    fields = "number,headRefName,title,url,mergedAt" if state == "merged" else "number,headRefName,title,url,isDraft"
    cmd = ["gh", "pr", "list", "--repo", repo, "--state", state, "--limit", limit, "--json", fields]
    if state == "merged":
        cmd.extend(["--base", "main"])
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"gh pr list --state {state} failed for {repo}: {res.stderr.strip()}")
    data = json.loads(res.stdout or "[]")
    return [pr for pr in data if isinstance(pr, dict)] if isinstance(data, list) else []


def list_running_containers() -> list[str]:
    try:
        res = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _base_slug(slug: str) -> str:
    return ATTEMPT_SUFFIX_RE.sub("", slug)


def _slug_from_head(head_ref: str) -> str | None:
    match = re.match(r"^I-\d+-([^/]+)/", head_ref)
    return match.group(1) if match else None


def _intent_slugs_by_bean(root: Path) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return found
    for path in sorted(todo_dir.glob("intent-[0-9][0-9][0-9][0-9]-*.json")):
        match = INTENT_FILE_RE.match(path.name)
        if not match:
            continue
        bean_id = match.group(1)
        slugs = found.setdefault(bean_id, set())
        slugs.add(match.group(2))
        data = parked_helper.read_json_dict(path)
        if data and isinstance(data.get("slug"), str) and data["slug"].strip():
            slugs.add(data["slug"].strip())
    return found


def _pr_matches_bean(
    pr: dict[str, Any], bean_id: str, bean_slugs: set[str], cited_prs: set[int]
) -> bool:
    num = pr.get("number")
    if isinstance(num, int) and num in cited_prs:
        return True
    head = str(pr.get("headRefName") or "")
    head_slug = _slug_from_head(head)
    if head_slug and any(head_slug == s or _base_slug(head_slug) == _base_slug(s) for s in bean_slugs):
        return True
    title = str(pr.get("title") or "")
    return bean_id in TITLE_BEAN_RE.findall(title)


def _matching_prs(
    prs_by_repo: dict[str, list[dict[str, Any]]],
    bean_id: str,
    bean_slugs: set[str],
    cited_prs: set[int],
) -> list[tuple[str, dict[str, Any]]]:
    matched: list[tuple[str, dict[str, Any]]] = []
    for repo, prs in prs_by_repo.items():
        for pr in prs:
            if _pr_matches_bean(pr, bean_id, bean_slugs, cited_prs):
                matched.append((repo, pr))
    return matched


def _worktree_checkpoints(root: Path) -> dict[str, tuple[Path, dict[str, Any]]]:
    checkpoints: dict[str, tuple[Path, dict[str, Any]]] = {}
    for wt in sorted(root.glob("apps/*/flow-*")):
        if not wt.is_dir():
            continue
        slug = wt.name.removeprefix("flow-")
        for cp in parked_helper.checkpoint_files(wt):
            data = parked_helper.read_json_dict(cp)
            if data is not None and not parked_helper.is_superseded_checkpoint(data):
                checkpoints[slug] = (cp, data)
                break
    return checkpoints


def _container_matches_slug(containers: Sequence[str], slugs: Iterable[str]) -> str | None:
    for slug in slugs:
        for name in containers:
            if slug and slug in name:
                return name
    return None


def _load_beans(root: Path) -> dict[str, dict[str, Any]]:
    beans: dict[str, dict[str, Any]] = {}
    beans_dir = root / ".beans"
    if not beans_dir.is_dir():
        return beans
    for path in sorted(beans_dir.glob("*.md")):
        match = BEAN_FILENAME_RE.search(path.name)
        if not match:
            continue
        bean_id = match.group(1)
        text = path.read_text(encoding="utf-8", errors="replace")
        parsed = bean_layout.parse_frontmatter(text)
        if not parsed:
            continue
        fields = parsed["fields"]
        blocked_raw = fields.get("blocked_by")
        blocked_by = [
            m.group(1)
            for b in (blocked_raw if isinstance(blocked_raw, list) else [])
            if (m := re.search(r"(\d{4})$", str(b))) is not None
        ]
        cited = {int(a or b) for a, b in PR_REF_RE.findall(text)}
        note_slugs = set(FLOW_SLUG_NOTE_RE.findall(text))
        beans[bean_id] = {
            "id": bean_id,
            "path": path,
            "status": str(fields.get("status") or ""),
            "priority": str(fields.get("priority") or "medium").lower(),
            "title": str(fields.get("title") or path.stem),
            "blocked_by": blocked_by,
            "cited_prs": cited,
            "note_slugs": note_slugs,
            "has_parked_note": bool(PARKED_NOTE_RE.search(text)),
        }
    return beans


def _checkpoint_ready(
    root: Path,
    slugs: set[str],
    checkpoints: dict[str, tuple[Path, dict[str, Any]]],
    open_nums: set[int],
) -> tuple[str, Path] | None:
    cp_hit = next(((s, checkpoints[s]) for s in sorted(slugs) if s in checkpoints), None)
    if cp_hit is None:
        return None
    slug, (cp_path, cp_data) = cp_hit
    admission = cp_data.get("admission")
    blockers = admission.get("blocked_by") if isinstance(admission, dict) else []
    active_slugs = set(checkpoints.keys())
    if isinstance(blockers, list) and any(
        parked_helper.blocker_still_active(item, open_nums, active_slugs) for item in blockers
    ):
        return None
    return slug, cp_path


def _recommend_bean(
    root: Path,
    bean_id: str,
    bean: dict[str, Any],
    slugs: set[str],
    checkpoints: dict[str, tuple[Path, dict[str, Any]]],
    open_nums: set[int],
    beans: dict[str, dict[str, Any]],
) -> Recommendation | None:
    if any(beans.get(b, {}).get("status") not in CLOSED_BEAN_STATUSES for b in bean["blocked_by"]):
        return None
    ready_cp = _checkpoint_ready(root, slugs, checkpoints, open_nums)
    if ready_cp is not None:
        slug, cp_path = ready_cp
        return Recommendation(
            kind="resume",
            bean_id=bean_id,
            slug=slug,
            priority=bean["priority"],
            title=bean["title"],
            evidence=(
                f"checkpoint {cp_path.relative_to(root)}, blockers cleared, "
                "no running container, no open or merged PR"
            ),
        )
    if bean["status"] != "todo":
        return None
    slug_label = next(iter(sorted(slugs)), "")
    note = "stale parked note ignored; " if bean["has_parked_note"] else ""
    return Recommendation(
        kind="next",
        bean_id=bean_id,
        slug=slug_label,
        priority=bean["priority"],
        title=bean["title"],
        evidence=f"{note}bean status={bean['status']}, no open or merged PR, no running container",
    )


def build_recommendations(
    root: Path,
    *,
    repos: Sequence[str] = DEFAULT_REPOS,
    pr_fetcher: PrListFetcher = fetch_prs,
    container_lister: ContainerLister = list_running_containers,
) -> dict[str, Any]:
    merged_by_repo = {repo: pr_fetcher(repo, "merged") for repo in repos}
    open_by_repo = {repo: pr_fetcher(repo, "open") for repo in repos}
    open_nums = {int(pr["number"]) for prs in open_by_repo.values() for pr in prs if isinstance(pr.get("number"), int)}
    containers = container_lister()
    checkpoints = _worktree_checkpoints(root)
    intent_slugs = _intent_slugs_by_bean(root)
    beans = _load_beans(root)

    resumes: list[Recommendation] = []
    next_beans: list[Recommendation] = []
    skipped_merged: list[dict[str, str]] = []
    running: list[dict[str, str]] = []

    for bean_id, bean in sorted(beans.items()):
        if bean["status"] not in ACTIVE_BEAN_STATUSES:
            continue
        slugs = set(intent_slugs.get(bean_id, set())) | set(bean["note_slugs"])
        merged = _matching_prs(merged_by_repo, bean_id, slugs, bean["cited_prs"])
        if merged:
            repo, pr = merged[0]
            skipped_merged.append(
                {
                    "bean_id": bean_id,
                    "reason": f"merged PR #{pr['number']} in {repo} ({pr.get('headRefName', '')})",
                }
            )
            continue
        if _matching_prs(open_by_repo, bean_id, slugs, bean["cited_prs"]):
            continue
        running_name = _container_matches_slug(containers, slugs)
        if running_name:
            running.append({"bean_id": bean_id, "container": running_name})
            continue
        rec = _recommend_bean(root, bean_id, bean, slugs, checkpoints, open_nums, beans)
        if rec is not None:
            (resumes if rec.kind == "resume" else next_beans).append(rec)

    resumes.sort(key=lambda r: (PRIORITY_ORDER.get(r.priority, 9), r.bean_id))
    next_beans.sort(key=lambda r: (PRIORITY_ORDER.get(r.priority, 9), r.bean_id))
    return {
        "recommendations": [asdict(r) for r in [*resumes, *next_beans]],
        "skipped_merged": skipped_merged,
        "running": running,
    }


def format_recommendations(report: dict[str, Any]) -> str:
    lines: list[str] = []
    recs = report.get("recommendations", [])
    if not recs:
        lines.append("No ready resume or next beans found from live PR and checkpoint state.")
    for rec in recs:
        prefix = "RESUME" if rec["kind"] == "resume" else "NEXT"
        slug_part = f" ({rec['slug']})" if rec.get("slug") else ""
        lines.append(f"{prefix} bean {rec['bean_id']}{slug_part} [{rec['priority']}]: {rec['title']}")
        lines.append(f"  evidence: {rec['evidence']}")
    for skipped in report.get("skipped_merged", []):
        lines.append(f"SKIPPED (merged) bean {skipped['bean_id']}: evidence: {skipped['reason']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Recommend next/resume beans from live PR and checkpoint state.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--repo", action="append", dest="repos", default=None)
    parser.add_argument("--json", action="store_true")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    pr_fetcher: PrListFetcher = fetch_prs,
    container_lister: ContainerLister = list_running_containers,
) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    repos = tuple(args.repos) if args.repos else DEFAULT_REPOS
    report = build_recommendations(
        args.root.resolve(), repos=repos, pr_fetcher=pr_fetcher, container_lister=container_lister
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_recommendations(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
