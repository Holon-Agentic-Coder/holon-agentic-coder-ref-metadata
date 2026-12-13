import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for _path in (SCRIPTS, FLOW_SCRIPTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import launch_readiness  # noqa: E402
import launch_readiness_hygiene  # noqa: E402
import run_holon_flow as rhf  # noqa: E402


def _write_budgets(root: Path, default_max: int = 350, overrides: dict[str, int] | None = None) -> None:
    cfg = root / "holon-config" / "hygiene" / "module_budgets.json"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps({"default_max_lines": default_max, "overrides": overrides or {}}), encoding="utf-8")


def _write_lines(path: Path, count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(f"x_{i} = {i}" for i in range(count)) + "\n", encoding="utf-8")


def _make_git_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(path), "init", "-q", "-b", "main"], check=True)
    subprocess.run(
        ["git", "-C", str(path), "remote", "add", "origin", "https://github.com/owner/target.git"], check=True
    )
    return path


def _stub_run_flow(monkeypatch: pytest.MonkeyPatch, target: Path, executed: list[Any]) -> None:
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "resolve_flow_worktree", lambda *a, **k: target)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        executed.append(cmd)
        return 0, ""

    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("goal", "Fix issue from bean 0656 in executor."),
        ("description", "See Bean-0656 for details."),
        ("rationale", "Follow up on todo/prototype-x.patch."),
        ("acceptance_criteria", ["Document findings in .beans/task.md"]),
        ("assumptions", ["Read .agents/rules.md before running"]),
    ],
)
def test_run_flow_refuses_harness_bean_ids_and_paths_before_stage_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], field: str, value: Any
) -> None:
    wt = tmp_path / "apps" / "target" / "main"
    _write_lines(wt / "src" / "a.py", 5)
    intent_data: dict[str, Any] = {"slug": "demo", "goal": "Clean refactor.", "scope": ["src/a.py"]}
    intent_data[field] = value
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent_data), encoding="utf-8")

    executed: list[Any] = []
    _stub_run_flow(monkeypatch, wt, executed)
    code = rhf.run_flow(intent_path, wt, "claude-agent", "claude-opus-5-5")
    assert code == 2
    assert executed == []
    assert "Refused (harness-reference)" in capsys.readouterr().err


def test_run_flow_refuses_slug_over_32_chars_on_new_launch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    wt = tmp_path / "apps" / "target" / "main"
    _write_lines(wt / "src" / "a.py", 5)
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps({"slug": "hac-walk-in-progress-prematrix-cancelled", "goal": "g", "scope": ["src/a.py"]}),
        encoding="utf-8",
    )
    executed: list[Any] = []
    _stub_run_flow(monkeypatch, wt, executed)
    assert rhf.run_flow(intent_path, wt, "claude-agent", "claude-opus-5-5") == 2
    assert executed == []
    assert "Refused (slug-length)" in capsys.readouterr().err


def test_budget_headroom_check_refuses_tight_source_and_test_files_without_new_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    wt = tmp_path / "apps" / "target" / "main"
    _write_budgets(wt, default_max=350, overrides={"src/big.py": 803})
    _write_lines(wt / "src" / "tight.py", 330)
    _write_lines(wt / "src" / "big.py", 790)
    _write_lines(wt / "tests" / "test_tight.py", 854)

    intent_path = tmp_path / "intent.json"
    intent_data: dict[str, Any] = {"slug": "demo", "goal": "Update tight modules.", "scope": ["src/tight.py"]}
    intent_path.write_text(json.dumps(intent_data), encoding="utf-8")

    executed: list[Any] = []
    _stub_run_flow(monkeypatch, wt, executed)
    assert rhf.run_flow(intent_path, wt, "claude-agent", "claude-opus-5-5") == 2
    assert executed == []
    err = capsys.readouterr().err
    assert "Refused (budget-headroom)" in err and "src/tight.py" in err and "20L headroom < 40L" in err

    intent_data["scope"] = ["src/tight.py", "src/tight_helper.py (new)"]
    intent_path.write_text(json.dumps(intent_data), encoding="utf-8")
    assert rhf.run_flow(intent_path, wt, "claude-agent", "claude-opus-5-5") == 0

    intent_data["scope"] = ["src/big.py"]
    assert launch_readiness_hygiene.budget_headroom_refusal(intent_data, wt) is not None

    test_intent = {"slug": "demo", "goal": "Update tests.", "scope": ["tests/test_tight.py"]}
    test_err = launch_readiness_hygiene.budget_headroom_refusal(test_intent, wt)
    assert test_err is not None and "46L headroom < 120L" in test_err
    test_intent["scope"] = ["tests/test_tight.py", "tests/test_tight_split.py (new)"]
    assert launch_readiness_hygiene.budget_headroom_refusal(test_intent, wt) is None


def test_unverified_ratchet_threshold_is_refused_unless_origin_main_baseline_recorded() -> None:
    bad = {"slug": "demo", "goal": "Require DEFAULT_MAX_WRAPPER_COUNT < 266.", "scope": ["src/a.py"]}
    refusal = launch_readiness_hygiene.unverified_ratchet_refusal(bad)
    assert refusal is not None and "Refused (unverified-ratchet)" in refusal

    good = {
        **bad,
        "assumptions": ["Measured post-expansion baseline on origin/main is 351; target is < 330."],
    }
    assert launch_readiness_hygiene.unverified_ratchet_refusal(good) is None


def test_import_cycle_advisory_flags_unscoped_incoming_cycle_callers(tmp_path: Path) -> None:
    wt = _make_git_repo(tmp_path / "apps" / "target" / "main")
    _write_lines(wt / "apps" / "pkg" / "src" / "pkg" / "agent_defaults.py", 10)
    ratchet_test = wt / "apps" / "pkg" / "tests" / "test_import_cycle_ratchet.py"
    ratchet_test.parent.mkdir(parents=True, exist_ok=True)
    ratchet_test.write_text(
        "BASELINE_CYCLE_EDGE_COUNTS: dict[tuple[str, str], int] = {\n    ('local_llm', 'agent_defaults'): 1,\n}\n",
        encoding="utf-8",
    )
    intent = {
        "slug": "demo",
        "goal": "Split agent_defaults.",
        "scope": ["apps/pkg/src/pkg/agent_defaults.py", "apps/pkg/src/pkg/agent_caps.py (new)"],
    }
    advisories = launch_readiness_hygiene.import_cycle_advisories(intent, wt)
    assert len(advisories) == 1
    assert "Advisory (import-cycle-ratchet)" in advisories[0] and "local_llm" in advisories[0]


def test_launch_readiness_cli_refuses_bean_id_and_low_headroom(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    wt = _make_git_repo(tmp_path / "apps" / "target" / "main")
    _write_budgets(wt, default_max=350)
    _write_lines(wt / "src" / "tight.py", 340)
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps({"slug": "demo", "goal": "Fix bean 0656.", "scope": ["src/tight.py"]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(launch_readiness, "holders", lambda *a, **k: {})
    assert launch_readiness.main(["--repo", str(wt.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Refused (harness-reference)" in out and "Refused (budget-headroom)" in out
