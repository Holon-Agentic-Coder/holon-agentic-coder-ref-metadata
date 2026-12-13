#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from beans_to_issues_parse import LABEL_COLORS, ORG, PLACEHOLDER_RE, load_beans
from beans_to_project_plan import PRIORITY_FIELD_ID, PROJECT_ID, STATUS_FIELD_ID, TARGET_REPOS, build_project_plan
from harness_shell import Runner, failure_text

ROOT = Path(__file__).resolve().parent.parent.parent
RATE_LIMIT_RE = re.compile(
    r"secondary rate limit|rate limit|retry-after|http 429|429 too many|http 403|abuse detection|wait a few minutes",
    re.IGNORECASE,
)
RETRY_AFTER_RE = re.compile(r"retry-after\s*[:=]\s*(\d+)", re.IGNORECASE)
ADD_ITEM_MUTATION = (
    "mutation($projectId: ID!, $contentId: ID!) {"
    " addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) { item { id } } }"
)
SET_FIELDS_MUTATION = (
    "mutation($projectId: ID!, $itemId: ID!, $sf: ID!, $sv: String!, $pf: ID!, $pv: String!) {"
    " s: updateProjectV2ItemFieldValue(input: {projectId: $projectId, itemId: $itemId, fieldId: $sf,"
    " value: {singleSelectOptionId: $sv}}) { projectV2Item { id } }"
    " p: updateProjectV2ItemFieldValue(input: {projectId: $projectId, itemId: $itemId, fieldId: $pf,"
    " value: {singleSelectOptionId: $pv}}) { projectV2Item { id } } }"
)


@dataclass(frozen=True)
class _Ctx:
    runner: Runner = subprocess.run
    sleep: Callable[[float], None] = time.sleep
    pace_seconds: float = 1.5
    base_backoff: float = 30.0
    max_retries: int = 6


def load_mapping(path: Path) -> dict[str, dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_mapping(path: Path, mapping: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(mapping, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _retry_delay(err: str, attempt: int, base_backoff: float) -> float:
    delay = base_backoff * (2**attempt)
    m = RETRY_AFTER_RE.search(err)
    return max(delay, float(m.group(1))) if m else delay


def gh_retry(
    *arguments: str,
    stdin: str | None = None,
    runner: Runner = subprocess.run,
    sleep: Callable[[float], None] = time.sleep,
    base_backoff: float = 30.0,
    max_retries: int = 6,
) -> str:
    for attempt in range(max_retries + 1):
        try:
            done = runner(["gh", *arguments], capture_output=True, text=True, input=stdin)
        except OSError as failure:
            raise RuntimeError(f"gh {' '.join(arguments)}: {failure}") from failure
        if done.returncode == 0:
            return done.stdout
        err = failure_text(done)
        if attempt < max_retries and RATE_LIMIT_RE.search(err):
            sleep(_retry_delay(err, attempt, base_backoff))
            continue
        raise RuntimeError(f"gh {' '.join(arguments)} exited {done.returncode}: {err}")
    raise RuntimeError(f"gh {' '.join(arguments)} exhausted retries")


def _gh(ctx: _Ctx, *arguments: str, stdin: str | None = None) -> str:
    return gh_retry(
        *arguments,
        stdin=stdin,
        runner=ctx.runner,
        sleep=ctx.sleep,
        base_backoff=ctx.base_backoff,
        max_retries=ctx.max_retries,
    )


def _gql(ctx: _Ctx, query: str, **variables: str) -> dict[str, Any]:
    args = ["api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        args += ["-f", f"{k}={v}"]
    return json.loads(_gh(ctx, *args))


def detect_in_review_beans(
    known_ids: set[str], runner: Runner = subprocess.run, sleep: Callable[[float], None] = time.sleep
) -> set[str]:
    found: set[str] = set()
    ctx = _Ctx(runner=runner, sleep=sleep)
    fields = "title,headRefName,body,isDraft"
    for repo in TARGET_REPOS:
        raw = _gh(ctx, "pr", "list", "-R", f"{ORG}/{repo}", "--state", "open", "--json", fields)
        for pr in json.loads(raw) if raw.strip() else []:
            if not pr.get("isDraft"):
                blob = " ".join(str(pr.get(k) or "") for k in ("title", "headRefName", "body"))
                found.update(bid for bid in re.findall(r"\b(\d{4})\b", blob) if bid in known_ids)
    return found


def _existing_labels(ctx: _Ctx, repo_short: str) -> set[str]:
    raw = _gh(ctx, "label", "list", "--repo", f"{ORG}/{repo_short}", "--limit", "1000", "--json", "name")
    try:
        items = json.loads(raw) if raw.strip() else []
    except json.JSONDecodeError:
        return set()
    return {str(it["name"]) for it in items if isinstance(it, dict) and "name" in it}


def _ensure_labels(ctx: _Ctx, items: list[tuple[str, dict[str, Any]]]) -> None:
    per_repo: dict[str, dict[str, str]] = {}
    for _, iss in items:
        bucket = per_repo.setdefault(iss["repo_short"], {})
        for lab in iss["labels"]:
            kind = lab.split(":")[0] if lab.split(":")[0] in LABEL_COLORS else "tag"
            bucket[lab] = LABEL_COLORS[kind]
    for repo_short, labels in sorted(per_repo.items()):
        existing = _existing_labels(ctx, repo_short)
        for name, color in sorted(labels.items()):
            if name not in existing:
                _gh(ctx, "label", "create", name, "--repo", f"{ORG}/{repo_short}", "--color", color, "--force")


def _create_issue(ctx: _Ctx, iss: dict[str, Any]) -> dict[str, Any]:
    body = PLACEHOLDER_RE.sub("(link pending)", iss["body"]) if iss["has_placeholders"] else iss["body"]
    payload = json.dumps({"title": iss["title"], "body": body, "labels": iss["labels"]})
    jq = "{number: .number, id: .id, node_id: .node_id}"
    raw = _gh(
        ctx, "api", "-X", "POST", f"repos/{ORG}/{iss['repo_short']}/issues", "--input", "-", "--jq", jq, stdin=payload
    )
    created = json.loads(raw)
    return {
        "repo": iss["repo_short"],
        "issue": int(created["number"]),
        "db_id": int(created["id"]),
        "node_id": str(created["node_id"]),
        "project_item_id": None,
        "fields_set": False,
        "closed": False,
        "linked": not iss["has_placeholders"],
        "deps": [],
    }


def _process_issue(
    ctx: _Ctx, bid: str, iss: dict[str, Any], mapping: dict[str, dict[str, Any]], map_path: Path
) -> None:
    if bid not in mapping:
        mapping[bid] = _create_issue(ctx, iss)
        save_mapping(map_path, mapping)
        if ctx.pace_seconds > 0:
            ctx.sleep(ctx.pace_seconds)
    ent = mapping[bid]
    if not ent.get("project_item_id"):
        res = _gql(ctx, ADD_ITEM_MUTATION, projectId=PROJECT_ID, contentId=ent["node_id"])
        ent["project_item_id"] = str(res["data"]["addProjectV2ItemById"]["item"]["id"])
        save_mapping(map_path, mapping)
    if not ent.get("fields_set"):
        vars_ = {
            "projectId": PROJECT_ID,
            "itemId": ent["project_item_id"],
            "sf": STATUS_FIELD_ID,
            "sv": iss["status_option_id"],
            "pf": PRIORITY_FIELD_ID,
            "pv": iss["priority_option_id"],
        }
        _gql(ctx, SET_FIELDS_MUTATION, **vars_)
        ent["fields_set"] = True
        save_mapping(map_path, mapping)
    if iss["state"] == "closed" and not ent.get("closed"):
        reason = iss["close_reason"] or "completed"
        _gh(ctx, "issue", "close", str(ent["issue"]), "--repo", iss["repo"], "--reason", reason)
        ent["closed"] = True
        save_mapping(map_path, mapping)


def _linked_body(body: str, from_repo: str, mapping: dict[str, dict[str, Any]]) -> str:
    def _ref(m: re.Match[str]) -> str:
        ent = mapping[m.group(1)]
        return f"#{ent['issue']}" if ent["repo"] == from_repo else f"{ORG}/{ent['repo']}#{ent['issue']}"

    return PLACEHOLDER_RE.sub(_ref, body)


def _link_bodies(ctx: _Ctx, plan: dict[str, Any], mapping: dict[str, dict[str, Any]], map_path: Path) -> None:
    for bid, iss in sorted(plan["issues"].items()):
        ent = mapping.get(bid)
        if not ent or ent.get("linked"):
            continue
        if not all(r in mapping for r in PLACEHOLDER_RE.findall(iss["body"])):
            continue
        body = _linked_body(iss["body"], ent["repo"], mapping)
        _gh(ctx, "issue", "edit", str(ent["issue"]), "--repo", iss["repo"], "--body-file", "-", stdin=body)
        ent["linked"] = True
        save_mapping(map_path, mapping)


def _link_dependencies(ctx: _Ctx, plan: dict[str, Any], mapping: dict[str, dict[str, Any]], map_path: Path) -> None:
    for kind, edges in (("blocked_by", plan["blocked_by"]), ("sub_issues", plan["sub_issues"])):
        tail = "dependencies/blocked_by" if kind == "blocked_by" else "sub_issues"
        field = "issue_id" if kind == "blocked_by" else "sub_issue_id"
        for holder, other in edges:
            ent, oent = mapping.get(holder), mapping.get(other)
            if not ent or not oent or f"{kind}:{other}" in ent.get("deps", []):
                continue
            oid = oent.get("db_id") or int(
                _gh(ctx, "api", f"repos/{ORG}/{oent['repo']}/issues/{oent['issue']}", "--jq", ".id")
            )
            endpoint = f"repos/{ORG}/{ent['repo']}/issues/{ent['issue']}/{tail}"
            try:
                _gh(ctx, "api", "-X", "POST", endpoint, "-F", f"{field}={oid}")
            except RuntimeError as exc:
                if "already" not in str(exc).lower():
                    raise
            ent.setdefault("deps", []).append(f"{kind}:{other}")
            save_mapping(map_path, mapping)


def _selected_items(plan: dict[str, Any], phase: str) -> list[tuple[str, dict[str, Any]]]:
    items = sorted(plan["issues"].items(), key=lambda kv: (kv[1]["state"] != "open", kv[0]))
    if phase == "open":
        return [(b, i) for b, i in items if i["state"] == "open"]
    if phase == "closed":
        return [(b, i) for b, i in items if i["state"] == "closed"]
    return items if phase == "all" else []


def apply_project_import(
    plan: dict[str, Any],
    map_path: Path,
    *,
    phase: str = "all",
    pace_seconds: float = 1.5,
    runner: Runner = subprocess.run,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, dict[str, Any]]:
    ctx = _Ctx(runner=runner, sleep=sleep, pace_seconds=pace_seconds)
    mapping = load_mapping(map_path)
    items = _selected_items(plan, phase)
    if items:
        _ensure_labels(ctx, items)
        for idx, (bid, iss) in enumerate(items, 1):
            _process_issue(ctx, bid, iss, mapping, map_path)
            if idx % 25 == 0 or idx == len(items):
                print(f"[phase={phase}] processed {idx}/{len(items)} (mapped={len(mapping)})", flush=True)
    if phase in ("open", "link", "all"):
        _link_bodies(ctx, plan, mapping, map_path)
        _link_dependencies(ctx, plan, mapping, map_path)
    return mapping


def write_dry_run(plan: dict[str, Any], out: Path, mapping: dict[str, dict[str, Any]]) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    summary = {
        "total": plan["total"],
        "open_count": plan["open_count"],
        "closed_count": plan["closed_count"],
        "already_mapped": sum(1 for b in plan["issues"] if b in mapping),
        "by_repo": dict(Counter(i["repo_short"] for i in plan["issues"].values())),
        "by_project_status": dict(Counter(i["project_status"] for i in plan["issues"].values())),
        "by_priority": dict(Counter(i["priority"] for i in plan["issues"].values())),
        "blocked_by_count": len(plan["blocked_by"]),
        "sub_issues_count": len(plan["sub_issues"]),
        "unmapped_count": len(plan["unmapped"]),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "labels.json").write_text(json.dumps(plan["labels"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "unmapped.json").write_text(json.dumps(plan["unmapped"], indent=2) + "\n", encoding="utf-8")
    return out / "summary.json"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Migrate all beans into GitHub Issues + Project #2.")
    ap.add_argument("--beans-dir", type=Path, default=ROOT / ".beans")
    ap.add_argument("--out", type=Path, default=ROOT / "todo" / "beans-to-project-dry-run")
    ap.add_argument("--map", type=Path, default=ROOT / ".agents" / "beans_to_issues_map.json")
    ap.add_argument("--phase", choices=("open", "closed", "link", "all"), default="all")
    ap.add_argument("--pace-seconds", type=float, default=1.5)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    beans = load_beans(args.beans_dir)
    in_review = detect_in_review_beans(set(beans)) if args.apply else set()
    plan = build_project_plan(beans, in_review_ids=in_review)
    mapping = load_mapping(args.map)
    summary_path = write_dry_run(plan, args.out, mapping)
    print(f"dry-run summary: {summary_path}")
    if args.apply:
        apply_project_import(plan, args.map, phase=args.phase, pace_seconds=args.pace_seconds)
        print(f"applied phase={args.phase}; mapping in {args.map}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
