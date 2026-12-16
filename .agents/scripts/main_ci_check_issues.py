from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import batch_ledger
import project_cards
from main_ci_check_model import BREAKING_MARKER, CommitCi, MainCiVerdict, MergedPr
from project_cards import GhRunner

P0_LABEL = "priority:P0"
BUG_LABEL = "bug"
P0_PRIORITY = "P0"
ISSUE_LIST_LIMIT = "200"
ISSUE_FIELDS = "number,title,body,labels,url,comments"


@dataclass(frozen=True)
class MainRedIssue:
    ref: project_cards.IssueRef
    url: str
    created: bool


def names_repo(text: str, repo: str) -> bool:
    name = repo.rsplit("/", 1)[-1]
    return repo in text or re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None


def breaking_sha(verdict: MainCiVerdict) -> str:
    return verdict.head.sha if verdict.breaking is None else verdict.breaking.sha


def culprit_text(repo: str, verdict: MainCiVerdict) -> str:
    if verdict.breaking is None:
        return "main was already red before the sweep"
    return f"PR #{verdict.breaking.number} (https://github.com/{repo}/pull/{verdict.breaking.number})"


def evidence_line(repo: str, verdict: MainCiVerdict, numbers: Sequence[int]) -> str:
    sweep = ", ".join(f"#{number}" for number in numbers)
    return (
        f"main_ci_check: `{repo}` head `{verdict.head.sha}` red on {', '.join(verdict.head.failing)}; "
        f"{culprit_text(repo, verdict)}; sweep {sweep}."
    )


def issue_notes(repo: str, verdict: MainCiVerdict, numbers: Sequence[int]) -> str:
    sweep = ", ".join(f"#{number}" for number in numbers)
    return (
        f"Found by the post-pr-merge main CI check on `{repo}`.\n\n"
        f"- Merged head: `{verdict.head.sha}`\n"
        f"- Failing jobs: {', '.join(verdict.head.failing)}\n"
        f"- First red: {culprit_text(repo, verdict)}\n"
        f"- Sweep: {sweep}\n"
        f"- {BREAKING_MARKER} {breaking_sha(verdict)}\n\n"
        f"Hold new flow launches on `{repo}` until this is fixed; fix it with a flow off current `origin/main`.\n\n"
        "## Acceptance\n\n- [ ] Main CI is green on the fixed head.\n"
    )


def issue_title(repo: str, verdict: MainCiVerdict) -> str:
    name = repo.rsplit("/", 1)[-1]
    culprit = (
        "already red before the sweep"
        if verdict.base_red or verdict.breaking is None
        else f"red after PR #{verdict.breaking.number}"
    )
    return f"{name} main {culprit}: {', '.join(verdict.head.failing)}"


def open_issues(gh: GhRunner, repo: str) -> list[dict[str, object]]:
    raw = gh(["issue", "list", "--repo", repo, "--state", "open", "--limit", ISSUE_LIST_LIMIT, "--json", ISSUE_FIELDS])
    parsed = json.loads(raw or "[]")
    return [item for item in parsed if isinstance(item, dict)] if isinstance(parsed, list) else []


def _issue_text(issue: dict[str, object]) -> str:
    comments = issue.get("comments")
    comment_text = (
        "\n".join(str(c.get("body") or "") for c in comments if isinstance(c, dict))
        if isinstance(comments, list)
        else ""
    )
    return f"{issue.get('title') or ''}\n{issue.get('body') or ''}\n{comment_text}"


def _is_p0(issue: dict[str, object]) -> bool:
    labels = issue.get("labels")
    return isinstance(labels, list) and any(
        isinstance(label, dict) and label.get("name") == P0_LABEL for label in labels
    )


def matching_issue(issues: Sequence[dict[str, object]], repo: str, verdict: MainCiVerdict) -> dict[str, object] | None:
    marker = f"{BREAKING_MARKER} {breaking_sha(verdict)}"
    for issue in issues:
        if marker in _issue_text(issue):
            return issue
    for issue in issues:
        text = _issue_text(issue)
        if _is_p0(issue) and names_repo(text, repo) and all(job in text for job in verdict.head.failing):
            return issue
    return None


def known_issue(issues: Sequence[dict[str, object]], reference: str, repo: str) -> dict[str, object]:
    ref = project_cards.parse_issue_ref(reference if "#" in reference else f"{repo.rsplit('/', 1)[-1]}#{reference}")
    for issue in issues:
        if issue.get("number") == ref.number:
            return issue
    raise SystemExit(f"main_ci_check: --known-issue {reference} is not an open issue of {repo}")


def _ref_of(issue: dict[str, object], repo: str) -> project_cards.IssueRef:
    owner, _, name = repo.rpartition("/")
    return project_cards.IssueRef(name, int(str(issue["number"])), owner or project_cards.DEFAULT_OWNER)


def append_evidence(
    gh: GhRunner, issue: dict[str, object], repo: str, verdict: MainCiVerdict, numbers: Sequence[int]
) -> None:
    if verdict.head.sha in _issue_text(issue):
        return
    project_cards.comment_on_issue(gh, _ref_of(issue, repo), evidence_line(repo, verdict, numbers))


def file_issue(gh: GhRunner, repo: str, verdict: MainCiVerdict, numbers: Sequence[int]) -> MainRedIssue:
    ref, url = project_cards.create_ready_card(
        gh,
        repo,
        issue_title(repo, verdict),
        issue_notes(repo, verdict, numbers),
        [BUG_LABEL, P0_LABEL],
        P0_PRIORITY,
    )
    return MainRedIssue(ref, url, True)


def log_issue(
    gh: GhRunner, repo: str, verdict: MainCiVerdict, numbers: Sequence[int], known: str | None = None
) -> MainRedIssue:
    issues = open_issues(gh, repo)
    existing = known_issue(issues, known, repo) if known else matching_issue(issues, repo, verdict)
    if existing is None:
        return file_issue(gh, repo, verdict, numbers)
    append_evidence(gh, existing, repo, verdict, numbers)
    return MainRedIssue(_ref_of(existing, repo), str(existing.get("url") or ""), False)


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
