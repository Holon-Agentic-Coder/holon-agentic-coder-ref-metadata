from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import project_cards

HARNESS_REPO = "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata"
PR_FIELDS = "number,title,isDraft,mergeable,mergeStateStatus,statusCheckRollup"
PASSING_CONCLUSIONS = frozenset({"SUCCESS", "NEUTRAL", "SKIPPED"})


@dataclass(frozen=True)
class DraftPr:
    number: int
    title: str
    detail: str


def _check_passed(check: object) -> bool:
    if not isinstance(check, dict):
        return False
    kind = check.get("__typename")
    if kind == "CheckRun" or (kind is None and "status" in check):
        return check.get("status") == "COMPLETED" and check.get("conclusion") in PASSING_CONCLUSIONS
    if kind == "StatusContext" or (kind is None and "state" in check):
        return check.get("state") == "SUCCESS"
    return False


def _is_green_draft(pr: object) -> bool:
    if not isinstance(pr, dict):
        return False
    if pr.get("isDraft") is not True or pr.get("mergeable") != "MERGEABLE":
        return False
    checks = pr.get("statusCheckRollup")
    return isinstance(checks, list) and bool(checks) and all(_check_passed(check) for check in checks)


def _draft_pr(pr: dict[str, Any]) -> DraftPr:
    checks = pr["statusCheckRollup"]
    state = pr.get("mergeStateStatus") or "unknown"
    detail = f"mergeStateStatus={state}, {len(checks)} checks passed"
    return DraftPr(number=int(pr["number"]), title=str(pr.get("title") or ""), detail=detail)


def green_draft_prs(gh: project_cards.GhRunner = project_cards.run_gh) -> list[DraftPr]:
    raw = gh(["pr", "list", "--repo", HARNESS_REPO, "--state", "open", "--json", PR_FIELDS])
    payload = json.loads(raw)
    if not isinstance(payload, list):
        raise ValueError(f"expected list of PRs from gh pr list, got {type(payload).__name__}")
    return [_draft_pr(pr) for pr in payload if _is_green_draft(pr)]
