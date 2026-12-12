import json
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import wait_for  # noqa: E402

REPO = "Holon-Agentic-Coder/holon-coherence"
GhReply = subprocess.CompletedProcess[str] | BaseException


def completed(returncode: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["gh"], returncode, stdout, stderr)


class FakeGh:
    def __init__(self, views: Iterable[GhReply] = (), checks: Iterable[GhReply] = ()) -> None:
        self.views = list(views)
        self.checks = list(checks)
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str], timeout: float | None = None) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(args))
        queue = self.views if args[1] == "view" else self.checks
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, BaseException):
            raise item
        return item


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def head(sha: str) -> subprocess.CompletedProcess[str]:
    return completed(stdout=json.dumps({"headRefOid": sha}))


def test_redact_masks_github_and_anthropic_tokens() -> None:
    token = "gh" + "o_" + "A" * 36
    pat = "github_pat_" + "B" * 60
    ant = "sk-" + "ant-" + "C" * 30
    out = wait_for.redact(f"a {token} b {pat} c {ant} d")
    assert token not in out and pat not in out and ant not in out
    assert out.count(wait_for.REDACTED) == 3


@pytest.mark.parametrize(("returncode", "expected"), [(0, wait_for.EXIT_OK), (1, wait_for.EXIT_FAILED)])
def test_ci_maps_gh_watch_exit_status(returncode: int, expected: int, capsys: pytest.CaptureFixture[str]) -> None:
    gh = FakeGh(checks=[completed(returncode, stdout="build\tpass\n")])
    clock = FakeClock()
    assert wait_for.wait_ci(REPO, 7, None, 60, 5, runner=gh, sleep=clock.sleep, clock=clock) == expected
    assert gh.calls[0][:4] == ["pr", "checks", "7", "--repo"]
    assert "--watch" in gh.calls[0]


def test_ci_timeout_when_gh_watch_overruns() -> None:
    gh = FakeGh(checks=[subprocess.TimeoutExpired("gh", 60)])
    clock = FakeClock()
    assert wait_for.wait_ci(REPO, 7, None, 60, 5, runner=gh, sleep=clock.sleep, clock=clock) == wait_for.EXIT_TIMEOUT


def test_ci_retries_until_checks_register_then_times_out() -> None:
    gh = FakeGh(checks=[completed(1, stderr="no checks reported on the 'x' branch")])
    clock = FakeClock()
    code = wait_for.wait_ci(REPO, 7, None, 30, 10, runner=gh, sleep=clock.sleep, clock=clock)
    assert code == wait_for.EXIT_TIMEOUT
    assert len(gh.calls) == 3


def test_ci_gh_error_without_table_is_not_a_ci_failure() -> None:
    gh = FakeGh(checks=[completed(1, stderr="HTTP 401: Bad credentials")])
    clock = FakeClock()
    assert wait_for.wait_ci(REPO, 7, None, 60, 5, runner=gh, sleep=clock.sleep, clock=clock) == wait_for.EXIT_ERROR


def test_ci_superseded_before_and_after_watch() -> None:
    clock = FakeClock()
    before = FakeGh(views=[head("bbb")], checks=[completed(0, stdout="ok")])
    assert wait_for.wait_ci(REPO, 7, "aaa", 60, 5, before, clock.sleep, clock) == wait_for.EXIT_SUPERSEDED
    assert not any(c[1] == "checks" for c in before.calls)

    after = FakeGh(views=[head("aaa"), head("ccc")], checks=[completed(0, stdout="ok")])
    assert wait_for.wait_ci(REPO, 7, "aaa", 60, 5, after, clock.sleep, clock) == wait_for.EXIT_SUPERSEDED

    same = FakeGh(views=[head("aaa")], checks=[completed(0, stdout="ok")])
    assert wait_for.wait_ci(REPO, 7, "aaa", 60, 5, same, clock.sleep, clock) == wait_for.EXIT_OK


def test_ci_output_is_redacted(capsys: pytest.CaptureFixture[str]) -> None:
    token = "gh" + "s_" + "D" * 36
    gh = FakeGh(checks=[completed(0, stdout=f"build pass {token}")])
    clock = FakeClock()
    wait_for.wait_ci(REPO, 7, None, 60, 5, runner=gh, sleep=clock.sleep, clock=clock)
    assert token not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"state": "MERGED", "mergeCommit": {"oid": "m1"}}, wait_for.EXIT_OK),
        ({"state": "CLOSED", "mergeCommit": None}, wait_for.EXIT_FAILED),
    ],
)
def test_merged_terminal_states(payload: dict[str, Any], expected: int, capsys: pytest.CaptureFixture[str]) -> None:
    gh = FakeGh(views=[completed(stdout=json.dumps({"state": "OPEN"})), completed(stdout=json.dumps(payload))])
    clock = FakeClock()
    assert wait_for.wait_merged(REPO, 7, 600, 60, runner=gh, sleep=clock.sleep, clock=clock) == expected
    assert len(gh.calls) == 2
    if expected == wait_for.EXIT_OK:
        assert "merge_commit=m1" in capsys.readouterr().out


def test_merged_times_out_and_survives_transient_gh_errors() -> None:
    gh = FakeGh(views=[completed(1, stderr="network"), completed(stdout=json.dumps({"state": "OPEN"}))])
    clock = FakeClock()
    assert wait_for.wait_merged(REPO, 7, 120, 60, runner=gh, sleep=clock.sleep, clock=clock) == wait_for.EXIT_TIMEOUT
    assert len(gh.calls) == 3


def test_cli_parses_subcommands(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, tuple[object, ...]] = {}
    monkeypatch.setattr(wait_for, "wait_ci", lambda *a: seen.setdefault("ci", a) and 0)
    monkeypatch.setattr(wait_for, "wait_merged", lambda *a: seen.setdefault("merged", a) and 2)
    assert wait_for.main(["ci", REPO, "5", "--sha", "abc", "--timeout", "10"]) == 0
    assert seen["ci"] == (REPO, 5, "abc", 10.0, 30)
    assert wait_for.main(["merged", REPO, "5"]) == 2
    assert seen["merged"] == (REPO, 5, 86400.0, 60)
