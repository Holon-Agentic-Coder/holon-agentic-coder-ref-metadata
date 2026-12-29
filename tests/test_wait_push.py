import time

import pytest
import wait_for
import wait_push
from fake_event_gh import REPO, FakeEventGh, event_gh, reply

__all__ = ["event_gh"]

PENDING = reply("unit\tpending\n", 8)
GREEN = reply("unit\tpass\n")
RED = reply("unit\tfail\n", 1)
HEAD = reply({"headRefOid": "abc"})


@pytest.fixture(autouse=True)
def quick_second_look(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wait_push, "SECOND_LOOK_SECONDS", 0.3)


def test_checks_that_finished_before_the_wait_are_seen_at_once(event_gh: FakeEventGh) -> None:
    event_gh.answers("view.json", HEAD)
    event_gh.answers("checks.json", GREEN)
    assert wait_push.ci(REPO, 7, "abc", 60, 30) == wait_for.EXIT_OK


@pytest.mark.parametrize(("verdict", "code"), [(GREEN, wait_for.EXIT_OK), (RED, wait_for.EXIT_FAILED)])
def test_an_event_brings_the_verdict_without_polling(event_gh: FakeEventGh, verdict: dict, code: int) -> None:
    event_gh.answers("view.json", HEAD)
    event_gh.answers("checks.json", PENDING, PENDING, verdict)
    event_gh.event(7)
    began = time.monotonic()
    assert wait_push.ci(REPO, 7, "abc", 900, 600) == code
    assert time.monotonic() - began < 300
    assert not any("--watch" in args for args in event_gh.calls("pr", "checks"))


def test_one_green_suite_of_several_is_not_green(event_gh: FakeEventGh) -> None:
    event_gh.answers("checks.json", PENDING)
    event_gh.event(7)
    assert wait_push.ci(REPO, 7, None, 2, 30) == wait_for.EXIT_TIMEOUT


def test_a_moved_head_is_superseded(event_gh: FakeEventGh) -> None:
    event_gh.answers("view.json", HEAD, reply({"headRefOid": "def"}))
    event_gh.answers("checks.json", PENDING)
    event_gh.event(7)
    assert wait_push.ci(REPO, 7, "abc", 30, 30) == wait_for.EXIT_SUPERSEDED


def test_a_refused_listener_is_named_and_the_wait_polls_on(
    event_gh: FakeEventGh, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.refuse(7)
    event_gh.answers("checks.json", PENDING, GREEN)
    assert wait_push.ci(REPO, 7, None, 30, 1) == wait_for.EXIT_OK
    assert "ended with exit code 1: subscription limit reached; polling from here on" in capsys.readouterr().out
    assert any("--watch" in args for args in event_gh.calls("pr", "checks"))


@pytest.mark.parametrize(
    ("change", "code"),
    [({"merged_at": "2026-12-29T14:00:00Z"}, wait_for.EXIT_OK), ({"state": "closed"}, wait_for.EXIT_FAILED)],
)
def test_merged_wakes_on_the_event(event_gh: FakeEventGh, change: dict[str, str], code: int) -> None:
    event_gh.is_pull(7, event_gh.pull(7), event_gh.pull(7), event_gh.pull(7, **change))
    event_gh.event(7)
    assert wait_push.merged(REPO, 7, 30, 60) == code


def test_a_missing_gh_falls_back_and_ends_at_the_timeout(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    polled: list[float] = []
    code = wait_push.wait_with_push(REPO, 7, ["x"], 30, lambda: None, lambda left: polled.append(left) or 2)
    assert code == wait_for.EXIT_TIMEOUT
    assert len(polled) == 1
