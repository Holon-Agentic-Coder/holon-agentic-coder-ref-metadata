import json
import subprocess
import sys
from pathlib import Path

import harness_commit
import install_git_hooks
import invariant_registry as registry
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"

AGENTS_TEXT = (ROOT / "AGENTS.md").read_text()
ENTRIES = registry.load_registry()


def test_every_hard_rule_maps_to_a_registry_entry() -> None:
    assert registry.unmapped_hard_rules(ENTRIES, AGENTS_TEXT) == []
    assert registry.dangling_agents_rules(ENTRIES, AGENTS_TEXT) == []


def test_every_referenced_check_exists() -> None:
    problems = [problem for entry in ENTRIES for problem in registry.entry_problems(entry)]
    assert problems == []


def test_missing_and_partial_entries_name_an_open_issue() -> None:
    problems = [problem for entry in ENTRIES for problem in registry.issue_problems(entry)]
    assert problems == []


def test_the_registry_covers_every_maintainer_invariant() -> None:
    required = {
        "self-explaining-code",
        "clock-read-utc-timestamps",
        "three-append-only-ledgers",
        "no-harness-references-in-targets",
        "intent-scope-lists-files-only",
        "git-safety",
        "no-attribution-trailers",
        "main-worktrees-untouched",
        "forbidden-flow-flags",
        "budget-authorisation",
        "every-review-finding-actioned",
        "flow-concurrency",
        "tests-only-via-uv-run-pytest",
        "format-before-commit",
        "never-merge-into-main",
        "new-invariant-lands-with-its-check",
    }
    assert required - {entry["id"] for entry in ENTRIES} == set()


def test_entry_ids_are_unique() -> None:
    identifiers = [entry["id"] for entry in ENTRIES]
    assert len(identifiers) == len(set(identifiers))


def test_a_new_hard_rule_without_an_entry_fails() -> None:
    extended = AGENTS_TEXT.replace("\n---\n\n## 🚀", "\n- **Brand new rule**: something.\n\n---\n\n## 🚀", 1)
    assert "Brand new rule" in registry.unmapped_hard_rules(ENTRIES, extended)


def test_a_removed_hard_rule_leaves_a_dangling_entry() -> None:
    shortened = AGENTS_TEXT.replace("- **Tests**:", "- **Renamed**:", 1)
    assert registry.dangling_agents_rules(ENTRIES, shortened) == ["Tests"]
    assert "Renamed" in registry.unmapped_hard_rules(ENTRIES, shortened)


@pytest.mark.parametrize(
    "check",
    [
        "test:tests/test_git_guard.py::test_no_such_test",
        "test:tests/test_no_such_file.py::test_x",
        "hook:.agents/hooks/no-such-hook",
        "script:.agents/scripts/no_such_script.py",
        "workflow:.github/workflows/test-hygiene.yml#no-such-job",
        "workflow:.github/workflows/no-such.yml#hygiene",
        "tool:something",
    ],
)
def test_a_dangling_check_is_reported(check) -> None:
    assert registry.resolve_check(check, ROOT) is not None


def test_a_resolvable_check_passes() -> None:
    assert registry.resolve_check("workflow:.github/workflows/test-hygiene.yml#hygiene", ROOT) is None
    assert registry.resolve_check("test:tests/test_git_guard.py::test_blocked_forms", ROOT) is None


def _target_entry() -> dict:
    return {
        "id": "target-backed",
        "status": "enforced",
        "runs_at": ["ci"],
        "checks": ["script:apps/holon-coherence/main/scripts/check_no_harness_references.py"],
    }


def test_target_checks_are_verified_where_the_targets_are_checked_out(tmp_path) -> None:
    entry = _target_entry()
    check_file = tmp_path / "apps" / "holon-coherence" / "main" / "scripts" / "check_no_harness_references.py"
    check_file.parent.mkdir(parents=True)
    check_file.write_text("#!/usr/bin/env python3\n")
    assert registry.entry_problems(entry, tmp_path) == []
    check_file.unlink()
    assert registry.entry_problems(entry, tmp_path) == [
        "target-backed: file missing: apps/holon-coherence/main/scripts/check_no_harness_references.py"
    ]


def test_target_checks_are_counted_as_unverified_without_a_target_checkout(tmp_path) -> None:
    entry = _target_entry()
    assert registry.entry_problems(entry, tmp_path) == []
    assert registry.unverifiable_target_checks([entry], tmp_path) == entry["checks"]
    assert registry.unverifiable_target_checks([entry], ROOT) == [] or not (ROOT / "apps").is_dir()


def test_a_target_check_outside_a_main_worktree_fails_even_without_the_checkout(tmp_path) -> None:
    entry = _target_entry()
    entry["checks"] = ["script:apps/holon-coherence/feature/scripts/check_no_harness_references.py"]
    assert registry.entry_problems(entry, tmp_path) == [
        "target-backed: target check outside a main worktree: "
        "script:apps/holon-coherence/feature/scripts/check_no_harness_references.py"
    ]


def test_enforced_without_a_check_and_bad_status_are_reported() -> None:
    entry = {"id": "x", "status": "enforced", "runs_at": ["ci"], "checks": []}
    assert registry.entry_problems(entry, ROOT) == ["x: enforced without a check"]
    assert registry.entry_problems({"id": "y", "status": "done", "runs_at": ["ci"]}, ROOT)


def test_missing_without_an_issue_or_with_a_closed_issue_is_reported() -> None:
    states = {"repo#1": "CLOSED", "repo#2": "OPEN"}
    assert registry.issue_problems({"id": "a", "status": "missing", "issues": []}, states.get)
    assert registry.issue_problems({"id": "b", "status": "partial", "issues": ["repo#1"]}, states.get)
    assert registry.issue_problems({"id": "c", "status": "missing", "issues": ["repo#9"]}, states.get)
    assert registry.issue_problems({"id": "d", "status": "missing", "issues": ["repo#2"]}, states.get) == []
    assert registry.issue_problems({"id": "e", "status": "enforced", "issues": []}, states.get) == []


def test_an_issue_reference_must_be_written_repo_hash_number() -> None:
    problems = registry.issue_problems({"id": "a", "status": "missing", "issues": ["0575", "repo#7"]})
    assert problems == ["a: issue '0575' must be written repo#N"]


def test_the_live_state_reader_asks_gh_for_the_named_repository(monkeypatch) -> None:
    seen: list[list[str]] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, stdout='{"state": "OPEN"}', stderr="")

    monkeypatch.setattr(registry.subprocess, "run", fake_run)
    assert registry.gh_issue_state("holon-agentic-coder#880") == "OPEN"
    assert seen[0][seen[0].index("--repo") + 1] == "Holon-Agentic-Coder/holon-agentic-coder"
    assert registry.gh_issue_state("not-a-reference") is None


def test_the_loader_rejects_unsupported_syntax(tmp_path) -> None:
    path = tmp_path / "bad.yml"
    path.write_text("invariants:\n  - id: a\n  # a comment\n")
    with pytest.raises(ValueError):
        registry.load_registry(path)


def test_the_script_exits_zero_on_the_real_registry() -> None:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "invariant_registry.py")], capture_output=True, text=True
    )
    assert completed.returncode == 0, completed.stderr


def test_agents_md_and_the_registry_reference_the_installer() -> None:
    assert ".agents/scripts/install_git_hooks.py" in AGENTS_TEXT
    assert any(
        ".agents/scripts/install_git_hooks.py" in entry.get("checks", [""])[0]
        for entry in ENTRIES
        if entry["id"] == "hooks-installed"
    )


def test_installer_is_idempotent_and_installs_every_hook(tmp_path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
    (source / "commit-msg").write_text("#!/bin/sh\nexit 0\n")
    target = tmp_path / "hooks"
    assert install_git_hooks.install_hooks(source, target) == ["commit-msg", "pre-commit"]
    assert install_git_hooks.install_hooks(source, target) == []
    (source / "pre-commit").write_text("#!/bin/sh\nexit 1\n")
    assert install_git_hooks.install_hooks(source, target) == ["pre-commit"]
    assert (target / "pre-commit").read_text().endswith("exit 1\n")
    assert (target / "commit-msg").stat().st_mode & 0o100


def test_the_real_hooks_directory_resolves_inside_git() -> None:
    assert install_git_hooks.git_hooks_directory(ROOT).name == "hooks"


def test_check_flag_reports_missing_stale_and_non_executable_hooks(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".agents" / "hooks").mkdir(parents=True)
    (repo / ".agents" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
    (repo / ".agents" / "hooks" / "commit-msg").write_text("#!/bin/sh\nexit 0\n")
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    hooks_dir = install_git_hooks.git_hooks_directory(repo)

    assert install_git_hooks.main(["--check", "--repo", str(repo)]) == 1
    assert install_git_hooks.main(["--repo", str(repo)]) == 0
    assert install_git_hooks.main(["--check", "--repo", str(repo)]) == 0

    (hooks_dir / "pre-commit").write_text("#!/bin/sh\nexit 9\n")
    assert install_git_hooks.main(["--check", "--repo", str(repo)]) == 1

    install_git_hooks.main(["--repo", str(repo)])
    (hooks_dir / "commit-msg").chmod(0o644)
    assert install_git_hooks.main(["--check", "--repo", str(repo)]) == 1


def test_session_start_registers_hook_installer_and_harness_commit_checks_hooks(tmp_path: Path) -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    session_cmds = [h["command"] for entry in settings["hooks"]["SessionStart"] for h in entry["hooks"]]
    assert any("install_git_hooks.py" in cmd for cmd in session_cmds)

    repo = tmp_path / "harness"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "docs/harness-test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    (repo / "seed.txt").write_text("seed\n")
    subprocess.run(["git", "-C", str(repo), "add", "seed.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "seed"], check=True)
    (repo / ".agents" / "hooks").mkdir(parents=True)
    (repo / ".agents" / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
    (repo / "a.txt").write_text("hi\n")
    with pytest.raises(harness_commit.HarnessCommitError, match="git hooks are missing or stale"):
        harness_commit.commit_and_push(repo, "msg", ["a.txt"], push=False, formatter=lambda *_: None)
    install_git_hooks.main(["--repo", str(repo)])
    sha = harness_commit.commit_and_push(repo, "msg", ["a.txt"], push=False, formatter=lambda *_: None)
    assert sha
