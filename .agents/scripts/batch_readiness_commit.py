#!/usr/bin/env python3
from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import batch_ledger
import stamp
from harness_shell import git

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(__file__).resolve().parent
RELATIVE = str(batch_ledger.RELATIVE_LEDGER)

CommitFn = Callable[[Path, str, str], None]
OpenPrFn = Callable[[Path, str, str, str], str]


class NotAppendOnly(RuntimeError):
    pass


def committed_text(root: Path) -> str:
    done = git(root, "show", f"HEAD:{RELATIVE}", check=False)
    return done.stdout if done.returncode == 0 else ""


def appended_text(root: Path) -> str:
    working = (root / RELATIVE).read_text(encoding="utf-8") if (root / RELATIVE).exists() else ""
    committed = committed_text(root)
    if not working.startswith(committed):
        raise NotAppendOnly(f"{RELATIVE} changed other than by appended rows; settle it by hand")
    return working[len(committed) :]


def default_commit(worktree: Path, message: str, relative: str) -> None:
    subprocess.run(
        [sys.executable, str(SCRIPTS / "install_git_hooks.py")], cwd=worktree, check=True, capture_output=True
    )
    subprocess.run(
        ["uv", "run", "python", ".agents/scripts/harness_commit.py", message, relative],
        cwd=worktree,
        check=True,
        capture_output=True,
        text=True,
    )


def default_open_pr(worktree: Path, branch: str, title: str, body: str) -> str:
    done = subprocess.run(
        ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body", body],
        cwd=worktree,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip().splitlines()[-1]


def restore_checkout(root: Path, landed: str) -> str:
    path = root / RELATIVE
    working = path.read_text(encoding="utf-8")
    committed = committed_text(root)
    if working == committed + landed:
        git(root, "checkout", "--", RELATIVE)
        return "restored"
    if working.startswith(committed + landed):
        path.write_text(committed + working[len(committed + landed) :], encoding="utf-8")
        return "restored; rows appended meanwhile kept"
    return "left as is; the file changed during the run"


def new_rows(worktree: Path, rows: Sequence[str]) -> list[str]:
    present = set((worktree / RELATIVE).read_text(encoding="utf-8").splitlines())
    return [row for row in rows if row not in present]


def settle(
    root: Path = ROOT,
    *,
    commit: CommitFn = default_commit,
    open_pr: OpenPrFn = default_open_pr,
    dry_run: bool = False,
) -> int:
    root = Path(root)
    try:
        appended = appended_text(root)
    except NotAppendOnly as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1
    rows = [line for line in appended.splitlines() if line.strip()]
    if not rows:
        print("batch-readiness ledger clean: nothing to commit")
        return 0
    if dry_run:
        print(f"would commit {len(rows)} batch-readiness row(s)")
        return 0
    label = stamp.current_stamp().replace("-", "").replace(":", "")
    branch, worktree = f"harness/batch-readiness-rows-{label}", root / ".subagent" / f"harness-batch-rows-{label}"
    git(root, "fetch", "origin", "main", check=True)
    git(root, "worktree", "add", "-q", "-b", branch, str(worktree), "origin/main", check=True)
    fresh = new_rows(worktree, rows)
    if fresh:
        path = worktree / RELATIVE
        existing = path.read_text(encoding="utf-8")
        path.write_text(existing + ("" if existing.endswith("\n") or not existing else "\n") + "\n".join(fresh) + "\n")
        message = f"docs(ledger): {len(fresh)} batch-readiness row(s) appended by post-merge runs"
        commit(worktree, message, RELATIVE)
        git(worktree, "push", "-q", "-u", "origin", branch, check=False)
        url = open_pr(
            worktree, branch, message, f"{message}.\n\n🤖 Generated with [Claude Code](https://claude.com/claude-code)"
        )
        print(f"COMMITTED {len(fresh)} row(s) on {branch}: {url}")
    outcome = restore_checkout(root, appended)
    git(root, "worktree", "remove", "--force", str(worktree), check=False)
    if not fresh:
        git(root, "branch", "-D", branch, check=False)
    print(f"checkout ledger {outcome}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="batch_readiness_commit.py")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    return settle(args.root, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
