from __future__ import annotations

import re
from collections.abc import Mapping

DEFAULT_PR_REPO = "Holon-Agentic-Coder/holon-agentic-coder"
REPO_SHORTS: Mapping[str, str] = {
    "hac": DEFAULT_PR_REPO,
    "coh": "Holon-Agentic-Coder/holon-coherence",
    "meta": "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
}
PR_REASON = re.compile(r"delivered by PR\s*#(\d+)", re.IGNORECASE)
PR_CITATION = re.compile(r"delivered by (?:PR\s*)?(hac|coh|meta)#(\d+)", re.IGNORECASE)
FOLLOWUP_REASONS: Mapping[str, str] = {
    "needs maintainer decision": "maintainer decision",
    "post-merge measurement": "post-merge measurement",
}
FOLLOWUP_REASON = re.compile(r"^(needs maintainer decision|post-merge measurement):\s*\S", re.IGNORECASE)


def pr_number_for_exclusion(entry: Mapping[str, object]) -> int | None:
    pr_value = entry.get("pr")
    if isinstance(pr_value, int) and not isinstance(pr_value, bool):
        return pr_value
    reason = str(entry.get("reason") or "")
    if cited := PR_CITATION.search(reason):
        return int(cited.group(2))
    match = PR_REASON.search(reason)
    return int(match.group(1)) if match else None


def pr_repo_for_exclusion(entry: Mapping[str, object]) -> str:
    if cited := PR_CITATION.search(str(entry.get("reason") or "")):
        return REPO_SHORTS[cited.group(1).lower()]
    return str(entry.get("repo") or DEFAULT_PR_REPO)


def followup_kind(entry: Mapping[str, object]) -> str | None:
    found = FOLLOWUP_REASON.match(str(entry.get("reason") or "").strip())
    return found.group(1).lower() if found else None


def followup_comment_problem(kind: str, comments: list[str] | None) -> str | None:
    if comments is None:
        return f"issue comments could not be read, so the request for a {FOLLOWUP_REASONS[kind]} cannot be checked"
    if any(kind in comment.lower() for comment in comments):
        return None
    return f"the issue carries no comment asking for it; post one that says '{kind}: <what>'"


def followup_exclusion_result(
    item: str, entry: Mapping[str, object], kind: str, comments: list[str] | None
) -> tuple[str | None, str | None]:
    if problem := followup_comment_problem(kind, comments):
        return problem, None
    reason = str(entry.get("reason") or "").strip()
    return None, f"excluded ({kind}; the PR must say Refs, not Closes): {item} -- {reason}"
