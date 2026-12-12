#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from beans_to_issues_parse import (
    BEAN_LIST_RE,
    BLOCKED_KEYS,
    BLOCKING_KEYS,
    FULL_ID_RE,
    ID_PREFIX,
    ID_RE,
    KNOWN_KEYS,
    LABEL_COLORS,
    NOT_MIGRATED_TAGS,
    OPEN_STATUSES,
    ORG,
    PATH_RE,
    PLACEHOLDER_RE,
    PRIORITY,
    REPOS,
    ROUTING_TAGS,
    TYPES,
    as_list,
    bean_ref,
    load_beans,
    parse_bean,
    residual_refs,
    route,
    strip_text,
)
from beans_to_issues_plan import build_plan
from beans_to_issues_report import render_dry_run, render_report
from harness_shell import Runner, gh

__all__ = [
    "BEAN_LIST_RE",
    "BLOCKED_KEYS",
    "BLOCKING_KEYS",
    "CLI_DESCRIPTION",
    "FULL_ID_RE",
    "ID_PREFIX",
    "ID_RE",
    "KNOWN_KEYS",
    "LABEL_COLORS",
    "NOT_MIGRATED_TAGS",
    "OPEN_STATUSES",
    "ORG",
    "PATH_RE",
    "PLACEHOLDER_RE",
    "PRIORITY",
    "REPOS",
    "ROOT",
    "ROUTING_TAGS",
    "TYPES",
    "apply_import",
    "as_list",
    "bean_ref",
    "build_plan",
    "load_beans",
    "load_mapping",
    "main",
    "parse_bean",
    "render_dry_run",
    "render_report",
    "residual_refs",
    "route",
    "save_mapping",
    "strip_text",
]


CLI_DESCRIPTION = """\
Deterministic importer: open harness beans -> GitHub Issues (bean 0215).

Standard library only; the real import shells out to gh. The default mode is a dry
run: it renders every payload, label set and dependency link under todo/ and calls no
GitHub write API. The real import needs --apply and runs only on the maintainer's word.

    uv run python .agents/scripts/beans_to_issues.py              # dry run
    uv run python .agents/scripts/beans_to_issues.py --apply      # real import
"""
ROOT = Path(__file__).resolve().parent.parent.parent


def load_mapping(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_mapping(path: Path, mapping: dict) -> None:
    path.write_text(json.dumps(mapping, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def apply_import(plan: dict, map_path: Path, runner: Runner = subprocess.run) -> dict:
    mapping = load_mapping(map_path)
    for repo, labels in plan["labels"].items():
        for name, meta in sorted(labels.items()):
            gh("label", "create", name, "--repo", f"{ORG}/{repo}", "--color", meta["color"], "--force", runner=runner)
    for bid, iss in sorted(plan["issues"].items()):
        if bid in mapping:
            continue
        body = PLACEHOLDER_RE.sub("(link pending)", iss["body"])
        args = ["issue", "create", "--repo", iss["repo"], "--title", iss["title"], "--body-file", "-"]
        for lab in iss["labels"]:
            args += ["--label", lab]
        url = gh(*args, stdin=body, runner=runner).strip()
        mapping[bid] = {
            "repo": iss["repo"].split("/")[1],
            "issue": int(url.rstrip("/").rsplit("/", 1)[1]),
            "linked": False,
            "deps": [],
        }
        save_mapping(map_path, mapping)
    for bid, iss in sorted(plan["issues"].items()):
        ent = mapping[bid]
        if ent["linked"]:
            continue
        body = _linked_body(iss["body"], ent["repo"], mapping)
        gh("issue", "edit", str(ent["issue"]), "--repo", iss["repo"], "--body-file", "-", stdin=body, runner=runner)
        ent["linked"] = True
        save_mapping(map_path, mapping)
    for kind, edges in (("blocked_by", plan["blocked_by"]), ("sub_issues", plan["sub_issues"])):
        for a, b in edges:
            holder, other = (a, b)
            key = f"{kind}:{other}"
            ent = mapping[holder]
            if key in ent["deps"]:
                continue
            oent = mapping[other]
            oid = gh("api", f"repos/{ORG}/{oent['repo']}/issues/{oent['issue']}", "--jq", ".id", runner=runner).strip()
            if kind == "blocked_by":
                gh(
                    *[
                        "api",
                        "-X",
                        "POST",
                        f"repos/{ORG}/{ent['repo']}/issues/{ent['issue']}/dependencies/blocked_by",
                        "-F",
                        f"issue_id={oid}",
                    ],
                    runner=runner,
                )
            else:
                gh(
                    *[
                        "api",
                        "-X",
                        "POST",
                        f"repos/{ORG}/{ent['repo']}/issues/{ent['issue']}/sub_issues",
                        "-F",
                        f"sub_issue_id={oid}",
                    ],
                    runner=runner,
                )
            ent["deps"].append(key)
            save_mapping(map_path, mapping)
    return mapping


def _linked_body(body: str, from_repo: str, mapping: dict) -> str:
    return PLACEHOLDER_RE.sub(lambda m: _link(m.group(1), from_repo, mapping), body)


def _link(bid: str, from_repo: str, mapping: dict) -> str:
    ent = mapping[bid]
    return f"#{ent['issue']}" if ent["repo"] == from_repo else f"{ORG}/{ent['repo']}#{ent['issue']}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=CLI_DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--beans-dir", type=Path, default=ROOT / ".beans")
    ap.add_argument("--out", type=Path, default=ROOT / "todo" / "beans-to-issues-dry-run")
    ap.add_argument("--map", type=Path, default=ROOT / ".agents" / "beans_to_issues_map.json")
    ap.add_argument("--apply", action="store_true", help="real import (writes to GitHub); default is a dry run")
    args = ap.parse_args(argv)
    plan = build_plan(load_beans(args.beans_dir))
    mapping = load_mapping(args.map)
    report = render_dry_run(plan, args.out, mapping)
    print(f"dry-run report: {report}")
    if args.apply:
        apply_import(plan, args.map)
        print(f"imported; mapping in {args.map}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
