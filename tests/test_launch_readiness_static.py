from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import issue_ref
import launch_readiness
import local_proto_runner
import pytest
from github_issue_fakes import fake_issue_bodies
from test_launch_readiness import commit_file, fake_gh, git, install_fake_holon, isolated_git, make_repo, open_pr

__all__ = ["fake_gh", "isolated_git"]

ISSUE_956 = "holon-agentic-coder#956"


def _seed_issue_and_coverage(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    issue: str,
    slug: str,
    acceptance: str,
    *,
    include_full_suite: bool = False,
) -> None:
    fake_issue_bodies(
        monkeypatch,
        {issue: f"# Static test\n\n## Notes\n\n## Acceptance\n\n- [ ] {acceptance}\n\n## Resolution\n"},
    )
    todo_dir = root / "todo"
    todo_dir.mkdir(parents=True, exist_ok=True)
    coverage: dict[str, object] = {acceptance: acceptance}
    if include_full_suite:
        coverage["full_suite"] = {"base_sha": "abcdef1", "exit_code": 0, "passed": 10, "failed": 0}
    (todo_dir / f"intent-coverage-{issue_ref.issue_key(issue)}-{slug}.json").write_text(
        json.dumps(coverage), encoding="utf-8"
    )


def test_static_only_skips_prototype_and_full_suite_while_enforcing_static_checks(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", tmp_path)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "src/pkg/core.py", "def compute() -> int:\n    return 1\n")
    commit_file(main, "src/pkg/helper.py", "from pkg.core import compute\n")
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    _seed_issue_and_coverage(
        tmp_path, monkeypatch, ISSUE_956, "static-ok", "Update compute behaviour in core", include_full_suite=False
    )
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "static-ok",
                "goal": "Update compute behaviour in core.",
                "scope": ["src/pkg/core.py"],
                "out_of_scope": ["src/pkg/helper.py"],
                "acceptance_criteria": ["Update compute behaviour in core"],
            }
        ),
        encoding="utf-8",
    )

    opted_in = ["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_956, "--full-suite"]
    assert launch_readiness.main(opted_in) == 1
    out = capsys.readouterr().out
    assert "full-suite" in out
    assert "prototype patch" not in out
    monkeypatch.setenv("HOLON_LAUNCH_FULL_SUITE", "1")
    assert launch_readiness.main(opted_in[:-1]) == 1
    assert "full-suite" in capsys.readouterr().out
    monkeypatch.delenv("HOLON_LAUNCH_FULL_SUITE")

    assert launch_readiness.main(opted_in[:-1]) == 0
    assert "Static-only launch readiness active" in capsys.readouterr().out

    assert (
        launch_readiness.main(
            ["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_956, "--static-only"]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "Static-only launch readiness active" in out
    assert "Advisory (static import neighbours): src/pkg/helper.py" in out


def test_static_only_still_refuses_budget_compatibility_coverage_and_overlap(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", tmp_path)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "src/big.py", "\n".join(f"x{i} = {i}" for i in range(330)) + "\n")
    commit_file(
        main, "holon-config/hygiene/module_budgets.json", json.dumps({"default_max_lines": 350, "overrides": {}})
    )
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    _seed_issue_and_coverage(tmp_path, monkeypatch, ISSUE_956, "static-bad", "Covered item")
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "static-bad",
                "goal": "Introduce a new gate in src/big.py",
                "scope": ["src/big.py"],
                "acceptance_criteria": ["Unrelated text"],
            }
        ),
        encoding="utf-8",
    )
    assert (
        launch_readiness.main(
            ["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_956, "--static-only"]
        )
        == 1
    )
    out = capsys.readouterr().out
    assert "intent-coverage" in out
    assert "Refused (compatibility)" in out
    assert "Refused (budget-headroom)" in out

    fake_gh(prs=[open_pr(42, "feat-big")], files={"42": ["src/big.py"]})
    assert (
        launch_readiness.main(
            ["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_956, "--static-only"]
        )
        == 1
    )
    assert "Overlap in owner/target" in capsys.readouterr().out


def test_env_var_auto_enables_static_only_while_preserving_explicit_prototype(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", tmp_path)
    monkeypatch.setenv("HOLON_LAUNCH_STATIC_ONLY", "1")
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "src/mod.py", "def _secret() -> int:\n    return 1\n")
    commit_file(main, "src/other.py", "def caller() -> int:\n    return 1\n")
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    _seed_issue_and_coverage(tmp_path, monkeypatch, ISSUE_956, "env-static", "Refactor mod")
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "env-static",
                "goal": "Refactor mod.",
                "scope": ["src/other.py"],
                "acceptance_criteria": ["Refactor mod"],
            }
        ),
        encoding="utf-8",
    )
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_956]) == 0
    assert "Static-only launch readiness active" in capsys.readouterr().out

    patch = tmp_path / "explicit.patch"
    patch.write_text(
        "diff --git a/src/other.py b/src/other.py\n"
        "--- a/src/other.py\n"
        "+++ b/src/other.py\n"
        "@@ -1,2 +1,3 @@\n"
        "+from src.mod import _secret\n"
        " def caller() -> int:\n"
        "     return 1\n",
        encoding="utf-8",
    )
    assert (
        launch_readiness.main(
            [
                "--repo",
                str(main.parent),
                "--intent",
                str(intent_path),
                "--issue",
                ISSUE_956,
                "--prototype",
                str(patch),
            ]
        )
        == 1
    )
    out = capsys.readouterr().out
    assert "full-suite" in out
    assert "prototype private-names" in out


def test_local_proto_runner_resolves_model_and_invokes_pi_agent(tmp_path: Path) -> None:
    def fake_probe(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if cmd[:3] == ["holon", "models", "--json"]:
            return subprocess.CompletedProcess(
                cmd, 0, stdout=json.dumps([{"canonical_model": "local-qwen-test"}]), stderr=""
            )
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout=("diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n@@ -1 +1 @@\n-x = 1\n+x = 2\n"),
            stderr="",
        )

    assert local_proto_runner.resolve_local_model(env={"HOLON_LOCAL_MODEL": "custom-local"}) == "custom-local"
    assert local_proto_runner.resolve_local_model(env={}, runner=fake_probe) == "local-qwen-test"

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py"]}), encoding="utf-8")
    main_wt = tmp_path / "main"
    main_wt.mkdir()
    with pytest.raises(ValueError, match="main worktree"):
        local_proto_runner.generate_prototype(intent_path, main_wt, model="local-qwen-test")

    flow_wt = tmp_path / "flow-demo"
    flow_wt.mkdir()
    patch_out = tmp_path / "todo" / "prototype-demo.patch"
    dry = local_proto_runner.generate_prototype(
        intent_path, flow_wt, patch_out, model="local-qwen-test", dry_run=True, env={}
    )
    assert dry["dry_run"] is True
    assert dry["command"][:3] == ["holon", "execute", "--target-worktree"]
    assert not patch_out.exists()

    seen_env: dict[str, str] = {}

    def capture_runner(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        env_arg = kwargs.get("env")
        if isinstance(env_arg, dict):
            seen_env.update(env_arg)
        return fake_probe(cmd)

    res = local_proto_runner.generate_prototype(
        intent_path, flow_wt, patch_out, mode="pi", runner=capture_runner, env={}
    )
    assert res["dry_run"] is False
    assert res["command"][:3] == ["pi", "--model", "local-qwen-test"]
    assert seen_env["HOLON_LOCAL_LLM"] == "1"
    assert patch_out.is_file()
