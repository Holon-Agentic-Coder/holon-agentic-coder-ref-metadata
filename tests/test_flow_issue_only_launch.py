import json
from pathlib import Path

import flow_issue_only
import pytest
import run_holon_flow

ISSUE = "holon-agentic-coder#1700"
CHECKPOINT = "checkpoint-demo.json"


def stub_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[list[list[str]], list[str]]:
    cmds: list[list[str]] = []
    claims: list[str] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        cmds.append(cmd)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda worktree, base, issue: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "claim_flow", lambda *a, **k: claims.append("claim"))
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)
    monkeypatch.setattr(run_holon_flow, "holon_launch_check", lambda *a, **k: pytest.fail("needs an intent file"))
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a, **k: pytest.fail("needs an intent file"))
    return cmds, claims


def engine_checkpoint(slug: str, work_item: int) -> dict[str, object]:
    return {"intent_slug": slug, "context": {"intent_data": {"slug": slug, "work_item": work_item}}}


def write_checkpoint(root: Path, slug: str, work_item: int, shape: dict[str, object] | None = None) -> None:
    folder = root / ".holon" / "flow"
    folder.mkdir(parents=True)
    (folder / f"checkpoint-{slug}.json").write_text(json.dumps(shape or engine_checkpoint(slug, work_item)))


def issue_only(tmp_path: Path, checkpoint: Path | None = None) -> int:
    return run_holon_flow.run_flow(
        None, tmp_path, "claude-agent", "claude-opus-5-5", checkpoint=checkpoint, issue=ISSUE
    )


def test_the_command_forwards_the_qualified_issue_and_no_intent_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cmds, claims = stub_launch(tmp_path / "unused", monkeypatch)
    write_checkpoint(tmp_path, "built-slug", 1700)
    assert issue_only(tmp_path) == 0
    assert cmds[0][:4] == ["holon", "flow", "--issue", "Holon-Agentic-Coder/holon-agentic-coder#1700"]
    assert not any(part.endswith(".json") for part in cmds[0])
    assert claims == ["claim"]


def test_an_issue_only_launch_without_an_issue_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmds, _ = stub_launch(tmp_path, monkeypatch)
    assert run_holon_flow.run_flow(None, tmp_path, "claude-agent", "claude-opus-5-5") == 2
    assert cmds == []


def test_an_issue_only_resume_is_refused_because_it_needs_the_intent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cmds, _ = stub_launch(tmp_path, monkeypatch)
    assert issue_only(tmp_path, checkpoint=Path(CHECKPOINT)) == 2
    assert cmds == []


def test_success_without_a_discoverable_checkpoint_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_launch(tmp_path, monkeypatch)
    assert issue_only(tmp_path) == 1


def test_an_explicit_intent_still_passes_the_intent_path_and_no_issue_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cmds, _ = stub_launch(tmp_path, monkeypatch)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a, **k: None)
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5")
    assert code == 0
    assert cmds[0][:3] == ["holon", "flow", str(intent_path)]
    assert "--issue" not in cmds[0]


def test_the_provisional_slug_names_the_repo_and_number() -> None:
    assert flow_issue_only.provisional_slug(ISSUE) == "issue-holon-agentic-coder-1700"
    assert flow_issue_only.provisional_slug("Holon-Agentic-Coder/" + ISSUE) == "issue-holon-agentic-coder-1700"


def test_discovery_matches_the_issue_number_and_ignores_other_work_items(tmp_path: Path) -> None:
    write_checkpoint(tmp_path / "flow-a", "slug-a", 1700)
    write_checkpoint(tmp_path / "flow-b", "slug-b", 99)
    target = tmp_path / "main"
    target.mkdir()
    assert flow_issue_only.discovered_slug(target, ISSUE, 0.0) == "slug-a"
    assert flow_issue_only.discovered_slug(target, ISSUE, 9e12) is None


@pytest.mark.parametrize(
    "shape",
    [{"intent_slug": "older", "intent": {"work_item": 1700}}, {"intent_slug": "oldest", "work_item": 1700}],
)
def test_discovery_still_reads_the_older_checkpoint_shapes(tmp_path: Path, shape: dict[str, object]) -> None:
    write_checkpoint(tmp_path / "flow-a", str(shape["intent_slug"]), 1700, shape)
    target = tmp_path / "main"
    target.mkdir()
    assert flow_issue_only.discovered_slug(target, ISSUE, 0.0) == shape["intent_slug"]
