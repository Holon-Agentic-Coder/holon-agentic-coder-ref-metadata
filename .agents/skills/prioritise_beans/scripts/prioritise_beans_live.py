from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

TARGET_REPOS: tuple[tuple[str, str, str], ...] = (
    ("holon-agentic-coder", "apps/holon-agentic-coder", "Holon-Agentic-Coder/holon-agentic-coder"),
    ("holon-coherence", "apps/holon-coherence", "Holon-Agentic-Coder/holon-coherence"),
)
BEAN_REF_RE = re.compile(r"\b(\d{4})\b")
PR_REF_RE = re.compile(r"(?:PR\s*#|#)(\d+)\b")
ACTIVE_PR_CLAIM_RE = re.compile(r"\b(?:READY|OPEN|Active|in-flight|Stage\s+\d\s+running)\b", re.IGNORECASE)
INTENT_SLUG_RE = re.compile(r"^intent-((?:\d{4}-)+)(.+)\.json$")


def _git_short_sha(repo_dir: Path, ref: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), "rev-parse", "--short", ref],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    sha = proc.stdout.strip()
    return sha if proc.returncode == 0 and sha else None


def git_main_sha(repo_root: Path, rel_path: str) -> str | None:
    base = repo_root / rel_path
    for candidate in (base / "main", base / ".git", base):
        if not candidate.exists():
            continue
        for ref in ("origin/main", "HEAD"):
            sha = _git_short_sha(candidate, ref)
            if sha:
                return sha
    return None


def fetch_open_prs(github_repo: str) -> list[dict[str, Any]] | None:
    try:
        proc = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--repo",
                github_repo,
                "--state",
                "open",
                "--limit",
                "100",
                "--json",
                "number,title,headRefName,isDraft,mergeStateStatus",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode != 0:
            return None
        parsed = json.loads(proc.stdout or "[]")
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return [item for item in parsed if isinstance(item, dict) and isinstance(item.get("number"), int)]


def _intent_bean_map(todo_dir: Path) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = {}
    if not todo_dir.is_dir():
        return mapping
    for path in sorted(todo_dir.glob("intent-*.json")):
        match = INTENT_SLUG_RE.match(path.name)
        if not match:
            continue
        beans = re.findall(r"\d{4}", match.group(1))
        slug = match.group(2)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("slug"), str) and payload["slug"]:
                slug = payload["slug"]
        except (OSError, ValueError):
            slug = match.group(2)
        mapping.setdefault(slug, []).extend(beans)
    return mapping


def _format_blocker_entry(entry: object) -> str | None:
    if not isinstance(entry, dict):
        return None
    number = entry.get("number")
    files = [Path(str(f)).name for f in entry.get("files") or []][:3]
    file_note = f" ({', '.join(files)})" if files else ""
    if isinstance(number, int) and not isinstance(number, bool):
        return f"PR #{number}{file_note}"
    wt_name = Path(str(entry.get("worktree") or "")).name.removeprefix("flow-")
    if wt_name:
        return f"flow `{wt_name}`{file_note}"
    return f"overlap{file_note}" if files else "overlap"


def _read_checkpoint_dict(cp: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(cp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _parked_from_checkpoint(
    data: dict[str, Any], slug: str, repo_label: str, beans_by_slug: dict[str, list[str]]
) -> dict[str, str] | None:
    if data.get("status") == "superseded":
        return None
    raw_adm = data.get("admission")
    admission: dict[str, Any] = raw_adm if isinstance(raw_adm, dict) else {}
    is_blocked = admission.get("state") == "blocked" or admission.get("status") == "blocked"
    is_quota = data.get("status") == "parked_quota"
    if not (is_blocked or is_quota or data.get("status") == "parked"):
        return None
    raw_blockers = admission.get("blocked_by")
    blocker_items = raw_blockers if isinstance(raw_blockers, list) else []
    blockers = [b for item in blocker_items if (b := _format_blocker_entry(item))]
    if not blockers and is_quota:
        blockers = [f"quota until {data.get('resume_after') or 'reset'}"]
    bean_ids = sorted(set(beans_by_slug.get(slug, [])))
    return {
        "repo": repo_label,
        "slug": slug,
        "beans": ", ".join(bean_ids) if bean_ids else "—",
        "blocked_by": "; ".join(blockers) if blockers else "overlap",
    }


def _parked_flow_entry(
    wt: Path, repo_label: str, beans_by_slug: dict[str, list[str]]
) -> dict[str, str] | None:
    flow_dir = wt / ".holon" / "flow"
    if not flow_dir.is_dir():
        return None
    slug = wt.name.removeprefix("flow-")
    for cp in sorted(flow_dir.glob("checkpoint-*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        data = _read_checkpoint_dict(cp)
        if data is None:
            continue
        entry = _parked_from_checkpoint(data, slug, repo_label, beans_by_slug)
        if entry is not None:
            return entry
    return None


def collect_parked_flows(repo_root: Path) -> list[dict[str, str]]:
    beans_by_slug = _intent_bean_map(repo_root / "todo")
    parked: list[dict[str, str]] = []
    for label, rel_path, _ in TARGET_REPOS:
        repo_dir = repo_root / rel_path
        if not repo_dir.is_dir():
            continue
        for wt in sorted(repo_dir.glob("flow-*")):
            if wt.is_dir():
                entry = _parked_flow_entry(wt, label, beans_by_slug)
                if entry is not None:
                    parked.append(entry)
    return parked


def collect_live_context(repo_root: Path, *, no_gh: bool = False) -> dict[str, Any]:
    main_commits: dict[str, str] = {}
    open_prs: dict[str, list[dict[str, Any]]] | None = None if no_gh else {}
    for label, rel_path, gh_repo in TARGET_REPOS:
        sha = git_main_sha(repo_root, rel_path)
        if sha:
            main_commits[label] = sha
        if open_prs is not None:
            prs = fetch_open_prs(gh_repo)
            if prs is None:
                open_prs = None
            else:
                open_prs[label] = prs
    return {
        "main_commits": main_commits,
        "open_prs": open_prs,
        "parked_flows": collect_parked_flows(repo_root),
    }


def format_live_summary(live_context: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    commits = live_context.get("main_commits") or {}
    if commits:
        parts = [f"`{repo}` at `{sha}`" for repo, sha in commits.items()]
        lines.append(f"Current `main` heads: {', '.join(parts)}.")
    open_prs = live_context.get("open_prs")
    if isinstance(open_prs, dict):
        pr_parts: list[str] = []
        for repo, prs in open_prs.items():
            nums = ", ".join(f"#{pr['number']}" for pr in sorted(prs, key=lambda item: item["number"]))
            pr_parts.append(f"`{repo}`: {len(prs)} open" + (f" ({nums})" if nums else ""))
        lines.append(f"Open PRs (live from `gh`): {'; '.join(pr_parts)}.")
    parked = live_context.get("parked_flows") or []
    if parked:
        lines.append(f"Parked flows on disk: {len(parked)} (see Parked Flows section below).")
    return lines


def format_parked_section(parked_flows: Sequence[dict[str, str]]) -> list[str]:
    lines = ["", "## Parked Flows", ""]
    if not parked_flows:
        lines.append("No parked flows on disk.")
        return lines
    lines.extend(
        [
            "| Bean # | Target | Flow Slug | Blocked By |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for item in parked_flows:
        lines.append(f"| {item['beans']} | {item['repo']} | `{item['slug']}` | {item['blocked_by']} |")
    return lines


def build_recommendations(
    active_beans: Sequence[dict[str, Any]],
    out_of_scope_ids: set[str],
    limit: int = 8,
) -> list[str]:
    candidates = [
        b
        for b in active_beans
        if b["bean_num"] not in out_of_scope_ids and b.get("status") not in ("completed", "scrapped")
    ]
    if not candidates:
        return []
    in_progress = [b for b in candidates if b.get("status") == "in-progress"]
    ready_todo = [b for b in candidates if b.get("status") == "todo"]
    lines = ["Derived directly from active `.beans/` files (no completed or scrapped beans):"]
    if in_progress:
        items = ", ".join(f"`{b['bean_num']}`" for b in in_progress[:limit])
        lines.append(f"1. **Finish In-Progress Work ({len(in_progress)} active):** {items}.")
    if ready_todo:
        top = ready_todo[:limit]
        lines.append(f"2. **Next Ready Beans ({len(ready_todo)} todo, showing top {len(top)}):**")
        for b in top:
            lines.append(f"   - `{b['bean_num']}` ({b['priority_display']}): {b['title']}")
    return lines


def scrub_stale_override_notes(
    active_beans: Sequence[dict[str, Any]],
    open_pr_numbers: set[int] | None,
    summary_notes: dict[str, str],
) -> None:
    if open_pr_numbers is None:
        return
    for bean in active_beans:
        note = str(bean.get("notes") or "")
        if not bean.get("from_override") or not ACTIVE_PR_CLAIM_RE.search(note):
            continue
        referenced = {int(n) for n in PR_REF_RE.findall(note)}
        if referenced and not referenced.issubset(open_pr_numbers):
            fallback = summary_notes.get(bean["bean_num"]) or "Active bean (stale PR override note cleared)."
            bean["notes"] = fallback


def _closed_bean_errors(lines: Sequence[str], bean_statuses: dict[str, str], label: str) -> list[str]:
    errors: list[str] = []
    for line in lines:
        for bnum in BEAN_REF_RE.findall(line):
            status = bean_statuses.get(bnum)
            if status in ("completed", "scrapped"):
                errors.append(f"{label} names {status} bean {bnum}: {line[:80]}")
    return errors


def _stale_pr_errors(lines: Sequence[str], open_pr_numbers: set[int] | None, label: str) -> list[str]:
    if open_pr_numbers is None:
        return []
    errors: list[str] = []
    for line in lines:
        if not ACTIVE_PR_CLAIM_RE.search(line):
            continue
        for raw_num in PR_REF_RE.findall(line):
            num = int(raw_num)
            if num not in open_pr_numbers:
                errors.append(f"{label} claims closed/merged PR #{num} is active/open: {line[:80]}")
    return errors


def validate_narrative_references(
    bean_statuses: dict[str, str],
    *,
    open_pr_numbers: set[int] | None = None,
    narrative_lines: Sequence[str] = (),
    next_sequence_lines: Sequence[str] = (),
    recommended_lines: Sequence[str] = (),
) -> list[str]:
    errors: list[str] = []
    errors.extend(_closed_bean_errors(narrative_lines, bean_statuses, "executive_summary_narrative"))
    errors.extend(_closed_bean_errors(next_sequence_lines, bean_statuses, "next_execution_sequence"))
    errors.extend(_closed_bean_errors(recommended_lines, bean_statuses, "recommended_next_execution_sequence"))
    errors.extend(_stale_pr_errors(narrative_lines, open_pr_numbers, "executive_summary_narrative"))
    errors.extend(_stale_pr_errors(next_sequence_lines, open_pr_numbers, "next_execution_sequence"))
    return errors
