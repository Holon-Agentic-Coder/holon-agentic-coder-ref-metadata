#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime

from harness_shell import git

CANONICAL_LEDGERS = frozenset(f"holon-knowledge/ledger/{name}.jsonl" for name in ("intents", "plans", "executions"))
LEGACY_PATH_NOTICE = "legacy path: canonical ledger conflict, this branch predates per-flow pending ledger fragments"
SKIPPED_NOTICE = "ledger interleave skipped: no canonical ledger conflict (new flow, per-flow pending fragments)"

CLI_DESCRIPTION = """\
Resolve the append-only conflicts that need no judgement, inside a merge in progress.

The canonical-ledger interleave is a legacy path: new flows append to per-flow pending fragments and never conflict
there, so it runs only when a canonical ledger file is actually conflicted (a branch that predates the fragments).

Handles ``*.jsonl`` ledgers (the base branch's file kept byte for byte, only the branch's new rows appended by
``created_at``), the knowledge-base and wisdom ``index.json`` files (union of ``entries`` by ``kb_id`` or
``wb_id``), and a knowledge file that both sides created with the same content (its id is a content hash) and that
differs only in ``created_ts``: the base branch's copy is kept. Both sides only ever add rows, so nothing is dropped.
Every other conflicted path is listed and left untouched for a human-style decision.
"""


def stage(n: int, path: str, cwd: str) -> str:
    return git(cwd, "show", f":{n}:{path}", check=True).stdout


def _created_at_or_earliest(line: str) -> datetime:
    raw = json.loads(line).get("created_at") or ""
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=UTC)
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def merge_ledger_text(main_text: str, branch_text: str) -> tuple[str, int, int]:
    main = [line for line in main_text.splitlines() if line.strip()]
    ours = [line for line in branch_text.splitlines() if line.strip()]
    remaining: dict[str, int] = {}
    for line in main:
        remaining[line] = remaining.get(line, 0) + 1
    extra = []
    for line in ours:
        if remaining.get(line, 0) > 0:
            remaining[line] -= 1
        else:
            extra.append(line)

    extra.sort(key=_created_at_or_earliest)  # why: the sort is stable, so equal stamps keep the branch's order
    head = main_text if main_text.endswith("\n") or not main_text else main_text + "\n"
    return head + "".join(line + "\n" for line in extra), len(main), len(extra)


def merge_jsonl(path: str, cwd: str, base_stage: int = 3) -> tuple[int, int]:
    text, kept, added = merge_ledger_text(stage(base_stage, path, cwd), stage(5 - base_stage, path, cwd))
    with open(f"{cwd}/{path}", "w") as handle:
        handle.write(text)
    return kept, added


def merge_kb_index(path: str, cwd: str, key: str = "kb_id") -> tuple[int, int]:
    main = json.loads(stage(3, path, cwd))
    ours = json.loads(stage(2, path, cwd))
    seen = {entry[key] for entry in main["entries"]}
    extra = [entry for entry in ours["entries"] if entry[key] not in seen]
    main["entries"] += extra
    main["updated_ts"] = max(ours.get("updated_ts", ""), main.get("updated_ts", ""))
    with open(f"{cwd}/{path}", "w") as handle:
        json.dump(main, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return len(main["entries"]) - len(extra), len(extra)


def _without_created_ts(text: str) -> dict:
    data = json.loads(text)
    data.pop("created_ts", None)
    return data


def keep_base_copy_when_only_created_ts_differs(path: str, cwd: str) -> bool:
    try:
        same = _without_created_ts(stage(3, path, cwd)) == _without_created_ts(stage(2, path, cwd))
    except (subprocess.CalledProcessError, ValueError):
        return False
    if same:
        with open(f"{cwd}/{path}", "w") as handle:
            handle.write(stage(3, path, cwd))
    return same


def _resolve_path(path: str, repo: str, base_stage: int) -> tuple[int, int] | None:
    if path.endswith(".jsonl"):
        return merge_jsonl(path, repo, base_stage)
    if path.endswith("index.json") and "/kb/" in path:
        return merge_kb_index(path, repo)
    if path.endswith("index.json") and "/wisdom/" in path:
        return merge_kb_index(path, repo, key="wb_id")
    if (
        path.startswith("holon-knowledge/")
        and path.endswith(".json")
        and keep_base_copy_when_only_created_ts_differs(path, repo)
    ):
        return 1, 0
    return None


def is_legacy_ledger_conflict(path: str) -> bool:
    return path in CANONICAL_LEDGERS


def main() -> int:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION)
    parser.add_argument("--repo", default=".", help="worktree with a merge in progress")
    parser.add_argument(
        "--base-stage",
        type=int,
        choices=(2, 3),
        default=3,
        help="stage kept as is: 3 (default) merging origin/main into the branch, 2 merging the branch into main",
    )
    args = parser.parse_args()
    conflicted = git(args.repo, "diff", "--name-only", "--diff-filter=U", check=True).stdout.split()
    left = []
    if not any(is_legacy_ledger_conflict(path) for path in conflicted):
        print(SKIPPED_NOTICE)
    for path in conflicted:
        if is_legacy_ledger_conflict(path):
            print(f"{LEGACY_PATH_NOTICE}: {path}")
        counts = _resolve_path(path, args.repo, args.base_stage)
        if counts is None:
            left.append(path)
            continue
        kept, added = counts
        git(args.repo, "add", path, check=True)
        print(f"resolved {path}: {kept} from the base branch, {added} added from this branch")
    for path in left:
        print(f"NEEDS-JUDGEMENT {path}")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
