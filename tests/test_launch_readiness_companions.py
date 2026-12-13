import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import launch_readiness  # noqa: E402
from launch_readiness_assumptions import assumption_schema_refusal  # noqa: E402
from launch_readiness_companions import companion_report  # noqa: E402
from test_launch_readiness import commit_file, fake_gh, git, install_fake_holon, isolated_git, make_repo  # noqa: E402

__all__ = ["fake_gh", "isolated_git"]


def _commit_and_update_main(main: Path, files: dict[str, str]) -> None:
    for path, content in files.items():
        commit_file(main, path, content)
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")


def test_cf_0147_boundary_symbol_caller_scan_refuses_omitted_test(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "src/holon_coherence/scrubbing.py": "def scrub_payload(payload, max_depth=1):\n    return payload\n",
            "tests/test_scrubbing.py": "from holon_coherence.scrubbing import scrub_payload\n",
            "tests/test_mitm_addon_wire_and_edge.py": (
                "from holon_coherence.scrubbing import scrub_payload\n"
                "def test_max_depth_guard():\n"
                "    assert scrub_payload({}, max_depth=0) == {}\n"
            ),
        },
    )
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "coh-wire-log-redaction-fixes",
                "goal": "Change scrub_payload(..., max_depth=0) boundary behaviour to fail closed.",
                "scope": ["src/holon_coherence/scrubbing.py", "tests/test_scrubbing.py"],
            }
        )
    )
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Symbol caller: tests/test_mitm_addon_wire_and_edge.py" in out
    assert "Refused (excluded companion): tests/test_mitm_addon_wire_and_edge.py" in out


def test_cf_0151_container_env_characterisation_snapshots_refused(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "apps/sandbox-executor/src/sandbox_executor/launcher/container_env.py": (
                "def forwarded_env(agent):\n    return ['HOLON_AGENT_ID=' + agent]\n"
            ),
            "apps/sandbox-executor/tests/test_container_launch_characterisation.py": (
                "def test_snapshot():\n    assert dict(env_file_lines=['HOLON_AGENT_ID=a'])\n"
            ),
        },
    )
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "hac-container-agent-stall-env",
                "goal": "Update forwarded_env() in container_env.py to emit HOLON_AGENT alongside HOLON_AGENT_ID.",
                "scope": ["apps/sandbox-executor/src/sandbox_executor/launcher/container_env.py"],
            }
        )
    )
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "apps/sandbox-executor/tests/test_container_launch_characterisation.py" in out


def test_cf_0155_adapter_operation_requires_gitforge_trio_unless_standalone_or_acked(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "apps/sandbox-executor/src/sandbox_executor/flow/github/adapter.py": "class GhAdapter:\n    pass\n",
            "apps/sandbox-executor/src/sandbox_executor/flow/github/forge.py": "class GitForge:\n    pass\n",
            "apps/sandbox-executor/tests/flow/github/fake_github.py": "class FakeGitHub:\n    pass\n",
            "apps/sandbox-executor/tests/flow/github/test_forge_protocol.py": "def test_protocol():\n    pass\n",
        },
    )
    intent_data: dict[str, Any] = {
        "slug": "hac-pr-hold-clear-on-approved",
        "goal": "Add a new GitHub operation in adapter.py to clear PR hold comments.",
        "scope": ["apps/sandbox-executor/src/sandbox_executor/flow/github/adapter.py"],
    }
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "flow/github/forge.py" in out
    assert "fake_github.py" in out
    assert "test_forge_protocol.py" in out

    intent_data["constraints"] = ["Keep the new helper as a standalone module-level helper outside GitForge."]
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0


def test_cf_0154_persisted_verdict_change_requires_records_and_clean_tree_test(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "apps/sandbox-executor/src/sandbox_executor/flow/review/diff_gate_reuse.py": "def reuse():\n    pass\n",
            "apps/sandbox-executor/src/sandbox_executor/flow/review/records.py": "def serialize():\n    pass\n",
            "apps/sandbox-executor/tests/flow/review/test_carried_finding_clean_tree.py": (
                "def test_clean():\n    pass\n"
            ),
        },
    )
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(
        json.dumps(
            {
                "slug": "hac-s4-diffgate-reuse",
                "goal": "Persist ReviewerResult and persisted verdict in review_state when diff gate holds.",
                "scope": ["apps/sandbox-executor/src/sandbox_executor/flow/review/diff_gate_reuse.py"],
            }
        )
    )
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "flow/review/records.py" in out
    assert "test_carried_finding_clean_tree.py" in out


def test_intent_check_json_flag_and_whitespace_ack_are_handled(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("shutil.which", lambda name: None if name == "holon" else "/usr/bin/" + name)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "src/pkg/mod.py": "x = 1\n",
            "src/pkg/companion.py": "from pkg import mod\n",
        },
    )
    check_json = tmp_path / "intent-check.json"
    check_json.write_text(
        json.dumps(
            {
                "missing": [],
                "proposed": [{"path": "src/pkg/companion.py", "reason": "imports mod", "source": "src/pkg/mod.py"}],
                "warnings": [],
            }
        )
    )
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "s", "goal": "Retire pkg.mod helper.", "scope": ["src/pkg/mod.py"]}))

    args = [
        "--repo",
        str(main.parent),
        "--intent",
        str(intent_path),
        "--intent-check-json",
        str(check_json),
        "--ack-excluded-companions",
        "   ",
    ]
    assert launch_readiness.main(args) == 1
    assert "Refused (excluded companion): src/pkg/companion.py" in capsys.readouterr().out


def test_assumption_schema_validation_covers_stage1_edge_cases() -> None:
    assert assumption_schema_refusal({"slug": "s"}) is None
    assert assumption_schema_refusal({"assumptions": []}) is None
    assert assumption_schema_refusal({"assumptions": "not-a-list"}) is not None

    dict_keyed = {
        "assumptions": ["All callers checked."],
        "assumption_validation": {"All callers checked.": "Unit test"},
        "assumption_risk": {
            "All callers checked.": {
                "likelihood": "low",
                "testability": "testable",
                "score": 2,
                "response": "fail fast",
            }
        },
    }
    assert assumption_schema_refusal(dict_keyed) is None

    unmitigated = {
        "assumptions": [{"id": "A1", "statement": "External rate limit stays constant.", "impact": "low"}],
        "assumption_validation": [{"assumption_id": "A1", "method": "Manual check"}],
        "assumption_risk": [
            {
                "assumption_id": "A1",
                "likelihood": "high",
                "testability": "untestable",
                "score": 9,
                "response": "monitor",
                "pr_question": "Confirm limit?",
            }
        ],
    }
    refusal = assumption_schema_refusal(unmitigated)
    assert refusal is not None
    assert "requires a 'mitigation'" in refusal
    assert "cannot use 'pr_question' with 'low' impact" in refusal


def test_0648_gate_failure_outside_scope_refuses_with_file_list(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "src/in_scope.py": "x = 1\n",
            "src/mitm_addon.py": "x = 'bad'\n",
            "src/proxy/routing.py": "y = 'bad'\n",
        },
    )
    bin_dir = tmp_path / "gate_bin"
    bin_dir.mkdir()
    fake_mypy = bin_dir / "fake-mypy"
    fake_mypy.write_text(
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "print('src/mitm_addon.py:1: error: incompatible types')\n"
        "print('src/proxy/routing.py:1: error: incompatible types')\n"
        "sys.exit(1)\n"
    )
    fake_mypy.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")

    intent_path = tmp_path / "intent.json"
    intent_data = {
        "slug": "coh-mypy-src-gate",
        "goal": "Enable mypy gate on src/.",
        "scope": ["src/in_scope.py"],
        "gate_commands": ["fake-mypy src/"],
    }
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Refused (gate failure outside scope)" in out
    assert "src/mitm_addon.py" in out and "src/proxy/routing.py" in out

    intent_data["scope"] = ["src/in_scope.py", "src/mitm_addon.py", "src/proxy/routing.py"]
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0


def test_0648_ledger_file_requires_every_repository_reader_in_scope(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    _commit_and_update_main(
        main,
        {
            "src/writer.py": "LEDGER = 'transactions.jsonl'\n",
            "src/reader.py": "def load():\n    return open('transactions.jsonl').read()\n",
        },
    )
    intent_path = tmp_path / "intent.json"
    intent_data = {
        "slug": "coh-tx-ledger-schema",
        "goal": "Update transactions.jsonl row parsing.",
        "scope": ["src/writer.py"],
    }
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Ledger reader: src/reader.py" in out
    assert "Refused (excluded companion): src/reader.py" in out

    intent_data["scope"] = ["src/writer.py", "src/reader.py"]
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0


def test_0648_oversized_intent_surfaces_split_advisory(tmp_path: Path) -> None:
    intent = {
        "slug": "big",
        "goal": "Large refactor.",
        "scope": [f"src/f{i}.py" for i in range(13)],
        "acceptance_criteria": [f"item {i}" for i in range(9)],
    }
    surfaced, refusals = companion_report(intent, None, None)
    assert refusals == []
    assert any("Advisory (intent-size)" in line for line in surfaced)
