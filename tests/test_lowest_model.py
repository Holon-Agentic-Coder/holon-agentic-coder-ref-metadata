import json
import subprocess
import sys
from pathlib import Path
from typing import Never

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import lowest_model  # noqa: E402


def test_picks_smallest_family_then_lowest_effort() -> None:
    result = lowest_model.rank(["acme-pro-high", "acme-flash-high", "acme-flash-low", "acme-flash-medium"])
    assert result["lowest"] == "acme-flash-low"


def test_a_new_lite_model_displaces_the_previous_lowest() -> None:
    before = lowest_model.rank(["x-flash-low", "x-pro-low"])["lowest"]
    after = lowest_model.rank(["x-flash-low", "x-pro-low", "x-9-lite"])["lowest"]
    assert (before, after) == ("x-flash-low", "x-9-lite")


def test_an_opaque_codename_leaves_every_tier_unresolved() -> None:
    result = lowest_model.rank(["gemini-4-argon-low", "claude-sonnet-9-high"])
    assert result["lowest"] is None
    assert result["tiers"] == {"lowest": [], "middle": [], "top": []}
    assert result["unranked"] == ["gemini-4-argon-low"]
    assert [entry["model"] for entry in result["ranked"]] == ["claude-sonnet-9-high"]


def test_nothing_rankable_gives_no_lowest() -> None:
    assert lowest_model.rank(["argon", "hydrogen"])["lowest"] is None


def test_antigravity_probe_parses_tab_separated_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    out = "Fetching available models...\nm-flash-low\tM Flash (Low)\nm-pro-high\tM Pro (High)\n"
    monkeypatch.setattr(lowest_model, "run", lambda cmd: out)
    assert lowest_model.probe_antigravity() == ["m-flash-low", "m-pro-high"]


def test_holon_probe_reads_canonical_models(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [{"canonical_model": "a-haiku"}, {"canonical_model": "a-opus"}, {"canonical_model": "a-haiku"}]
    seen: list[list[str]] = []

    def fake_run(cmd: list[str]) -> str:
        seen.append(cmd)
        return json.dumps(rows)

    monkeypatch.setattr(lowest_model, "run", fake_run)
    assert lowest_model.probe_holon("claude-agent") == ["a-haiku", "a-opus"]
    assert seen == [["holon", "models", "--json", "--agent", "claude-agent"]]


def test_probe_failure_exits_one_with_an_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def boom(cmd: list[str]) -> Never:
        raise RuntimeError("agy exited 1")

    monkeypatch.setattr(lowest_model, "run", boom)
    monkeypatch.setattr(sys, "argv", ["lowest_model", "--probe", "antigravity"])
    assert lowest_model.main() == 1
    assert json.loads(capsys.readouterr().out)["lowest"] is None


def test_an_effort_word_alone_never_ranks_a_model() -> None:
    result = lowest_model.rank(["gemini-4-argon-medium", "gpt-oss-120b-medium", "acme-flash-high"])
    assert [entry["model"] for entry in result["ranked"]] == ["acme-flash-high"]
    assert result["unranked"] == ["gemini-4-argon-medium", "gpt-oss-120b-medium"]


def test_each_tier_takes_its_family() -> None:
    result = lowest_model.rank(["x-opus", "x-sonnet", "x-haiku", "x-mini"])
    assert result["tiers"] == {"lowest": ["x-mini"], "middle": ["x-haiku"], "top": ["x-opus"]}


def test_lowest_takes_the_lowest_effort_first_and_top_the_highest() -> None:
    result = lowest_model.rank(["m-pro-low", "m-pro-high", "m-flash-high", "m-flash-low"])
    assert result["tiers"]["lowest"] == ["m-flash-low", "m-flash-high"]
    assert result["tiers"]["top"] == ["m-pro-high", "m-pro-low"]


def test_a_family_runs_its_strongest_marker_first_then_newest_version() -> None:
    result = lowest_model.rank(["c-opus-5-5", "c-fable-5-2", "c-opus-4-6", "c-haiku-4-5", "c-haiku-5-5"])
    assert result["tiers"]["top"] == ["c-fable-5-2", "c-opus-5-5", "c-opus-4-6"]
    assert result["lowest"] == "c-haiku-5-5"


def test_a_shorter_version_is_older_than_a_longer_one_with_the_same_start() -> None:
    assert lowest_model.rank(["g-5-flash", "g-5-5-flash"])["tiers"]["lowest"] == ["g-5-5-flash", "g-5-flash"]


def test_a_version_tie_keeps_the_listing_order() -> None:
    assert lowest_model.rank(["y-opus-5", "x-opus-5", "c-haiku-4"])["tiers"]["top"] == ["y-opus-5", "x-opus-5"]
    assert lowest_model.rank(["x-opus", "y-opus", "c-haiku"])["tiers"]["top"] == ["x-opus", "y-opus"]
    assert lowest_model.rank(["b-haiku", "a-haiku"])["lowest"] == "b-haiku"


def test_a_single_family_fills_every_tier() -> None:
    assert lowest_model.rank(["only-opus"])["tiers"] == dict.fromkeys(lowest_model.TIERS, ["only-opus"])


def test_the_ladder_walks_every_model_of_a_tier_before_the_next_tier_down() -> None:
    tiers = lowest_model.rank(["opus", "fable", "sonnet", "haiku"])["tiers"]
    assert lowest_model.ladder(tiers) == ["fable", "opus", "sonnet", "haiku"]
    assert lowest_model.ladder({"lowest": ["h"], "middle": ["o"], "top": ["o"]}) == ["o", "h"]


def run_main(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict]:
    monkeypatch.setattr(sys, "argv", ["lowest_model", *argv])
    code = lowest_model.main()
    return code, json.loads(capsys.readouterr().out)


def test_the_cli_prints_the_requested_tier_and_ladder(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run_main(monkeypatch, capsys, "--candidates", "sonnet,opus,haiku,fable", "--tier", "top", "--ladder")
    assert (code, out["model"], out["ladder"]) == (0, "fable", ["fable", "opus", "sonnet", "haiku"])


def test_the_cli_defaults_to_the_lowest_tier(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run_main(monkeypatch, capsys, "--candidates", "pro,flash,flash_lite")
    assert (code, out["tier"], out["model"], out["lowest"]) == (0, "lowest", "flash_lite", "flash_lite")


def test_the_cli_exits_one_naming_the_agents_md_rule_for_unranked_models(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run_main(monkeypatch, capsys, "--candidates", "g-4-neon,g-4-argon,g-flash", "--tier", "middle")
    assert (code, out["model"], out["unranked"]) == (1, None, ["g-4-neon", "g-4-argon"])
    assert "unranked" in out["error"]
    assert 'AGENTS.md, hard rule "Default Holon coding model"' in out["error"]


def test_the_holon_probe_keeps_the_listing_order_for_ties(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [{"canonical_model": "z-fable"}, {"canonical_model": "a-opus"}, {"canonical_model": "z-fable"}]
    monkeypatch.setattr(lowest_model, "run", lambda cmd: json.dumps(rows))
    assert lowest_model.probe_holon(None) == ["z-fable", "a-opus"]


def fake_cli(replies: dict[str, tuple[int, str]], seen: list[list[str]]) -> object:
    def answer(cmd: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
        seen.append(cmd)
        code, text = replies[cmd[cmd.index("--model") + 1]]
        if code < 0:
            raise subprocess.TimeoutExpired(cmd, timeout)
        return subprocess.CompletedProcess(cmd, code, stdout=text, stderr="")

    return answer


def test_availability_reads_answers_limits_and_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = {
        "ok": (0, "Ok, I read the notes on the session limit rules.\nok"),
        "spent": (1, "You've reached your Fable limit · resets 5pm"),
        "capped": (0, "Claude AI usage limit reached|1765400000"),
        "broken": (1, "model not found"),
        "slow": (-1, ""),
    }
    seen: list[list[str]] = []
    monkeypatch.setattr(lowest_model, "run_captured", fake_cli(replies, seen))
    statuses = {model: lowest_model.availability(model, "claude") for model in replies}
    assert statuses == {"ok": "answered", "spent": "limited", "capped": "limited", "broken": "failed", "slow": "failed"}
    assert seen[0] == ["claude", "-p", "--model", "ok", "reply ok"]


def test_check_available_skips_a_limited_top_model_for_the_next_top_model(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = {"fable": (1, "You've hit your limit"), "opus": (0, "ok"), "sonnet": (0, "ok")}
    seen: list[list[str]] = []
    monkeypatch.setattr(lowest_model, "run_captured", fake_cli(replies, seen))
    argv = ("--candidates", "sonnet,opus,haiku,fable", "--tier", "top", "--ladder", "--check-available")
    code, out = run_main(monkeypatch, capsys, *argv)
    assert (code, out["model"]) == (0, "opus")
    assert out["checked"] == [{"model": "fable", "status": "limited"}, {"model": "opus", "status": "answered"}]


def test_check_available_with_the_ladder_steps_down_a_tier_only_after_the_whole_tier(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = {"opus": (1, "usage limit reached"), "fable": (1, "spend limit"), "sonnet": (0, "ok")}
    monkeypatch.setattr(lowest_model, "run_captured", fake_cli(replies, []))
    argv = ("--candidates", "sonnet,opus,haiku,fable", "--tier", "top", "--ladder", "--check-available")
    assert run_main(monkeypatch, capsys, *argv)[1]["model"] == "sonnet"


def test_check_available_without_the_ladder_stays_in_its_tier(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = {"opus": (1, "usage limit reached"), "fable": (1, "spend limit"), "sonnet": (0, "ok")}
    monkeypatch.setattr(lowest_model, "run_captured", fake_cli(replies, []))
    argv = ("--candidates", "sonnet,opus,haiku,fable", "--tier", "top", "--check-available")
    code, out = run_main(monkeypatch, capsys, *argv)
    assert (code, out["model"], len(out["checked"])) == (1, None, 2)


def test_check_available_picks_the_runner_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(lowest_model, "run", lambda cmd: json.dumps([{"canonical_model": "m-pro"}]))
    seen: list[list[str]] = []
    monkeypatch.setattr(lowest_model, "run_captured", fake_cli({"m-pro": (0, "ok")}, seen))
    run_main(monkeypatch, capsys, "--probe", "holon", "--runner", "antigravity-agent", "--check-available")
    assert seen[0][0] == "agy"
    code, out = run_main(monkeypatch, capsys, "--probe", "holon", "--runner", "codex-agent", "--check-available")
    assert (code, out["model"]) == (1, None)
    assert "no availability check" in out["error"]
