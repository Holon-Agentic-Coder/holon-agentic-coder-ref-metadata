#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import sys
from bisect import bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import harness_bootstrap
import harness_shell

ROOT = harness_bootstrap.ROOT
DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
)
LEDGER_PREFIX = "holon-knowledge/ledger/"
PENDING_PREFIX = "holon-knowledge/ledger/pending"
BRANCH_PREFIX = "holon-ledger-promote/"
COMMIT_MESSAGE = "chore(ledger): promote pending fragments [ledger-promote]"
PR_TITLE = "chore(ledger): promote pending fragments"
MAIN_REFSPEC = "+refs/heads/main:refs/remotes/origin/main"
BRANCH_STAMP_FORMAT = "%Y-%m-%dT%H-%M-%SZ"
CANONICAL_LEDGERS: tuple[str, ...] = ("executions", "intents", "plans")
_EARLIEST = datetime.min.replace(tzinfo=UTC)

CmdRunner = Callable[[Sequence[str], Path], tuple[int, str, str]]
run_cmd: CmdRunner = harness_shell.run_cmd


@dataclass
class PromotionOutcome:
    repo: str
    status: str
    detail: str = ""
    pending_fragments: int = 0
    appended: dict[str, int] = field(default_factory=dict)
    held: list[str] = field(default_factory=list)
    branch: str = ""
    pr_url: str = ""

    @property
    def failed(self) -> bool:
        return self.status == "failed"

    def line(self) -> str:
        parts = [f"LEDGER PROMOTION {self.repo}: {self.status}"]
        if self.detail:
            parts.append(self.detail)
        if self.appended:
            parts.append("rows " + ", ".join(f"{name}={count}" for name, count in sorted(self.appended.items())))
        if self.held:
            parts.append(f"held {len(self.held)} fragment(s) pending")
        if self.pr_url:
            parts.append(self.pr_url)
        return "; ".join(parts)


class PromotionRefused(RuntimeError):
    pass


def _checked(runner: CmdRunner, argv: Sequence[str], cwd: Path) -> str:
    rc, out, err = runner(argv, cwd)
    if rc != 0:
        detail = (err or out).strip().splitlines()
        raise PromotionRefused(f"{' '.join(argv[:3])} exit {rc}: {detail[0] if detail else 'no output'}")
    return out


def changed_paths(diff_z: str, untracked_z: str) -> list[str]:
    return [path for path in (*diff_z.split("\0"), *untracked_z.split("\0")) if path]


def paths_outside_ledger(paths: Sequence[str]) -> list[str]:
    return [path for path in paths if not path.startswith(LEDGER_PREFIX)]


def open_promotion_heads(runner: CmdRunner, repo: str, cwd: Path) -> list[str]:
    out = _checked(
        runner,
        [
            "gh",
            "pr",
            "list",
            "--repo",
            repo,
            "--base",
            "main",
            "--state",
            "open",
            "--limit",
            "1000",
            "--json",
            "headRefName",
            "--jq",
            ".[].headRefName",
        ],
        cwd,
    )
    return [head for head in out.split() if head.startswith(BRANCH_PREFIX)]


def pending_fragment_count(runner: CmdRunner, bare_repo: Path) -> int:
    out = _checked(
        runner,
        ["git", "-C", str(bare_repo), "ls-tree", "-r", "--name-only", "origin/main", PENDING_PREFIX],
        bare_repo,
    )
    return sum(1 for name in out.splitlines() if name.endswith(".jsonl"))


def _promote_in(runner: CmdRunner, worktree: Path, force: bool) -> dict[str, object]:
    argv = ["holon", "ledger", "promote", "--json", "--target-worktree", str(worktree)]
    if force:
        argv.append("--force")
    out = _checked(runner, argv, worktree)
    try:
        result = json.loads(out.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as error:
        raise PromotionRefused(f"holon ledger promote printed no JSON result: {error}") from error
    if not isinstance(result, dict):
        raise PromotionRefused("holon ledger promote printed a non-object result")
    return result


def _row_instant(line: str) -> datetime | None:
    try:
        row = json.loads(line)
        value = row.get("created_at") if isinstance(row, dict) else None
        instant = datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    if instant is None:
        return None
    return instant if instant.tzinfo else instant.replace(tzinfo=UTC)


def insert_by_instant(base: Sequence[str], added: Sequence[str]) -> list[str]:
    # why: the canonical-ledger check requires created_at order and the append-only check allows rows inserted between kept rows
    running = _EARLIEST
    prefix_latest: list[datetime] = []
    for line in base:
        running = _row_instant(line) or running
        prefix_latest.append(running)
    timed = sorted(
        ((instant, index, line) for index, line in enumerate(added) if (instant := _row_instant(line)) is not None),
        key=lambda item: (item[0], item[1]),
    )
    untimed = [line for line in added if _row_instant(line) is None]
    slots: dict[int, list[str]] = {}
    for instant, _index, line in timed:
        slots.setdefault(bisect_right(prefix_latest, instant), []).append(line)
    ordered: list[str] = []
    for position in range(len(base) + 1):
        ordered.extend(slots.get(position, []))
        if position < len(base):
            ordered.append(base[position])
    return ordered + untimed


def order_promoted_rows(runner: CmdRunner, worktree: Path) -> None:
    for name in CANONICAL_LEDGERS:
        relative = f"{LEDGER_PREFIX}{name}.jsonl"
        path = worktree / relative
        if not path.is_file():
            continue
        base = _checked(runner, ["git", "show", f"HEAD:{relative}"], worktree).splitlines()
        lines = path.read_text(encoding="utf-8").splitlines()
        if lines[: len(base)] != base:
            raise PromotionRefused(f"{relative}: promotion changed rows already on the base")
        ordered = insert_by_instant(base, lines[len(base) :])
        if ordered != lines:
            path.write_text("".join(f"{line}\n" for line in ordered), encoding="utf-8")


def _pull_request_body(outcome: PromotionOutcome, deleted: int) -> str:
    rows = sum(outcome.appended.values())
    return (
        f"Promotes {deleted} pending ledger fragment(s): {rows} row(s) appended "
        f"({', '.join(f'{k}={v}' for k, v in sorted(outcome.appended.items()))}), "
        f"{len(outcome.held)} held fragment(s) left pending.\n\n"
        "Each row was appended verbatim to the canonical ledgers under holon-knowledge/ledger/ and the promoted "
        "fragments were deleted. Opened by the harness post-merge promotion step; it never merges, enqueues or "
        "enables auto-merge: a maintainer merges this pull request through the normal checks."
    )


def _publish(runner: CmdRunner, repo: str, worktree: Path, outcome: PromotionOutcome, deleted: int, stamp: str) -> None:
    branch = f"{BRANCH_PREFIX}{stamp}"
    _checked(runner, ["git", "switch", "-c", branch], worktree)
    _checked(runner, ["git", "add", "--", LEDGER_PREFIX.rstrip("/")], worktree)
    _checked(runner, ["git", "commit", "-m", COMMIT_MESSAGE], worktree)
    _checked(runner, ["git", "push", "origin", f"HEAD:refs/heads/{branch}"], worktree)
    outcome.branch = branch
    url = _checked(
        runner,
        [
            "gh",
            "pr",
            "create",
            "--repo",
            repo,
            "--base",
            "main",
            "--head",
            branch,
            "--title",
            PR_TITLE,
            "--body",
            _pull_request_body(outcome, deleted),
        ],
        worktree,
    )
    outcome.pr_url = url.strip().splitlines()[-1] if url.strip() else ""


def _promote_in_worktree(
    runner: CmdRunner, repo: str, worktree: Path, outcome: PromotionOutcome, *, apply: bool, force: bool, stamp: str
) -> None:
    result = _promote_in(runner, worktree, force)
    order_promoted_rows(runner, worktree)
    appended = result.get("appended")
    outcome.appended = {str(k): int(v) for k, v in appended.items()} if isinstance(appended, dict) else {}
    held = result.get("held")
    outcome.held = [str(item) for item in held] if isinstance(held, list) else []
    deleted = result.get("deleted")
    deleted_count = len(deleted) if isinstance(deleted, list) else 0
    tracked = _checked(runner, ["git", "diff", "--no-renames", "--name-only", "-z", "HEAD"], worktree)
    untracked = _checked(runner, ["git", "ls-files", "--others", "--exclude-standard", "-z"], worktree)
    paths = changed_paths(tracked, untracked)
    if not paths:
        outcome.status = "skipped"
        outcome.detail = f"nothing to promote (root intents {result.get('root_intents')}/{result.get('every')})"
        return
    outside = paths_outside_ledger(paths)
    if outside:
        raise PromotionRefused(f"promotion changed paths outside {LEDGER_PREFIX}: {', '.join(sorted(outside))}")
    if not apply:
        outcome.status = "would-promote"
        outcome.detail = f"{deleted_count} fragment(s), {len(paths)} ledger path(s) changed; dry run"
        return
    _publish(runner, repo, worktree, outcome, deleted_count, stamp)
    outcome.status = "promoted"
    outcome.detail = f"{deleted_count} fragment(s) on {outcome.branch}"


def promote_repo(
    root: Path,
    repo: str,
    *,
    apply: bool = False,
    force: bool = False,
    runner: CmdRunner = run_cmd,
    stamp: str | None = None,
) -> PromotionOutcome:
    name = repo.rsplit("/", 1)[-1]
    outcome = PromotionOutcome(repo, "skipped")
    bare_repo = root / "apps" / name
    worktree = root / ".subagent" / f"ledger-promote-{name}"
    created = False
    try:
        if not bare_repo.is_dir():
            raise PromotionRefused(f"{bare_repo} is not a checked-out target repository")
        heads = open_promotion_heads(runner, repo, root)
        if heads:
            outcome.detail = f"open promotion pull request head {heads[0]}"
            return outcome
        _checked(
            runner,
            ["git", "-C", str(bare_repo), "fetch", "--no-write-fetch-head", "origin", MAIN_REFSPEC],
            root,
        )
        outcome.pending_fragments = pending_fragment_count(runner, bare_repo)
        if outcome.pending_fragments == 0:
            outcome.detail = "no pending fragments on origin/main"
            return outcome
        if worktree.exists():
            raise PromotionRefused(f"throwaway worktree {worktree} already exists; another run may hold it")
        worktree.parent.mkdir(parents=True, exist_ok=True)
        _checked(
            runner, ["git", "-C", str(bare_repo), "worktree", "add", "--detach", str(worktree), "origin/main"], root
        )
        created = True
        branch_stamp = stamp or harness_shell.utc_now().strftime(BRANCH_STAMP_FORMAT)
        _promote_in_worktree(runner, repo, worktree, outcome, apply=apply, force=force, stamp=branch_stamp)
    except PromotionRefused as refusal:
        outcome.status = "failed"
        outcome.detail = str(refusal)
    finally:
        if created:
            runner(["git", "-C", str(bare_repo), "worktree", "remove", "--force", str(worktree)], root)
            if worktree.exists():
                shutil.rmtree(worktree, ignore_errors=True)
            runner(["git", "-C", str(bare_repo), "worktree", "prune"], root)
    return outcome


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Promote pending ledger fragments of the target repositories.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--repo", action="append", dest="repos", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None, *, runner: CmdRunner = run_cmd) -> int:
    args = build_parser().parse_args(argv)
    repos = tuple(args.repos) if args.repos else DEFAULT_REPOS
    outcomes = [
        promote_repo(args.root.resolve(), repo, apply=not args.dry_run, force=args.force, runner=runner)
        for repo in repos
    ]
    if args.json:
        print(json.dumps([outcome.__dict__ for outcome in outcomes]))
    else:
        for outcome in outcomes:
            print(outcome.line())
    return 1 if any(outcome.failed for outcome in outcomes) else 0


if __name__ == "__main__":
    sys.exit(main())
