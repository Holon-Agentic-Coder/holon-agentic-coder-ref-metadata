from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path

import independent_check
import slow_flows
from unblock_cards_and_pr_facts import BlockedCard, Blocker, FlowWithoutPullRequest, OpenPullRequest, Report
from unblock_cards_and_pr_flows import Flow


@dataclass(frozen=True)
class Inspector:
    gh: slow_flows.GhRunner
    register: Path


def _marked(inspector: Inspector, flow: Flow | None, cards: Sequence[str], now: datetime) -> Flow | None:
    if flow is None or flow.status in independent_check.FINISHED_STATUSES:
        return flow
    return replace(
        flow, limit=slow_flows.slow_note(inspector.gh, flow.slug, flow.log_path, cards, now, inspector.register)
    )


def _pull(inspector: Inspector, pull: OpenPullRequest, now: datetime) -> OpenPullRequest:
    if pull.ready_to_merge:
        return pull
    cards = [card.split()[0] for card in pull.cards]
    return replace(pull, flow=_marked(inspector, pull.flow, cards, now))


def _blocker(inspector: Inspector, blocker: Blocker, now: datetime) -> Blocker:
    return replace(blocker, live_flow=_marked(inspector, blocker.live_flow, [blocker.ref], now))


def _card(inspector: Inspector, card: BlockedCard, now: datetime) -> BlockedCard:
    blockers = tuple(_blocker(inspector, blocker, now) for blocker in card.blockers)
    return replace(card, blockers=blockers, live_flow=_marked(inspector, card.live_flow, [card.ref], now))


def _without_pull(inspector: Inspector, entry: FlowWithoutPullRequest, now: datetime) -> FlowWithoutPullRequest:
    flow = _marked(inspector, entry.flow, [entry.issue], now)
    return replace(entry, flow=flow or entry.flow)


def mark_limits(report: Report, inspector: Inspector, now: datetime) -> Report:
    return replace(
        report,
        cards=tuple(_card(inspector, card, now) for card in report.cards),
        pull_requests=tuple(_pull(inspector, pull, now) for pull in report.pull_requests),
        flows_without_pull_request=tuple(
            _without_pull(inspector, entry, now) for entry in report.flows_without_pull_request
        ),
    )
