import json
import sys
from pathlib import Path
from typing import Never

import pytest

ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import notify_ntfy  # noqa: E402
import run_holon_flow  # noqa: E402

Sent = list[tuple[tuple[str, ...], dict[str, object]]]


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> Sent:
    calls: Sent = []

    def fake_notify(*args: str, **kwargs: object) -> None:
        calls.append((args, kwargs))

    monkeypatch.setattr(notify_ntfy, "notify", fake_notify)
    monkeypatch.setattr(run_holon_flow, "find_flow_pr", lambda worktree, slug: None)
    return calls


def make_flow(tmp_path: Path, completed: list[str]) -> tuple[Path, Path]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "description": "d"}))
    worktree = tmp_path / "flow-demo"
    (worktree / ".holon" / "flow").mkdir(parents=True)
    (worktree / ".holon" / "flow" / "checkpoint-demo.json").write_text(json.dumps({"completed_stages": completed}))
    return intent, worktree


def test_notifies_once_when_calibration_is_done(tmp_path: Path, sent: Sent) -> None:
    intent, worktree = make_flow(tmp_path, ["intent", "plan", "execute", "review", "calibrate"])
    run_holon_flow._notify_outcome(intent, 0, worktree)
    assert len(sent) == 1
    assert "calibrated" in sent[0][0][0]


def test_silent_when_calibration_is_not_done(tmp_path: Path, sent: Sent) -> None:
    intent, worktree = make_flow(tmp_path, ["intent", "plan", "execute"])
    run_holon_flow._notify_outcome(intent, 0, worktree)
    assert sent == []


def test_silent_when_the_flow_stopped_even_if_calibration_was_recorded(tmp_path: Path, sent: Sent) -> None:
    intent, worktree = make_flow(tmp_path, ["calibrate"])
    run_holon_flow._notify_outcome(intent, 1, worktree)
    assert sent == []


def test_silent_without_a_checkpoint(tmp_path: Path, sent: Sent) -> None:
    intent, _ = make_flow(tmp_path, [])
    run_holon_flow._notify_outcome(intent, 0, tmp_path / "missing")
    assert sent == []


def test_the_notification_names_the_pull_request(tmp_path: Path, sent: Sent, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_holon_flow, "find_flow_pr", lambda worktree, slug: {"number": 217, "headRefName": "x"})
    intent, worktree = make_flow(tmp_path, ["intent", "plan", "execute", "review", "calibrate"])
    run_holon_flow._notify_outcome(intent, 0, worktree)
    title, message = sent[0][0][:2]
    assert "PR #217" in title
    assert "PR #217" in message


def test_a_failed_pull_request_lookup_still_notifies(
    tmp_path: Path, sent: Sent, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(worktree: Path, slug: str) -> Never:
        raise RuntimeError("gh unavailable")

    monkeypatch.setattr(run_holon_flow, "find_flow_pr", broken)
    intent, worktree = make_flow(tmp_path, ["intent", "plan", "execute", "review", "calibrate"])
    run_holon_flow._notify_outcome(intent, 0, worktree)
    assert len(sent) == 1
    assert "demo" in sent[0][0][0]
