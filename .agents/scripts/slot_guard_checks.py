from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import flow_stops
import harness_draft_prs
import linked_objects
import project_cards
import running_suites
import test_guard

SUITE_KEY = "suite "
BOARD_FAILURES = (RuntimeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError)


@dataclass(frozen=True)
class Finding:
    key: str
    text: str
    known_reason: bool = False
    stable: str = ""


def suite_findings() -> list[Finding]:
    try:
        suites = running_suites.running_suites(test_guard.process_table())
    except BOARD_FAILURES as failure:
        return [Finding("suite check", f"test runs: could not be checked: {type(failure).__name__}: {failure}")]
    return [Finding(f"{SUITE_KEY}{suite.pid}", suite.text()) for suite in suites]


def stop_findings(root: Path, gh: project_cards.GhRunner) -> list[Finding]:
    try:
        stops = flow_stops.undiagnosed(root, gh)
    except BOARD_FAILURES as failure:
        return [Finding("flow stops", f"flow stops: could not be checked: {type(failure).__name__}: {failure}")]
    return [Finding(f"stop {stop.card or stop.slug}", stop.mark()) for stop in stops]


def _pr_alert_finding(alert: harness_draft_prs.PrAlert) -> Finding:
    if alert.kind == "green-draft":
        return Finding(
            f"harness draft meta#{alert.number}",
            f"meta#{alert.number}: draft harness PR has green checks and no owner: {alert.title}",
        )
    if alert.kind == "failing-ci":
        return Finding(
            f"harness failing ci meta#{alert.number}",
            f"meta#{alert.number}: harness PR has failing CI ({alert.detail}): {alert.title}",
        )
    return Finding(
        f"harness unresolved review meta#{alert.number}",
        f"meta#{alert.number}: harness PR has {alert.detail}: {alert.title}",
    )


def harness_draft_pr_findings(gh: project_cards.GhRunner) -> list[Finding]:
    try:
        alerts = harness_draft_prs.open_pr_alerts(gh)
    except BOARD_FAILURES as failure:
        return [Finding("harness drafts", f"harness drafts: could not be checked: {type(failure).__name__}: {failure}")]
    return [_pr_alert_finding(alert) for alert in alerts]


def linked_object_findings(root: Path) -> list[Finding]:
    advice = "a plain local clone exists, and containers can fail with 'unable to open loose object'"
    return [
        Finding(f"linked objects {name}", f"{name}: {count} git objects have more than one link: {advice}", stable=name)
        for name, count in linked_objects.linked_repositories(root).items()
    ]
