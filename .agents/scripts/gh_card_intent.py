#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import timestamps
from gh_card_parse import Card as Card
from gh_card_parse import parse_card as parse_card
from launch_readiness_assumptions import assumption_schema_refusal
from launch_readiness_compatibility import compatibility_refusal
from launch_readiness_hygiene import (
    budget_headroom_refusal,
    harness_reference_refusal,
    slug_length_refusal,
)
from launch_readiness_paths import kept
from launch_readiness_reserved import reserved_refusals

PRIORITY_RANKS = {"p0": 0, "critical": 0, "p1": 1, "high": 1, "p2": 2, "normal": 2, "medium": 2, "p3": 3, "low": 3}
DONE_STATUSES = frozenset({"done", "completed", "closed"})
SELF_EXPLAINING_RULE = "Code is self-explaining: no docstrings and no comments except '# why:'."


class CardCompilationError(ValueError):
    pass


def compile_issue_intent(
    card_or_payload: Card | Mapping[str, Any], *, validate_static: bool = True, repo_dir: Path | None = None
) -> dict[str, Any]:
    card = card_or_payload if isinstance(card_or_payload, Card) else parse_card(card_or_payload)
    constraints = list(card.constraints)
    if not any("self-explaining" in c.lower() for c in constraints):
        constraints.append(SELF_EXPLAINING_RULE)
    ev_note = f"Predicted EV {card.predicted_ev}; " if card.predicted_ev is not None else ""
    intent: dict[str, Any] = {
        "slug": card.slug,
        "title": card.title,
        "target_branch": card.target_branch,
        "description": card.title,
        "goal": card.goal or f"Implement issue #{card.issue_number}: {card.title}. {SELF_EXPLAINING_RULE}",
        "rationale": card.rationale
        or f"{ev_note}{len(card.scope)} scope path(s) from GitHub issue #{card.issue_number}.",
        "scope": list(card.scope),
        "out_of_scope": list(card.out_of_scope),
        "acceptance_criteria": list(card.acceptance_criteria),
        "constraints": constraints,
        "issue_number": card.issue_number,
    }
    for k, v in (
        ("issue_url", card.url or None),
        ("predicted_ev", card.predicted_ev),
        ("parent_issue", card.parent_issue),
        ("sub_issues", list(card.sub_issues) or None),
    ):
        if v is not None:
            intent[k] = v
    if validate_static and (refusals := _static_intent_refusals(intent, card.repo, repo_dir)):
        raise CardCompilationError("\n".join(refusals))
    return intent


def _static_intent_refusals(intent: Mapping[str, object], repo: str, repo_dir: Path | None) -> list[str]:
    refusals: list[str] = []
    raw_scope = intent.get("scope")
    scope_paths = kept([str(s) for s in raw_scope] if isinstance(raw_scope, list) else [])
    if not scope_paths:
        refusals.append("Refused (scope): card must define at least one file path in Scope.")
    if not intent.get("acceptance_criteria"):
        refusals.append("Refused (acceptance): card must define at least one Acceptance item.")
    for check in (slug_length_refusal, harness_reference_refusal, compatibility_refusal, assumption_schema_refusal):
        if msg := check(intent):
            refusals.append(msg)
    if repo_dir is not None and (msg := budget_headroom_refusal(intent, repo_dir)):
        refusals.append(msg)
    if repo and "/" in repo:
        refusals.extend(reserved_refusals(repo, scope_paths))
    return refusals


def is_lease_active(card: Card, now: datetime) -> bool:
    if not card.host.strip() or not card.lease_until.strip():
        return False
    parsed = timestamps.parse_strict(card.lease_until.strip())
    return parsed is not None and parsed > now


def _held_paths(
    cards: Sequence[Card], now: datetime, open_pr_files: Mapping[int | str, Iterable[str]] | Iterable[str]
) -> set[str]:
    held: set[str] = set()
    for paths in open_pr_files.values() if isinstance(open_pr_files, Mapping) else (open_pr_files,):
        held |= kept(paths)
    for card in cards:
        status = card.status.strip().lower()
        if status == "in review" or (status == "in progress" and is_lease_active(card, now)):
            held |= kept(card.scope)
    return held


def _is_claimable_candidate(card: Card, now: datetime, status_by_num: Mapping[int, str], reclaim_expired: bool) -> bool:
    status = card.status.strip().lower()
    if not (status == "ready" or (reclaim_expired and status == "in progress" and not is_lease_active(card, now))):
        return False
    if not kept(card.scope) or any(status_by_num.get(b, "") not in DONE_STATUSES for b in card.blocked_by):
        return False
    return not any(status_by_num.get(s, "") not in DONE_STATUSES for s in card.sub_issues if s in status_by_num)


def select_claimable_cards(
    cards: Sequence[Card | Mapping[str, Any]],
    *,
    host: str,
    now: datetime | None = None,
    open_pr_files: Mapping[int | str, Iterable[str]] | Iterable[str] = (),
    max_cards: int = 1,
    reclaim_expired: bool = True,
) -> list[Card]:
    del host
    current = (now or datetime.now(UTC)).astimezone(UTC)
    parsed = [c if isinstance(c, Card) else parse_card(c) for c in cards]
    status_by_num = {c.issue_number: c.status.strip().lower() for c in parsed if c.issue_number}
    held = _held_paths(parsed, current, open_pr_files)
    candidates = [c for c in parsed if _is_claimable_candidate(c, current, status_by_num, reclaim_expired)]
    ordered = sorted(
        candidates,
        key=lambda c: (PRIORITY_RANKS.get(c.priority.strip().lower(), 4), -(c.predicted_ev or 0.0), c.issue_number),
    )
    selected: list[Card] = []
    for card in ordered:
        files = kept(card.scope)
        if not (files & held):
            selected.append(card)
            held |= files
            if len(selected) >= max_cards:
                break
    return selected


def build_claim_payload(card: Card, host: str, now: datetime, lease_seconds: int = 1800) -> dict[str, Any]:
    lease_until = (now.astimezone(UTC) + timedelta(seconds=lease_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "issue_number": card.issue_number,
        "item_id": card.item_id,
        "status": "In progress",
        "host": host,
        "lease_until": lease_until,
    }


def build_release_payload(card: Card, *, status: str = "Ready", halt_reason: str = "") -> dict[str, Any]:
    base: dict[str, Any] = {
        "issue_number": card.issue_number,
        "item_id": card.item_id,
        "status": status,
        "host": "",
        "lease_until": "",
    }
    return {**base, "halt_reason": halt_reason} if halt_reason else base


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile Project cards to intents and select disjoint work.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("compile", "select"):
        sp = sub.add_parser(name)
        sp.add_argument("--input", type=Path, required=True)
        if name == "compile":
            sp.add_argument("--out", type=Path, default=None)
            sp.add_argument("--repo-dir", type=Path, default=None)
        else:
            sp.add_argument("--host", required=True)
            sp.add_argument("--max-cards", type=int, default=1)
            sp.add_argument("--open-pr-files", type=Path, default=None)
    args = parser.parse_args(list(argv) if argv is not None else None)
    data = json.loads(args.input.read_text(encoding="utf-8"))
    if args.command == "compile":
        text = json.dumps(compile_issue_intent(data, repo_dir=args.repo_dir), indent=2) + "\n"
        args.out.write_text(text, encoding="utf-8") if args.out else sys.stdout.write(text)
        return 0
    pr_files = json.loads(args.open_pr_files.read_text(encoding="utf-8")) if args.open_pr_files else {}
    now = timestamps.utc_now()
    picked = select_claimable_cards(data, host=args.host, now=now, open_pr_files=pr_files, max_cards=args.max_cards)
    print(json.dumps([build_claim_payload(c, args.host, now) for c in picked], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
