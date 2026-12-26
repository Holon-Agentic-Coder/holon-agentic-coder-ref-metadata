import json
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path

import flow_stops
import pytest
import slot_guard
import project_cards
from flow_progress_limits import mark_limits
from flow_progress_models import InFlightRow

CARD = "holon-agentic-coder#1"
STOPPED = flow_stops.RULE_SINCE + timedelta(hours=1)


def stamp(hours: float = 0) -> str:
    return (STOPPED + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_runs(root: Path, *rows: tuple[int, int, float], log: str = "Refused (plan-tip-ancestry)") -> None:
    (root / "todo").mkdir(exist_ok=True)
    (root / ".subagent").mkdir(exist_ok=True)
    (root / "todo" / "flow-demo.log").write_text(
        "".join(f"===== RESUME run_holon_flow.py pid={pid} w --issue '{CARD}' =====\n{log}\n" for pid, _, _ in rows)
    )
    ledger = [{"slug": "demo", "pid": pid, "exit_code": code, "end": stamp(hours)} for pid, code, hours in rows]
    (root / ".subagent" / "flow_runs.jsonl").write_text("".join(json.dumps(row) + "\n" for row in ledger))


def gh_with(*comments: tuple[float, str]) -> project_cards.GhRunner:
    def gh(command: Sequence[str]) -> str:
        if command[-1] == "number":
            if command[2] == "404":
                raise RuntimeError("no such issue")
            return "{}"
        return json.dumps({"comments": [{"createdAt": stamp(hours), "body": body} for hours, body in comments]})

    return gh


def diagnosis(link: str) -> str:
    return f"Flow stop\nStopped: now\nCause: likely x\nBug card: {link}\nGuard: a test\nNow: resumed"


def marks(root: Path, *comments: tuple[float, str]) -> list[str]:
    return [stop.mark() for stop in flow_stops.undiagnosed(root, gh_with(*comments))]


@pytest.mark.parametrize("link", ["hac#7", "https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/7"])
def test_a_flow_stop_comment_with_an_existing_bug_card_diagnoses_the_stop(tmp_path: Path, link: str) -> None:
    write_runs(tmp_path, (1, 2, 0))
    assert marks(tmp_path, (0.1, diagnosis(link))) == []


@pytest.mark.parametrize(
    "comment",
    [(-1.0, diagnosis("hac#7")), (0.1, diagnosis("hac#404")), (0.1, "Flow stop\nCause: x"), (0.1, "Bug card: hac#7")],
)
def test_a_stop_without_a_newer_comment_linking_a_bug_card_is_not_diagnosed(
    tmp_path: Path, comment: tuple[float, str]
) -> None:
    write_runs(tmp_path, (1, 2, 0))
    assert marks(tmp_path, comment)[0].startswith(f"{CARD}: stopped, not diagnosed (demo, exit 2")


def test_ordered_stops_pending_bases_completed_and_old_runs_are_left_out(tmp_path: Path) -> None:
    write_runs(tmp_path, (1, 143, 0), (2, 0, 1), (3, 1, -5))
    assert marks(tmp_path) == []
    write_runs(tmp_path, (4, 2, 0), log="Refusing to start: main CI still pending after 1200 s")
    assert marks(tmp_path) == []


def test_a_later_stop_needs_a_newer_comment_and_a_resume_does_not_clear_it(tmp_path: Path) -> None:
    write_runs(tmp_path, (1, 1, 0), (2, 1, 2))
    assert len(marks(tmp_path, (1, diagnosis("hac#7")))) == 1
    write_runs(tmp_path, (1, 1, 0), (2, 0, 2))
    assert marks(tmp_path, (1, diagnosis("hac#7"))) == []


def test_the_slot_guard_and_flow_progress_show_an_undiagnosed_stop(tmp_path: Path) -> None:
    write_runs(tmp_path, (1, 2, 0))
    (finding,) = slot_guard.stop_findings(tmp_path, gh_with())
    assert not finding.known_reason
    assert "stopped, not diagnosed" in finding.text
    row = InFlightRow(["1"], "HAC", "t", "Stage 4 (Review)", "", "", "—", 1, slug="demo")
    mark_limits([row], gh_with(), tmp_path / "todo", STOPPED)
    assert "stopped, not diagnosed" in row.notes


def test_comments_that_cannot_be_read_are_an_alarm(tmp_path: Path) -> None:
    write_runs(tmp_path, (1, 2, 0))

    def down(_args: object) -> str:
        raise RuntimeError("gh is down")

    (finding,) = slot_guard.stop_findings(tmp_path, down)
    assert finding.text.startswith("flow stops: could not be checked")
