from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

import batch_ledger
import new_bean
import stamp
from main_ci_check_model import (
    BREAKING_MARKER,
    CLOSED_STATUS,
    CRITICAL_PRIORITY,
    NEXT_SECTION,
    CommitCi,
    MainCiVerdict,
    MergedPr,
)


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
    culprit = (
        "already red before the sweep"
        if verdict.base_red or verdict.breaking is None
        else f"red after PR #{verdict.breaking.number}"
    )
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
    uncovered = batch_ledger.uncovered_prs(batch_ledger.ledger_path(repo_root), repo, heads)
    if not uncovered:
        return
    numbers = " ".join(f"#{merged.number}" for merged in sweep)
    missing = " ".join(f"#{number}" for number in uncovered)
    print(
        f"WARN: no BATCH READY verdict recorded for sweep {numbers} (uncovered: {missing}) on {repo} in "
        f"{batch_ledger.RELATIVE_LEDGER}; the combined check for this merge sweep cannot be audited"
    )


def capacity_cancelled_line(repo: str, head: CommitCi) -> str:
    jobs = ", ".join(
        f"{cancel.job_name} (run {cancel.run_id}, job {cancel.job_id})" for cancel in head.capacity_cancelled
    )
    run_ids = sorted({cancel.run_id for cancel in head.capacity_cancelled})
    reruns = "; ".join(f"gh run rerun {run_id} --repo {repo} --failed" for run_id in run_ids)
    return (
        f"MAIN CI CAPACITY-CANCELLED: {repo} `{head.sha[:8]}` not confirmed: {jobs} completed as cancelled before "
        f"getting a runner; re-run with `{reruns}`, then re-run the check"
    )
