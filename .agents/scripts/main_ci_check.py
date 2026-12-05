#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import batch_ledger  # noqa: E402
import new_bean  # noqa: E402
import stamp  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FAIL_CONCLUSIONS = frozenset({"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"})
DEFAULT_TIMEOUT_SECONDS = 900
POLL_SECONDS = 30
GREEN, RED, PENDING = "green", "red", "pending"
CLOSED_STATUS = re.compile(r"^status:\s*(completed|scrapped)\s*$", re.MULTILINE)
CRITICAL_PRIORITY = re.compile(r"^priority:\s*critical\s*$", re.MULTILINE)
NEXT_SECTION = re.compile(r"\n## ")
BREAKING_MARKER = "Breaking commit:"

Api = Callable[[str], Any]


@dataclass(frozen=True)
class MergedPr:
    number: int
    sha: str
    merged_at: str
    head: str = ""


@dataclass(frozen=True)
class CommitCi:
    sha: str
    state: str
    failing: tuple[str, ...]


@dataclass(frozen=True)
class MainCiVerdict:
    state: str
    head: CommitCi
    breaking: MergedPr | None = None
    base_red: bool = False


def gh_api(path: str) -> Any:
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def merged_prs(api: Api, repo: str, numbers: Sequence[int]) -> list[MergedPr]:
    found = []
    for number in numbers:
        data = api(f"repos/{repo}/pulls/{number}")
        if not data.get("merged_at") or not data.get("merge_commit_sha"):
            raise SystemExit(f"main_ci_check: PR #{number} on {repo} is not merged")
        head = (data.get("head") or {}).get("sha") or ""
        found.append(MergedPr(number, data["merge_commit_sha"], data["merged_at"], head))
    return sorted(found, key=lambda pr: pr.merged_at)


def classify(check_runs: Sequence[dict[str, Any]]) -> tuple[str, tuple[str, ...]]:
    failing = tuple(sorted({run["name"] for run in check_runs if (run.get("conclusion") or "") in FAIL_CONCLUSIONS}))
    if failing:
        return RED, failing
    if not check_runs or any(run.get("status") != "completed" for run in check_runs):
        return PENDING, ()
    return GREEN, ()


def commit_ci(api: Api, repo: str, sha: str) -> CommitCi:
    runs = api(f"repos/{repo}/commits/{sha}/check-runs?per_page=100").get("check_runs") or []
    state, failing = classify(runs)
    return CommitCi(sha, state, failing)


def settled_ci(
    api: Api,
    repo: str,
    sha: str,
    timeout: float,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> CommitCi:
    deadline = clock() + timeout
    while True:
        result = commit_ci(api, repo, sha)
        if result.state != PENDING or clock() >= deadline:
            return result
        sleep(POLL_SECONDS)


def parent_sha(api: Api, repo: str, sha: str) -> str:
    return api(f"repos/{repo}/commits/{sha}")["parents"][0]["sha"]


def verify(api: Api, repo: str, numbers: Sequence[int], timeout: float, **waits: Any) -> MainCiVerdict:
    return verify_sweep(api, repo, merged_prs(api, repo, numbers), timeout, **waits)


def verify_sweep(api: Api, repo: str, sweep: Sequence[MergedPr], timeout: float, **waits: Any) -> MainCiVerdict:
    head = settled_ci(api, repo, sweep[-1].sha, timeout, **waits)
    if head.state != RED:
        return MainCiVerdict(head.state, head)
    base = settled_ci(api, repo, parent_sha(api, repo, sweep[0].sha), timeout, **waits)
    if base.state == RED and set(head.failing) <= set(base.failing):
        return MainCiVerdict(RED, head, base_red=True)
    for merged in sweep:
        if settled_ci(api, repo, merged.sha, timeout, **waits).state == RED:
            return MainCiVerdict(RED, head, breaking=merged)
    return MainCiVerdict(RED, head, breaking=sweep[-1])


def open_beans(beans_directory: Path) -> list[tuple[Path, str]]:
    beans = [
        (path, path.read_text(encoding="utf-8")) for path in sorted(beans_directory.glob(f"{new_bean.PREFIX}-*.md"))
    ]
    return [(path, text) for path, text in beans if not CLOSED_STATUS.search(text)]


def names_repo(text: str, repo: str) -> bool:
    name = repo.rsplit("/", 1)[-1]
    return repo in text or re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def matching_bean(beans_directory: Path, repo: str, verdict: MainCiVerdict) -> Path | None:
    beans = open_beans(beans_directory)
    marker = f"{BREAKING_MARKER} {breaking_sha(verdict)}"
    for path, text in beans:
        if marker in text:
            return path
    for path, text in beans:
        if (
            CRITICAL_PRIORITY.search(text)
            and names_repo(text, repo)
            and all(job in text for job in verdict.head.failing)
        ):
            return path
    return None


def known_bean(beans_directory: Path, bean_id: str) -> Path:
    number = bean_id.zfill(4) if bean_id.isdigit() else bean_id
    matches = sorted(beans_directory.glob(f"{new_bean.PREFIX}-{number}--*.md"))
    if len(matches) != 1:
        raise SystemExit(f"main_ci_check: --known-bean {bean_id} matches {len(matches)} bean files")
    return matches[0]


def evidence_line(repo: str, verdict: MainCiVerdict, numbers: Sequence[int], when: str) -> str:
    sweep = ", ".join(f"#{number}" for number in numbers)
    return (
        f"- main_ci_check {when}: `{repo}` head `{verdict.head.sha}` red on {', '.join(verdict.head.failing)}; "
        f"{culprit_text(repo, verdict)}; sweep {sweep}.\n"
    )


def append_evidence(path: Path, repo: str, verdict: MainCiVerdict, numbers: Sequence[int]) -> None:
    text = path.read_text(encoding="utf-8")
    if verdict.head.sha in text:
        return
    when = stamp.current_stamp()
    notes = text.find("## Notes\n")
    following = NEXT_SECTION.search(text, notes + 1) if notes >= 0 else None
    cut = following.start() if following else len(text)
    line = evidence_line(repo, verdict, numbers, when)
    path.write_text(f"{text[:cut].rstrip()}\n\n{line}{text[cut:]}", encoding="utf-8")
    stamp.set_frontmatter_stamp(path, "updated_at", when)


def breaking_sha(verdict: MainCiVerdict) -> str:
    return verdict.head.sha if verdict.breaking is None else verdict.breaking.sha


def culprit_text(repo: str, verdict: MainCiVerdict) -> str:
    if verdict.breaking is None:
        return "main was already red before the sweep"
    return f"PR #{verdict.breaking.number} (https://github.com/{repo}/pull/{verdict.breaking.number})"


def bean_notes(repo: str, verdict: MainCiVerdict, numbers: Sequence[int]) -> str:
    sweep = ", ".join(f"#{number}" for number in numbers)
    return (
        f"Found by the post-pr-merge main CI check on `{repo}`.\n\n"
        f"- Merged head: `{verdict.head.sha}`\n"
        f"- Failing jobs: {', '.join(verdict.head.failing)}\n"
        f"- First red: {culprit_text(repo, verdict)}\n"
        f"- Sweep: {sweep}\n"
        f"- {BREAKING_MARKER} {breaking_sha(verdict)}\n\n"
        f"Hold new flow launches on `{repo}` until this is fixed; fix it with a flow off current `origin/main`.\n"
    )


def log_bean(
    repo_root: Path, repo: str, verdict: MainCiVerdict, numbers: Sequence[int], known: str | None = None
) -> Path:
    beans_directory = repo_root / ".beans"
    existing = known_bean(beans_directory, known) if known else matching_bean(beans_directory, repo, verdict)
    if existing is not None:
        append_evidence(existing, repo, verdict, numbers)
        return existing
    name = repo.rsplit("/", 1)[-1]
    culprit = "already red before the sweep" if verdict.base_red else f"red after PR #{verdict.breaking.number}"
    title = f"{name} main {culprit}: {', '.join(verdict.head.failing)}"
    path = new_bean.create_bean(repo_root, title.replace('"', "'"), "bug", "critical", ["main-red", "post-merge"])
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("## Notes\n", f"## Notes\n\n{bean_notes(repo, verdict, numbers)}", 1), encoding="utf-8"
    )
    return path


def warn_unrecorded_batch(repo_root: Path, repo: str, sweep: Sequence[MergedPr]) -> None:
    if len(sweep) < 2:
        return
    heads = {merged.number: merged.head for merged in sweep}
    if batch_ledger.sweep_recorded(batch_ledger.ledger_path(repo_root), repo, heads):
        return
    numbers = " ".join(f"#{merged.number}" for merged in sweep)
    print(
        f"WARN: no BATCH READY verdict recorded for sweep {numbers} on {repo} in {batch_ledger.RELATIVE_LEDGER}; "
        "the combined check for this merge sweep cannot be audited"
    )


def main(argv: list[str] | None = None, api: Api = gh_api, repo_root: Path = ROOT, **waits: Any) -> int:
    parser = argparse.ArgumentParser(description="Verify main CI on the merged head of a post-merge sweep.")
    parser.add_argument("--repo", required=True, help="owner/name of the target repository.")
    parser.add_argument("--pr", type=int, action="append", required=True, help="Merged PR number (repeat for a sweep).")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS, help="Seconds to wait per commit.")
    parser.add_argument("--known-bean", help="Bean id that already tracks this red main; evidence is appended there.")
    args = parser.parse_args(argv)
    if args.known_bean:
        known_bean(repo_root / ".beans", args.known_bean)
    sweep = merged_prs(api, args.repo, args.pr)
    verdict = verify_sweep(api, args.repo, sweep, args.timeout, **waits)
    short = verdict.head.sha[:8]
    if verdict.state == GREEN:
        print(f"MAIN GREEN: {args.repo} `{short}`")
        warn_unrecorded_batch(repo_root, args.repo, sweep)
        return 0
    if verdict.state == PENDING:
        print(
            f"main CI not confirmed: {args.repo} `{short}` still pending after {int(args.timeout)} s; re-run the check"
        )
        return 2
    bean = log_bean(repo_root, args.repo, verdict, args.pr, args.known_bean)
    culprit = "origin/main was already red" if verdict.base_red else f"first red at PR #{verdict.breaking.number}"
    print(f"MAIN RED: {args.repo} `{short}` failing {', '.join(verdict.head.failing)}; {culprit}; bean {bean.name}")
    print(f"HOLD LAUNCHES: {args.repo} until {bean.name} is fixed")
    warn_unrecorded_batch(repo_root, args.repo, sweep)
    return 1


if __name__ == "__main__":
    sys.exit(main())
