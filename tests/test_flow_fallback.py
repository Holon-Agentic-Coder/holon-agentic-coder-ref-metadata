import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import flow_fallback
import pytest
import run_holon_flow

CLAUDE_LADDER = ["claude-fable-5-2", "claude-opus-5-6", "claude-opus-5-5", "claude-sonnet-4-6", "claude-haiku-4-5"]


def _probe_result(ladder: list[str]) -> dict[str, object]:
    return {
        "tier": "top",
        "model": ladder[0],
        "ladder": ladder,
        "tiers": {"top": ladder[:1], "middle": ladder[1:2], "lowest": ladder[2:]},
    }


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


def test_claude_steps_down_its_probed_ladder(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(CLAUDE_LADDER))
    step = run_holon_flow.resolve_next_model("claude-agent", CLAUDE_LADDER[0])
    assert step == ("claude-agent", CLAUDE_LADDER[1])


def test_an_exhausted_claude_ladder_never_switches_to_antigravity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(CLAUDE_LADDER))
    assert run_holon_flow.resolve_next_model("claude-agent", CLAUDE_LADDER[-1]) is None


def test_claude_probe_failure_still_steps_from_fable_to_opus_5_6_and_no_further(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)
    assert run_holon_flow.resolve_next_model("claude-agent", "claude-fable-5-2") == ("claude-agent", "claude-opus-5-6")
    assert run_holon_flow.resolve_next_model("claude-agent", "claude-opus-5-6") is None


@pytest.mark.parametrize(
    ("current", "expected_next"),
    [
        ("claude-fable-5-2", "claude-opus-5-6"),
        ("claude-fable-5-1", "claude-opus-5-6"),
        ("claude-opus-5-6", "claude-opus-5-5"),
        ("claude-opus-5-5", "claude-sonnet-4-6"),
    ],
)
def test_claude_ladder_goes_from_fable_to_opus_5_6_whatever_the_probe_lists_between(
    monkeypatch: pytest.MonkeyPatch, current: str, expected_next: str
) -> None:
    probed = [
        "claude-fable-5-2",
        "claude-fable-5-1",
        "claude-fable-5",
        "claude-opus-5-5",
        "claude-sonnet-4-6",
    ]
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(probed))
    assert run_holon_flow.resolve_next_model("claude-agent", current) == ("claude-agent", expected_next)


def test_the_documented_claude_step_down_order_matches_the_hard_rule() -> None:
    holon_flow = Path(__file__).resolve().parents[1] / ".agents" / "holon-flow.md"
    assert flow_fallback.CLAUDE_HARD_RULE_LADDER == ("claude-fable-5-2", "claude-opus-5-6")
    assert "Fable 5.2, then Opus 5.6" in " ".join(holon_flow.read_text(encoding="utf-8").split())


def test_an_exhausted_antigravity_ladder_never_switches_to_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)
    last = flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER[-1]
    assert run_holon_flow.resolve_next_model("antigravity-agent", last) is None


def test_antigravity_falls_back_to_agents_md_hard_rule_only_when_probe_exits_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)
    assert flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER == (
        "gemini-4-neon",
        "gemini-4-carbon",
        "gemini-4-hydrogen",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-neon") == (
        "antigravity-agent",
        "gemini-4-carbon",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-carbon") == (
        "antigravity-agent",
        "gemini-4-hydrogen",
    )
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-4-hydrogen") is None


def test_antigravity_prefers_probed_ladder_when_probe_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    probed = ["gemini-pro-high", "gemini-flash-medium"]
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(probed))
    assert flow_fallback.resolve_tier_model("antigravity-agent", "top") == "gemini-pro-high"
    assert run_holon_flow.resolve_next_model("antigravity-agent", "gemini-pro-high") == (
        "antigravity-agent",
        "gemini-flash-medium",
    )


def test_probe_runner_tiers_invokes_lowest_model_cli() -> None:
    seen: list[list[str]] = []

    def fake_run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        seen.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(_probe_result(CLAUDE_LADDER)), stderr="")

    result = flow_fallback.probe_runner_tiers("claude-agent", tier="middle", run_probe=fake_run)
    assert result is not None and result["model"] == CLAUDE_LADDER[0]
    assert "--probe" in seen[0] and "holon" in seen[0]
    assert "--runner" in seen[0] and "claude-agent" in seen[0]
    assert "--tier" in seen[0] and "middle" in seen[0]


def test_probe_runner_tiers_returns_none_on_exit_one() -> None:
    def fail_run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout=json.dumps({"model": None}), stderr="")

    assert flow_fallback.probe_runner_tiers("antigravity-agent", run_probe=fail_run) is None


@pytest.mark.parametrize(
    ("suffixed_model", "expected_next"),
    [
        ("gemini-4-neon-medium", ("antigravity-agent", "gemini-4-carbon")),
        ("gemini-4-carbon-medium", ("antigravity-agent", "gemini-4-hydrogen")),
        ("gemini-4-hydrogen-medium", None),
    ],
)
def test_antigravity_step_down_normalises_effort_suffixes(
    monkeypatch: pytest.MonkeyPatch, suffixed_model: str, expected_next: tuple[str, str] | None
) -> None:
    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)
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


def test_cli_default_model_resolves_antigravity_hard_rule_when_probe_exits_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", "todo/fake.json", "--dry-run"])
    with pytest.raises(SystemExit) as exc_info:
        run_holon_flow.main()
    assert exc_info.value.code == 0
    assert captured["model"] == "gemini-4-neon"


def test_cli_resolves_tier_name_and_preserves_explicit_model(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        flow_fallback,
        "probe_runner_tiers",
        lambda r, tier="top": {"model": f"resolved-{tier}", "ladder": []},
    )
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_holon_flow.py", "todo/fake.json", "--agent", "claude-agent", "--model", "middle", "--dry-run"],
    )
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert captured["model"] == "resolved-middle"

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_holon_flow.py", "todo/fake.json", "--agent", "claude-agent", "--model", "claude-opus-5-5", "--dry-run"],
    )
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert captured["model"] == "claude-opus-5-5"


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

    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(CLAUDE_LADDER))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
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

    monkeypatch.setattr(flow_fallback, "probe_runner_tiers", lambda r, tier="top": _probe_result(CLAUDE_LADDER))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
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
