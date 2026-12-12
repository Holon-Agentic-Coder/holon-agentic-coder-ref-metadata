import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import run_holon_flow  # noqa: E402


@pytest.mark.parametrize(
    "text",
    [
        "You've hit your session limit · resets 10am (UTC)",
        "You've hit your 5-hour limit · resets 9pm (Australia/Melbourne)",
        "limit reached, resets 5:40pm (Australia/Melbourne)",
    ],
)
def test_a_named_reset_is_recognised_with_or_without_minutes(text: str) -> None:
    assert run_holon_flow.parse_limit_reset(text) is not None


def test_an_hour_only_reset_is_that_hour_on_the_hour_in_the_named_zone() -> None:
    reset = run_holon_flow.parse_limit_reset("resets 10am (UTC)")
    assert isinstance(reset, datetime)
    assert (reset.hour, reset.minute, str(reset.tzinfo)) == (10, 0, "UTC")


def test_a_pm_reset_with_minutes_keeps_them() -> None:
    reset = run_holon_flow.parse_limit_reset("resets 5:40pm (Australia/Melbourne)")
    assert reset is not None
    assert (reset.hour, reset.minute) == (17, 40)


@pytest.mark.parametrize(
    ("text", "expected_seconds"),
    [
        ("RESOURCE_EXHAUSTED (code 429): Individual quota reached. Resets in 51m58s.", 51 * 60 + 58),
        ("Quota reached. Resets in 1h 2m 3s", 3723),
        ("limit hit, resets in 45s", 45),
    ],
)
def test_a_relative_reset_is_that_far_from_now(text: str, expected_seconds: int) -> None:
    reset = run_holon_flow.parse_limit_reset(text)
    assert reset is not None
    remaining = (reset - datetime.now(reset.tzinfo)).total_seconds()
    assert expected_seconds - 5 <= remaining <= expected_seconds


def test_resets_in_with_no_duration_is_not_a_reset() -> None:
    assert run_holon_flow.parse_limit_reset("it resets in a while") is None


def test_no_reset_time_returns_none() -> None:
    assert run_holon_flow.parse_limit_reset("insufficient_quota") is None


def test_claude_steps_down_its_own_ladder() -> None:
    first = run_holon_flow.FALLBACK_LADDER_CLAUDE[0]
    step = run_holon_flow.resolve_next_model("claude-agent", first)
    assert step is not None
    agent, model = step
    assert agent == "claude-agent"
    assert model == run_holon_flow.FALLBACK_LADDER_CLAUDE[1]


def test_an_exhausted_claude_ladder_never_switches_to_antigravity() -> None:
    last = run_holon_flow.FALLBACK_LADDER_CLAUDE[-1]
    assert run_holon_flow.resolve_next_model("claude-agent", last) is None


def test_an_exhausted_antigravity_ladder_never_switches_to_claude() -> None:
    last = run_holon_flow.FALLBACK_LADDER_ANTIGRAVITY[-1]
    assert run_holon_flow.resolve_next_model("antigravity-agent", last) is None


def test_antigravity_ladder_starts_with_gemini_4_neon_then_argon_hydrogen_flash() -> None:
    assert run_holon_flow.FALLBACK_LADDER_ANTIGRAVITY == [
        "gemini-4-neon",
        "gemini-4-argon",
        "gemini-4-hydrogen",
        "gemini-3.8-flash",
    ]
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-neon") == (
        "antigravity-agent",
        "gemini-4-argon",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-argon") == (
        "antigravity-agent",
        "gemini-4-hydrogen",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-hydrogen") == (
        "antigravity-agent",
        "gemini-3.8-flash",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-3.8-flash") is None


@pytest.mark.parametrize(
    ("suffixed_model", "expected_next"),
    [
        ("gemini-4-neon-medium", ("antigravity-agent", "gemini-4-argon")),
        ("gemini-4-argon-medium", ("antigravity-agent", "gemini-4-hydrogen")),
        ("gemini-4-hydrogen-medium", ("antigravity-agent", "gemini-3.8-flash")),
        ("gemini-3.8-flash-medium", None),
    ],
)
def test_antigravity_step_down_normalises_effort_suffixes(
    suffixed_model: str, expected_next: tuple[str, str] | None
) -> None:
    assert run_holon_flow.resolve_next_model("antigravity-agent", suffixed_model) == expected_next


@pytest.mark.parametrize(
    "text",
    [
        "QUOTA_EXHAUSTED",
        "Quota exceeded for model",
        "usage limit reached",
    ],
)
def test_quota_error_patterns_match_gemini_and_usage_limit_messages(text: str) -> None:
    assert run_holon_flow.is_quota_error(text) is True


def test_cli_default_model_is_gemini_4_neon(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", "todo/fake.json", "--dry-run"])
    with pytest.raises(SystemExit) as exc_info:
        run_holon_flow.main()
    assert exc_info.value.code == 0
    assert captured["model"] == "gemini-4-neon"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("You've hit your org's monthly spend limit", True),
        ("Error: organization spending limit exceeded", True),
        ("Your credit balance is too low to continue", True),
        ("Provider cooldown active for 'claude': monthly spend limit", True),
        ("QUOTA_EXHAUSTED", False),
        ("Individual quota reached", False),
    ],
)
def test_provider_wide_quota_error_classification(text: str, expected: bool) -> None:
    assert run_holon_flow.is_provider_wide_quota_error(text) is expected


@pytest.mark.parametrize(
    "error_output",
    [
        "You've hit your org's monthly spend limit",
        "Provider cooldown active for 'claude': monthly spend limit",
    ],
)
def test_run_flow_stops_without_step_down_on_provider_wide_quota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error_output: str
) -> None:
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    calls: list[list[str]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append(cmd)
        return 1, error_output

    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)

    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5")
    assert code == 1
    assert len(calls) == 1


def test_run_flow_steps_down_on_model_quota_without_reset_time(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    calls: list[list[str]] = []
    responses = iter([(1, "QUOTA_EXHAUSTED"), (0, "")])

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append(cmd)
        return next(responses)

    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)

    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5")
    assert code == 0
    assert len(calls) == 2
    assert "claude-opus-5-5" in calls[0]
    assert "claude-sonnet-4-6" in calls[1]
