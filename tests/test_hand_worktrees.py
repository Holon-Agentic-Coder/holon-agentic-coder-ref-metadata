from __future__ import annotations

import json
import os
from datetime import timedelta
from pathlib import Path

import hand_worktrees
import pytest
import stoppages
import timestamps
from test_stoppages import CARD, HAC, Harness

META = f"{HAC}-ref-metadata"


@pytest.fixture
def held(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Harness:
    made = Harness(tmp_path)
    monkeypatch.setattr(timestamps, "utc_now", lambda: made.now)
    return made


def worktree(harness: Harness, name: str, quiet: float = 5, repository: str = HAC) -> Path:
    folder = harness.root / "apps" / repository / name
    (folder / "src").mkdir(parents=True)
    for file in (folder / ".git", folder / "src" / "code.py"):
        file.write_text("text")
        moment = (harness.now - timedelta(minutes=quiet)).timestamp()
        os.utime(file, (moment, moment))
    return folder


def take(harness: Harness, card: str, folder: Path) -> int:
    return stoppages.main(
        ["--repo-root", str(harness.root), "--take", card, "--by", "agent", "--worktree", str(folder)]
    )


def test_a_harness_card_with_a_fresh_worktree_of_its_number_is_held(held: Harness) -> None:
    held.card(f"{META}#692")
    worktree(held, "fix-692-cleanup", repository=META)
    listing = held.listing()
    assert listing.stoppages == []
    (stop,) = listing.taken
    assert (stop.card, stop.kind, stop.handler) == (f"{META}#692", "by-hand", f"apps/{META}/fix-692-cleanup")


@pytest.mark.parametrize(("quiet", "expected"), [(59, {}), (61, {CARD: "no-flow"})])
def test_a_worktree_holds_for_sixty_minutes_after_its_last_change(
    held: Harness, quiet: float, expected: dict[str, str]
) -> None:
    held.card()
    worktree(held, "fix-1-small-cause", quiet=quiet)
    assert held.stopped() == expected


@pytest.mark.parametrize("name", ["fix-12-other", "fix-other-1", "main", "flow-1-slug"])
def test_a_worktree_of_another_card_or_kind_holds_nothing(held: Harness, name: str) -> None:
    held.card()
    worktree(held, name)
    assert held.stopped() == {CARD: "no-flow"}


def test_the_same_number_in_another_repository_holds_nothing(held: Harness) -> None:
    held.card()
    worktree(held, "fix-1-small-cause", repository=META)
    assert held.stopped() == {CARD: "no-flow"}


def test_a_worktree_without_a_number_holds_once_it_is_named_with_the_take(held: Harness) -> None:
    held.card()
    folder = worktree(held, "fix-post-turn-config-retry")
    assert held.stopped() == {CARD: "no-flow"}
    assert take(held, CARD, folder) == 0
    assert stoppages.main(["--repo-root", str(held.root), "--take", CARD, "--by", "agent"]) == 0
    held.now += timedelta(minutes=50)
    held.merge_watcher_polled(-50)
    assert held.stopped() == {}
    held.now += timedelta(minutes=10)
    held.merge_watcher_polled(-60)
    assert held.stopped() == {CARD: "no-flow"}


@pytest.mark.parametrize("name", ["main", "flow-demo"])
def test_a_flow_or_main_worktree_cannot_be_named_with_a_take(
    held: Harness, name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    held.card()
    assert take(held, CARD, worktree(held, name)) == 1
    assert "Refused" in capsys.readouterr().out
    assert held.stopped() == {CARD: "no-flow"}


def test_a_flow_that_ended_is_listed_although_a_fresh_worktree_stands_beside_it(held: Harness) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    held.flow(row={})
    assert held.stopped() == {CARD: "error"}


def test_a_flow_that_ended_without_a_word_is_listed_beside_a_fresh_worktree(held: Harness) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    held.flow()
    assert held.stopped() == {CARD: "killed"}


def test_an_old_log_of_a_flow_is_enough_to_alarm(held: Harness) -> None:
    held.card()
    held.flow()
    old = (held.now - timedelta(days=9)).timestamp()
    os.utime(held.root / "todo" / "flow-demo.log", (old, old))
    worktree(held, "fix-1-small-cause")
    assert held.stopped() == {CARD: "no-flow"}


@pytest.mark.parametrize(
    "saved",
    [{"context": {"intent_data": {"work_item": 1}}}, {"context": {}}, None],
    ids=["names the card", "names no card", "unreadable"],
)
def test_a_checkpoint_of_the_card_or_of_an_unknown_card_alarms(held: Harness, saved: object) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    folder = worktree(held, "flow-demo") / ".holon" / "flow"
    folder.mkdir(parents=True)
    (folder / "checkpoint-demo.json").write_text(json.dumps(saved) if saved else "{")
    assert held.stopped() == {CARD: "no-flow"}


def test_a_flow_worktree_of_another_card_hides_nothing_and_blocks_nothing(held: Harness) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    folder = worktree(held, "flow-demo") / ".holon" / "flow"
    folder.mkdir(parents=True)
    (folder / "checkpoint-demo.json").write_text(json.dumps({"context": {"intent_data": {"work_item": 2}}}))
    assert held.stopped() == {}


def test_a_registry_entry_of_the_card_alarms(held: Harness) -> None:
    (held.state_dir / "flows" / "demo.json").write_text(json.dumps({"issue": CARD, "pid": 1}))
    worktree(held, "fix-1-small-cause")
    assert hand_worktrees.holder(held.root, CARD, "", held.now) == ""


def test_a_named_worktree_that_is_gone_holds_nothing(held: Harness) -> None:
    held.card()
    folder = worktree(held, "fix-small-cause")
    assert take(held, CARD, folder) == 0
    (folder / ".git").unlink()
    held.now += timedelta(minutes=31)
    held.merge_watcher_polled(-31)
    assert held.stopped() == {CARD: "no-flow"}


@pytest.mark.parametrize(("work_item", "expected"), [(1, {CARD: "no-flow"}), (2, {})])
def test_a_flow_worktree_that_never_started_is_known_by_its_intent(
    held: Harness, work_item: int, expected: dict[str, str]
) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    worktree(held, "flow-hac-demo")
    (held.root / "todo" / "intent-9-hac-demo.json").write_text(json.dumps({"work_item": work_item}))
    assert held.stopped() == expected


HEADER = "===== LAUNCH run_holon_flow.py pid=1 w"


NAMES_NO_CARD = "it names no card\n"
TWO_STARTS = f"{HEADER} --issue '{HAC}#2'\nline\n{HEADER} --issue '{CARD}'\n"
OLD, NOW = -10_000_000.0, 0.0


@pytest.mark.parametrize(
    ("log", "age", "intent", "row"),
    [
        pytest.param(TWO_STARTS, OLD, "", False, id="a later resume in an old log"),
        pytest.param(f"{HEADER}\n", OLD, "intent-1-demo", False, id="an old log that names no card, with an intent"),
        pytest.param("", OLD, "intent-1-demo", True, id="only a run row"),
        pytest.param("", NOW, "", True, id="a recent run row of an unknown card"),
        pytest.param(NAMES_NO_CARD, NOW, "", False, id="a recent flow of an unknown card"),
        pytest.param(NAMES_NO_CARD, NOW, "intent-9-other-demo", False, id="the intent of a longer name"),
        pytest.param(f"{HEADER}\nsays --issue {HAC}#77\n", NOW, "", False, id="its text names another card"),
    ],
)
def test_any_trace_of_a_flow_of_the_card_alarms(held: Harness, log: str, age: float, intent: str, row: bool) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    sign = held.now + timedelta(seconds=age)
    if log:
        path = held.root / "todo" / "flow-demo.engine.log"
        path.write_text(log)
        os.utime(path, (sign.timestamp(), sign.timestamp()))
    if intent:
        (held.root / "todo" / f"{intent}.json").write_text(json.dumps({"work_item": int(intent.split("-")[1])}))
    if row:
        run = {"slug": "demo", "pid": 1, "end": sign.isoformat()}
        (held.state_dir / "flow_runs.jsonl").write_text(json.dumps(run) + "\n")
    assert held.stopped() == {CARD: "no-flow"}


def test_a_state_file_alone_is_a_trace_of_a_flow(held: Harness) -> None:
    held.card()
    worktree(held, "fix-1-small-cause")
    intent = held.root / "todo" / "intent-1-other-name.json"
    intent.write_text(json.dumps({"work_item": "#1"}))
    (held.state_dir / "flow_demo_state.json").write_text(json.dumps({"intent_path": str(intent)}))
    assert held.stopped() == {CARD: "no-flow"}


def test_a_file_from_the_future_or_of_a_test_run_holds_nothing(held: Harness) -> None:
    held.card()
    folder = worktree(held, "fix-1-small-cause", quiet=90)
    ahead = (held.now + timedelta(hours=5)).timestamp()
    os.utime(folder / "src" / "code.py", (ahead, ahead))
    (folder / ".pytest_cache").mkdir()
    (folder / ".pytest_cache" / "last").write_text("")
    assert held.stopped() == {CARD: "no-flow"}
