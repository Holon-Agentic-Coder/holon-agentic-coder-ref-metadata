from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import project_cards
import slow_flows
from board_dependencies import ALIASES
from unblock_cards_and_pr_facts import BlockedCard, OpenPullRequest, Report, collect
from unblock_cards_and_pr_flows import Flow, read_host
from unblock_cards_and_pr_limits import Inspector, mark_limits


def short_ref(text: str) -> str:
    for short, repository in sorted(ALIASES.items(), key=lambda pair: -len(pair[1])):
        text = text.replace(f"{repository}#", f"{short}#")
    return text


def flow_text(flow: Flow) -> str:
    state = "live" if flow.live else "not live"
    runner = f"{flow.agent or 'agent not recorded'} / {flow.model or 'model not recorded'}"
    limit = f"; {flow.limit}" if flow.limit else ""
    return f"{flow.slug} {state}; stage {flow.stage}; {runner}; status {flow.status}{limit}"


def card_lines(card: BlockedCard) -> list[str]:
    lines = [f"### {card.ref} [{card.priority or 'no priority'}] {card.title}", "", card.url, ""]
    for blocker in card.blockers:
        pulls = ", ".join(blocker.pull_requests) or "no open PR"
        lines.append(f"- Blocked by {blocker.ref} ({blocker.column}; {pulls}) {blocker.title}".rstrip())
    if not card.blockers:
        lines.append("- Blocked by: no open issue")
    lines.extend(
        f"- Live flow of {blocker.ref}: {flow_text(blocker.live_flow)}"
        for blocker in card.blockers
        if blocker.live_flow
    )
    if card.live_flow:
        lines.append(f"- Live flow of this card: {flow_text(card.live_flow)}")
    lines.extend(f"- Blocked section: {line}" for line in card.blocked_lines)
    if not card.blocked_lines:
        lines.append("- Blocked section: no live line")
    lines.append(f"- Open PR of this card: {', '.join(card.pull_requests) or 'none'}")
    return [*lines, ""]


def pull_request_lines(pull: OpenPullRequest) -> list[str]:
    ready = "yes" if pull.ready_to_merge else "no"
    lines = [
        f"### {pull.ref} [{pull.priority or 'no priority'}] {pull.title}",
        "",
        pull.url,
        "",
        f"- Card: {', '.join(pull.cards) or 'none found'}",
        f"- {'Draft' if pull.draft else 'Ready for review'}; CI: {pull.ci}; merge: {pull.mergeable}; "
        f"ready to merge: {ready}",
    ]
    flow = pull.flow
    if flow is None:
        lines.append("- Flow: none found on this host")
    else:
        lines.append(f"- Flow: {flow_text(flow)}")
        if not flow.live:
            lines.append(f"- Last halt line: {flow.halt_line or 'cause not recorded'}")
            lines.append(f"- Flow log: {flow.log_path or 'not recorded'}")
    if pull.unresolved_conversations:
        lines.append(f"- Unresolved review conversations: {pull.unresolved_conversations}")
    lines.append(f"- Open dependencies: {', '.join(pull.open_dependencies) or 'none'}")
    return [*lines, ""]


def render_report(report: Report) -> str:
    lines = [f"Note: {note}" for note in report.notes]
    lines.extend([f"## Blocked cards ({len(report.cards)})", ""])
    for card in report.cards:
        lines.extend(card_lines(card))
    lines.extend([f"## Open pull requests ({len(report.pull_requests)})", ""])
    for pull in report.pull_requests:
        lines.extend(pull_request_lines(pull))
    lines.extend([f"## Live flows with no open pull request ({len(report.flows_without_pull_request)})", ""])
    lines.extend(f"- {entry.issue}: {flow_text(entry.flow)}" for entry in report.flows_without_pull_request)
    lines.extend(["", f"## Mismatches ({len(report.mismatches)})", ""])
    lines.extend(f"- {mismatch.ref}: {mismatch.detail}" for mismatch in report.mismatches)
    return short_ref("\n".join(lines).rstrip())


def main(argv: list[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Facts on blocked cards and open pull requests; read-only.")
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[4]), help="Harness root.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    args = parser.parse_args(argv)
    try:
        root = Path(args.repo_root).resolve()
        inspector = Inspector(gh, root / slow_flows.REGISTER)
        report = mark_limits(collect(gh, read_host(root)), inspector, datetime.now(UTC))
    except RuntimeError as failure:
        print(f"unblock-cards-and-pr: facts not collected: {failure}", file=sys.stderr)
        return 2
    print(json.dumps(report.as_dict(), indent=2) if args.json else render_report(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
