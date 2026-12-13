import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flow_target  # noqa: E402
import run_holon_flow  # noqa: E402


def stub_launch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, calls: list[list[str]]) -> None:
    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append(cmd)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)


def intent_with_scope(tmp_path: Path, scope: list[str]) -> Path:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": scope}))
    return intent


def test_new_entries_are_not_expected_to_exist() -> None:
    scope = ["src/a.py", "src/b.py (new)", "tests/test_b.py (New, split from a)", "docs/c.md (renamed)"]
    assert flow_target.existing_scope_files(scope) == ["src/a.py", "docs/c.md"]


def test_a_scope_of_only_new_files_is_never_refused(tmp_path: Path) -> None:
    assert flow_target.target_mismatch_refusal(["src/a.py (new)"], tmp_path) is None


def test_one_present_scope_file_is_enough(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("")
    assert flow_target.target_mismatch_refusal(["src/a.py", "src/gone.py"], tmp_path) is None


def test_a_missing_flow_worktree_is_probed_through_its_main_sibling(tmp_path: Path) -> None:
    main = tmp_path / "repo" / "main"
    (main / "src").mkdir(parents=True)
    (main / "src" / "a.py").write_text("")
    assert flow_target.target_mismatch_refusal(["src/a.py"], tmp_path / "repo" / "flow-demo") is None


def test_the_repository_name_comes_from_the_worktree_parent(tmp_path: Path) -> None:
    assert flow_target.target_repository_name(tmp_path / "holon-coherence" / "main") == "holon-coherence"
    assert flow_target.target_repository_name(tmp_path / "holon-coherence" / "flow-x") == "holon-coherence"


def test_run_flow_refuses_an_intent_for_another_repository_before_stage_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "holon-agentic-coder" / "main"
    target.mkdir(parents=True)
    calls: list[list[str]] = []
    stub_launch(monkeypatch, target, calls)
    intent = intent_with_scope(tmp_path, ["src/holon_coherence/host_local.py", "tests/test_new.py (new)"])
    code = run_holon_flow.run_flow(intent, target, "claude-agent", "claude-opus-5-5")
    streams = capsys.readouterr()
    captured = streams.out + streams.err
    assert code == 2
    assert calls == []
    assert str(target.resolve()) in captured
    assert "--target-worktree" in captured
    assert "Resolved target repository: holon-agentic-coder" in captured


def test_run_flow_launches_and_prints_the_target_when_a_scope_file_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "holon-coherence" / "main"
    (target / "src").mkdir(parents=True)
    (target / "src" / "host_local.py").write_text("")
    calls: list[list[str]] = []
    stub_launch(monkeypatch, target, calls)
    intent = intent_with_scope(tmp_path, ["src/host_local.py", "src/split.py (new)"])
    code = run_holon_flow.run_flow(intent, target, "claude-agent", "claude-opus-5-5")
    assert code == 0
    assert len(calls) == 1
    assert f"Resolved target repository: holon-coherence ({target.resolve()})" in capsys.readouterr().out


def test_unmarked_new_file_in_an_existing_directory_is_accepted(tmp_path: Path) -> None:
    target = tmp_path / "repo" / "main"
    (target / "apps" / "pkg" / "tests").mkdir(parents=True)
    assert flow_target.target_mismatch_refusal(["apps/pkg/tests/test_brand_new.py"], target) is None


def test_file_whose_directory_is_missing_is_still_refused(tmp_path: Path) -> None:
    target = tmp_path / "repo" / "main"
    target.mkdir(parents=True)
    assert flow_target.target_mismatch_refusal(["src/other_pkg/module.py"], target) is not None


def test_omitting_target_worktree_uses_default_with_explicit_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    captured: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    intent = intent_with_scope(tmp_path, ["src/a.py"])
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(intent), "--model", "m", "--dry-run"])
    with pytest.raises(SystemExit) as exc_info:
        run_holon_flow.main()
    assert exc_info.value.code == 0
    assert captured["target_worktree"] == run_holon_flow.DEFAULT_TARGET_WORKTREE
    assert "No --target-worktree given" in capsys.readouterr().out
