import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import gh_retry  # noqa: E402
import run_holon_flow as rhf  # noqa: E402

PR = {"number": 7, "headRefName": "flow/demo", "title": "demo", "url": "https://x/pull/7", "state": "OPEN"}
UNAVAILABLE = "HTTP 503: Service Unavailable (https://api.github.com/graphql)"


class FlakyGh:
    def __init__(self, flaky: str, failures: int, stderr: str = UNAVAILABLE) -> None:
        self.flaky, self.failures, self.stderr = flaky, failures, stderr
        self.calls: dict[str, int] = {}

    def __call__(self, cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        sub = cmd[2]
        self.calls[sub] = self.calls.get(sub, 0) + 1
        if sub == self.flaky and self.calls[sub] <= self.failures:
            if self.stderr == "timeout":
                raise subprocess.TimeoutExpired(cmd, gh_retry.GH_CALL_TIMEOUT_SECONDS)
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr=self.stderr)
        out = {
            "list": json.dumps([PR]),
            "diff": "a.py\nI-1_calibration.md\n",
            "view": json.dumps({"mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN"}),
            "checks": "[]",
        }[sub]
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")


def _verify(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, gh: FlakyGh) -> tuple[dict, list[float], list[str]]:
    pauses: list[float] = []
    warnings: list[str] = []
    monkeypatch.setattr(rhf.subprocess, "run", gh)
    monkeypatch.setattr(rhf, "log_warn", warnings.append)
    result = rhf.verify_pr_and_calibration(tmp_path, "demo", sleep=pauses.append, checks_timeout=90)
    return result, pauses, warnings


def test_a_503_on_the_diff_that_clears_on_retry_passes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    gh = FlakyGh("diff", failures=2)
    result, pauses, warnings = _verify(monkeypatch, tmp_path, gh)
    assert result["ok"] and result["calibration"] == ["I-1_calibration.md"]
    assert gh.calls["diff"] == 3 and pauses == list(gh_retry.GH_RETRY_DELAYS_SECONDS[:2])
    assert [w.split(";")[1].split(" in ")[0].strip() for w in warnings] == ["retry 1/3", "retry 2/3"]
    assert all("HTTP 503" in w for w in warnings)


def test_a_persistent_503_on_the_diff_still_reports_incomplete(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    gh = FlakyGh("diff", failures=99)
    result, pauses, warnings = _verify(monkeypatch, tmp_path, gh)
    assert not result["ok"] and gh.calls["diff"] == 4 and len(warnings) == 3
    assert pauses == list(gh_retry.GH_RETRY_DELAYS_SECONDS)
    assert any("Could not read the diff of PR #7" in p and "HTTP 503" in p for p in result["problems"])


@pytest.mark.parametrize("flaky", ["list", "view", "checks"])
def test_every_verification_query_rides_out_a_transient_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, flaky: str
) -> None:
    gh = FlakyGh(flaky, failures=1, stderr="timeout")
    result, _, warnings = _verify(monkeypatch, tmp_path, gh)
    assert result["ok"] and gh.calls[flaky] == 2
    assert len(warnings) == 1 and "timed out" in warnings[0]


def test_a_persistent_failure_to_list_pull_requests_is_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    gh = FlakyGh("list", failures=99, stderr="Get https://api.github.com/graphql: net/http: TLS handshake timeout")
    result, _, warnings = _verify(monkeypatch, tmp_path, gh)
    assert not result["ok"] and gh.calls["list"] == 4 and len(warnings) == 3
    assert any("Could not query GitHub PRs" in p for p in result["problems"])


def test_a_failure_that_is_not_transient_is_not_retried(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    gh = FlakyGh("diff", failures=99, stderr="HTTP 404: Not Found")
    result, pauses, warnings = _verify(monkeypatch, tmp_path, gh)
    assert not result["ok"] and gh.calls["diff"] == 1 and pauses == [] and warnings == []
    assert any("HTTP 404" in p for p in result["problems"])


@pytest.mark.parametrize(
    ("stderr", "transient"),
    [
        ("HTTP 502: Bad Gateway", "HTTP 502"),
        ("server answered 504 Gateway Timeout", "504 Gateway Timeout"),
        ("dial tcp: i/o timeout", "timeout"),
        ("context deadline exceeded", "deadline exceeded"),
        ("HTTP 422: Validation Failed", None),
    ],
)
def test_only_5xx_and_timeouts_count_as_transient(stderr: str, transient: str | None) -> None:
    completed = subprocess.CompletedProcess(["gh"], 1, stdout="", stderr=stderr)
    assert gh_retry.transient_gh_failure(completed) == transient
