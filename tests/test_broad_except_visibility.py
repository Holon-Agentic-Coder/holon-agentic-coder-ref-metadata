import ast
import http.client
import urllib.error
from datetime import UTC, datetime
from pathlib import Path

import flow_quota_parse
import notify_ntfy
import pytest
import run_holon_flow
import runner_image
from ast_metrics_except import is_unlogged_broad_handler
from check_self_explaining import harness_python_files

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)


def _unlogged_broad_handlers(source: str) -> list[int]:
    return [
        node.lineno
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ExceptHandler) and is_unlogged_broad_handler(node)
    ]


def test_harness_python_has_no_unlogged_broad_handlers() -> None:
    found = [
        f"{path.relative_to(ROOT).as_posix()}:{line}"
        for path in harness_python_files(ROOT)
        for line in _unlogged_broad_handlers(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_an_unlogged_broad_handler_is_reported_with_its_line() -> None:
    source = "try:\n    pass\nexcept Exception:\n    value = None\n"
    assert _unlogged_broad_handlers(source) == [3]


@pytest.mark.parametrize("zone", ["Not/AZone", "/etc/localtime", "x" * 5000, "a." * 400 + "/b"])
def test_an_unusable_zone_name_falls_back_to_local_time(zone: str) -> None:
    reset = flow_quota_parse.parse_quota_reset(f"resets 3pm ({zone})", now=NOW)
    assert reset == flow_quota_parse.parse_quota_reset("resets 3pm", now=NOW)
    assert reset is not None


@pytest.mark.parametrize(
    "failure", [urllib.error.URLError("down"), TimeoutError(), ValueError("bad url"), http.client.BadStatusLine("x")]
)
def test_a_registry_failure_means_unreachable(failure: Exception, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(url: str, timeout: float) -> None:
        raise failure

    monkeypatch.setattr(runner_image.urllib.request, "urlopen", refuse)
    assert runner_image.registry_reachable() is False


def test_a_failed_pr_lookup_is_reported_and_still_notifies(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sent: list[str] = []

    def lookup(worktree: Path, slug: str) -> None:
        raise RuntimeError("gh is down")

    monkeypatch.setattr(run_holon_flow, "_calibration_done", lambda worktree, slug: True)
    monkeypatch.setattr(run_holon_flow, "find_flow_pr", lookup)
    monkeypatch.setattr(notify_ntfy, "notify", lambda title, message, **kwargs: sent.append(title))
    run_holon_flow._notify_calibrated("some-slug", 0, ROOT)
    assert sent == ["Holon flow calibrated: some-slug"]
    assert "PR lookup for some-slug failed: gh is down" in capsys.readouterr().err
