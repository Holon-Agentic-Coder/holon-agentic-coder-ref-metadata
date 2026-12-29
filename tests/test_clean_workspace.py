import contextlib
import fcntl
import json
import os
import re
import time
from collections.abc import Callable, Generator
from pathlib import Path

import clean_workspace
import clean_workspace_git
import pytest
from call_stub import stub_attribute

THREE_DAYS = 3 * 24 * 3600
ISSUE_STATES: dict[int, str] = {}


@pytest.fixture(autouse=True)
def issue_states(monkeypatch: pytest.MonkeyPatch) -> None:
    ISSUE_STATES.clear()
    monkeypatch.setattr("clean_workspace_todo.issue_state_via_gh", lambda ref: ISSUE_STATES.get(ref.number, "OPEN"))


def _intent_text(name: str) -> str:
    match = re.match(r"^intent-([0-9]+)-", name)
    if match is None:
        return "{}"
    number = int(match.group(1))
    url = f"https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/{number}"
    return json.dumps({"issue_number": number, "issue_url": url})


def _age(path: Path, seconds: float = THREE_DAYS) -> None:
    old = time.time() - seconds
    os.utime(path, (old, old))


def _write_checkpoint(root: Path, repo: str, slug: str, payload: dict) -> Path:
    flow_dir = root / "apps" / repo / f"flow-{slug}" / ".holon" / "flow"
    flow_dir.mkdir(parents=True)
    checkpoint = flow_dir / f"checkpoint-{slug}.json"
    checkpoint.write_text(json.dumps({"intent_slug": slug, **payload}), encoding="utf-8")
    return checkpoint


def _aged_todo_files(root: Path, *names: str) -> dict[str, Path]:
    todo_dir = root / "todo"
    todo_dir.mkdir(exist_ok=True)
    paths = {}
    for name in names:
        path = todo_dir / name
        path.write_text(_intent_text(name), encoding="utf-8")
        _age(path)
        paths[name] = path
    return paths


@contextlib.contextmanager
def _held_flock(path: Path) -> Generator[None]:
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


class TestHelperFunctions:
    def test_run_cmd_success(self) -> None:
        code, stdout, stderr = clean_workspace.run_cmd(["echo", "hello"])
        assert code == 0
        assert stdout == "hello"
        assert stderr == ""

    def test_run_cmd_failure(self) -> None:
        code, _, stderr = clean_workspace.run_cmd(["non_existent_binary_12345"])
        assert code != 0
        assert len(stderr) > 0

    def test_format_rel(self, tmp_path) -> None:
        root = tmp_path / "repo"
        sub = root / "apps" / "proj"
        sub.mkdir(parents=True)

        assert clean_workspace.format_rel(sub, root) == "apps/proj"
        outside = tmp_path / "outside"
        assert clean_workspace.format_rel(outside, root) == str(outside)
        assert clean_workspace.format_rel(sub, None) == str(sub)

    def test_is_git_clean(self, tmp_path, monkeypatch) -> None:
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        mock_run.return_value = (0, "", "")
        assert clean_workspace.is_git_clean(tmp_path) is True

        mock_run.return_value = (0, " M file.txt", "")
        assert clean_workspace.is_git_clean(tmp_path) is False

        mock_run.return_value = (1, "", "error")
        assert clean_workspace.is_git_clean(tmp_path) is False

    def test_get_pr_status(self, monkeypatch) -> None:
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        mock_run.return_value = (0, "MERGED", "")
        status = clean_workspace.get_pr_status("org/repo", "feat/test")
        assert status == "MERGED"

        mock_run.return_value = (1, "", "not found")
        status = clean_workspace.get_pr_status("org/repo", "feat/unknown")
        assert status is None

    def test_get_pr_status_by_number(self, monkeypatch) -> None:
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        mock_run.return_value = (0, "OPEN", "")
        status = clean_workspace.get_pr_status_by_number("org/repo", "52")
        assert status == "OPEN"

        mock_run.return_value = (0, "MERGED", "")
        status = clean_workspace.get_pr_status_by_number("org/repo", "78")
        assert status == "MERGED"

    def test_only_harness_wide_files_are_permanent_in_subagent(self) -> None:
        for name in (".gitkeep", "coordination.json", "events.jsonl"):
            assert clean_workspace.is_permanent_subagent_file(name) is True
        for name in (
            "repo_pr52_coordination.json",
            "repo_pr52_state.json",
            "repo_pr52_loop_history.md",
            "repo_pr52_posted_review.md",
            "repo_pr52_consensus_review_iter_1_abc.md",
            "repo_pr52_diff.txt",
        ):
            assert clean_workspace.is_permanent_subagent_file(name) is False


class TestSubagentCleaning:
    @staticmethod
    def _aged(directory: Path, *names: str, seconds: float = THREE_DAYS, text: str = "x") -> dict[str, Path]:
        directory.mkdir(parents=True, exist_ok=True)
        paths = {}
        for name in names:
            path = directory / name
            path.write_text(text, encoding="utf-8")
            _age(path, seconds)
            paths[name] = path
        return paths

    @staticmethod
    def _states(**states: str) -> Callable[[str, str], str | None]:
        return lambda gh_repo, pr_num: states.get(f"{gh_repo.rsplit('/', 1)[-1]}#{pr_num}")

    def test_every_review_artifact_of_a_merged_pr_goes_and_open_or_recent_ones_stay(self, tmp_path) -> None:
        subagent_dir = tmp_path / ".subagent"
        merged = self._aged(
            subagent_dir,
            "holon-agentic-coder_pr78_state.json",
            "holon-agentic-coder_pr78_coordination.json",
            "holon-agentic-coder_pr78_posted_review.md",
            "holon-agentic-coder_pr78_loop_history.md",
            "holon-agentic-coder_pr78_consensus_review_iter_1_0aad2fc.md",
            "holon-coherence_pr12_resolver_iter_2.md",
        )
        kept = self._aged(
            subagent_dir,
            ".gitkeep",
            "coordination.json",
            "holon-agentic-coder_pr52_state.json",
            "holon-coherence_pr124_state.json",
            "local-llm-eval_pr3_state.json",
        )
        fresh = self._aged(subagent_dir, "holon-agentic-coder_pr78_review_iter_9.md", seconds=60)
        states = self._states(**{"holon-agentic-coder#78": "MERGED", "holon-coherence#12": "CLOSED"})
        states_open = {"holon-agentic-coder#52": "OPEN", "holon-coherence#124": "MERGED"}

        def pr_status(gh_repo: str, pr_num: str) -> str | None:
            return states(gh_repo, pr_num) or states_open.get(f"{gh_repo.rsplit('/', 1)[-1]}#{pr_num}")

        scope = clean_workspace.SubagentScope(keep_prs=frozenset({("holon-coherence", "124")}))
        dry = clean_workspace.clean_subagent_files(tmp_path, True, pr_status, scope=scope, commands=[])
        assert len(dry) == len(merged) and all(path.exists() for path in merged.values())

        why: list[str] = []
        removed = clean_workspace.clean_subagent_files(tmp_path, False, pr_status, scope=scope, kept=why, commands=[])

        assert sorted(removed) == sorted(f".subagent/{name}" for name in merged)
        assert not any(path.exists() for path in merged.values())
        assert all(path.exists() for path in [*kept.values(), *fresh.values()])
        assert any("pr52" in line and "OPEN" in line for line in why)
        assert any("pr124" in line and "held" in line for line in why)
        assert not any("local-llm-eval" in line for line in why)

    def test_archive_mode_moves_every_merged_pr_artifact_into_its_archive(self, tmp_path) -> None:
        subagent_dir = tmp_path / ".subagent"
        files = self._aged(
            subagent_dir, "holon-agentic-coder_pr78_state.json", "holon-agentic-coder_pr78_diff.txt", text="notes"
        )
        status = self._states(**{"holon-agentic-coder#78": "MERGED"})

        archived = clean_workspace.clean_subagent_files(tmp_path, False, status, archive=True, commands=[])

        archive_dir = subagent_dir / "holon-agentic-coder_pr78_archive"
        assert len(archived) == 2
        assert not any(path.exists() for path in files.values())
        assert all((archive_dir / name).read_text() == "notes" for name in files)

    def test_flow_state_goes_only_once_its_pr_is_finished_and_no_flow_holds_it(self, tmp_path) -> None:
        subagent_dir = tmp_path / ".subagent"
        url = "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/{}"
        payloads = {
            "flow_done_state.json": {"status": "completed", "pr_url": url.format(1)},
            "flow_open_state.json": {"status": "completed", "pr_url": url.format(2)},
            "flow_parked_state.json": {"status": "parked", "pr_url": url.format(1)},
            "flow_held_state.json": {"status": "completed", "pr_url": url.format(1)},
            "flow_locked_state.json": {"status": "completed", "pr_url": url.format(1)},
            "flow_nopr_state.json": {"status": "halted"},
        }
        for name, payload in payloads.items():
            self._aged(subagent_dir, name, text=json.dumps(payload))
        bare_dir = tmp_path / "apps" / "holon-coherence" / ".git"
        bare_dir.mkdir(parents=True)
        status = self._states(**{"holon-coherence#1": "MERGED", "holon-coherence#2": "OPEN"})
        scope = clean_workspace.SubagentScope(keep_slugs=frozenset({"held"}))

        with _held_flock(bare_dir / "holon-flow-run-locked.lock"):
            removed = clean_workspace.clean_subagent_files(tmp_path, False, status, scope=scope, commands=[])

        assert removed == [".subagent/flow_done_state.json"]
        assert sorted(path.name for path in subagent_dir.iterdir()) == sorted(set(payloads) - {"flow_done_state.json"})

    def test_stray_files_go_only_after_the_retention_window(self, tmp_path) -> None:
        subagent_dir = tmp_path / ".subagent"
        old = self._aged(subagent_dir, "install_holon_0280.log", seconds=40 * 86400)
        young = self._aged(subagent_dir, "ci_iter10.log", "events.jsonl", seconds=40 * 86400)
        _age(young["ci_iter10.log"], 5 * 86400)

        removed = clean_workspace.clean_subagent_files(tmp_path, False, self._states(), commands=[])

        assert removed == [".subagent/install_holon_0280.log"]
        assert not old["install_holon_0280.log"].exists()
        assert all(path.exists() for path in young.values())

    def test_a_targeted_scope_touches_only_the_named_prs_and_flows(self, tmp_path) -> None:
        subagent_dir = tmp_path / ".subagent"
        url = "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/{}"
        self._aged(subagent_dir, "holon-coherence_pr1_state.json", "holon-coherence_pr2_state.json")
        self._aged(subagent_dir, "install_holon_0280.log", seconds=40 * 86400)
        self._aged(subagent_dir, "flow_one_state.json", text=json.dumps({"pr_url": url.format(1)}))
        self._aged(subagent_dir, "flow_two_state.json", text=json.dumps({"pr_url": url.format(2)}))
        status = self._states(**{"holon-coherence#1": "MERGED", "holon-coherence#2": "MERGED"})
        scope = clean_workspace.SubagentScope(
            only_prs=frozenset({("holon-coherence", "1")}), only_slugs=frozenset({"one"})
        )

        removed = clean_workspace.clean_subagent_files(tmp_path, False, status, scope=scope, commands=[])

        assert sorted(removed) == [".subagent/flow_one_state.json", ".subagent/holon-coherence_pr1_state.json"]

    def test_prune_archived_subagent_bundles_retention(self, tmp_path) -> None:
        import os

        subagent_dir = tmp_path / ".subagent"
        archive_old = subagent_dir / "holon-agentic-coder_pr70_archive"
        archive_recent = subagent_dir / "holon-agentic-coder_pr78_archive"
        archive_old.mkdir(parents=True)
        archive_recent.mkdir(parents=True)

        now_ts = 1_800_000_000.0
        old_mtime = now_ts - (35 * 86400)
        recent_mtime = now_ts - (10 * 86400)

        old_file = archive_old / "holon-agentic-coder_pr70_diff.txt"
        old_file.touch()
        os.utime(old_file, (old_mtime, old_mtime))

        recent_file = archive_recent / "holon-agentic-coder_pr78_diff.txt"
        recent_file.touch()
        os.utime(recent_file, (recent_mtime, recent_mtime))

        perm_state = subagent_dir / "holon-agentic-coder_pr70_state.json"
        perm_state.touch()
        os.utime(perm_state, (old_mtime, old_mtime))

        dry_pruned = clean_workspace.prune_archived_subagent_bundles(
            tmp_path, dry_run=True, retention_days=30, now_ts=now_ts
        )
        assert len(dry_pruned) == 1
        assert old_file.exists()

        pruned = clean_workspace.prune_archived_subagent_bundles(
            tmp_path, dry_run=False, retention_days=30, now_ts=now_ts
        )
        assert len(pruned) == 1
        assert not old_file.exists()
        assert not archive_old.exists()
        assert recent_file.exists()
        assert perm_state.exists()


class TestTodoCleaning:
    def test_clean_todo_files(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        todo_dir = tmp_path / "todo"
        todo_dir.mkdir()

        gitkeep = todo_dir / ".gitkeep"
        gitkeep.touch()
        user_spec = todo_dir / "my_feature_design.md"
        user_spec.touch()

        intent = todo_dir / "intent-0052.json"
        intent.touch()
        debug_log = todo_dir / "run.log"
        debug_log.touch()
        temp_file = todo_dir / "test.tmp"
        temp_file.touch()
        for transient in (intent, debug_log, temp_file):
            _age(transient)

        dry_purged, dry_preserved = clean_workspace.clean_todo_files(tmp_path, dry_run=True)
        assert len(dry_purged) == 3
        assert intent.exists()
        assert debug_log.exists()
        assert temp_file.exists()

        purged, preserved = clean_workspace.clean_todo_files(tmp_path, dry_run=False)
        assert len(purged) == 3
        assert not intent.exists()
        assert not debug_log.exists()
        assert not temp_file.exists()

        assert gitkeep.exists()
        assert user_spec.exists()
        assert ".gitkeep" in preserved
        assert "my_feature_design.md" in preserved


class TestWorktreeAndDirCleaning:
    @pytest.fixture(autouse=True)
    def finished_pulls_without_a_card_and_working_backups(self, monkeypatch) -> None:
        # why: the directories here are no git repositories; test_cleanup_guard.py runs cards and backups on real ones
        stub_attribute(monkeypatch, clean_workspace, "pulls_of_head", return_value=[{"state": "MERGED", "body": ""}])
        stub_attribute(monkeypatch, clean_workspace_git, "save_worktree")
        stub_attribute(monkeypatch, clean_workspace_git, "bundle_refs")

    def test_clean_worktrees_with_force_and_relative_path(self, tmp_path, monkeypatch) -> None:
        mock_pr_status = stub_attribute(monkeypatch, clean_workspace, "get_pr_status")
        mock_clean = stub_attribute(monkeypatch, clean_workspace, "is_git_clean")
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / "bare.git"
        main_wt = tmp_path / "main"
        feature_wt = tmp_path / "fix-0001"
        feature_wt.mkdir(parents=True)

        porcelain = (
            f"worktree {main_wt}\nHEAD 123456\nbranch refs/heads/main\n\n"
            f"worktree {feature_wt}\nHEAD abcdef\nbranch refs/heads/fix-0001\n\n"
        )

        mock_clean.return_value = True
        mock_pr_status.return_value = "MERGED"

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            elif "worktree" in cmd and "remove" in cmd:
                assert "--force" in cmd
                return (0, "", "")
            elif "branch" in cmd and "-D" in cmd or "worktree" in cmd and "prune" in cmd:
                return (0, "", "")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        rm_wt, del_br = clean_workspace.clean_worktrees(bare_dir, main_wt, "org/repo", dry_run=False, root=tmp_path)

        assert "fix-0001" in rm_wt
        assert "fix-0001" in del_br

    def test_clean_orphaned_dirs(self, tmp_path, monkeypatch) -> None:
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / "bare.git"
        apps_dir = tmp_path / "apps"
        apps_dir.mkdir()

        registered_wt = apps_dir / "registered"
        registered_wt.mkdir()

        orphan_dir = apps_dir / "orphan_wt"
        orphan_dir.mkdir()

        porcelain = f"worktree {registered_wt}\nHEAD 123456\nbranch refs/heads/registered\n\n"

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            elif "status" in cmd:
                return (128, "", "fatal: this operation must be run in a work tree")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        dry_purged = clean_workspace.clean_orphaned_dirs(bare_dir, apps_dir, dry_run=True, root=tmp_path)
        assert len(dry_purged) == 1
        assert "orphan_wt" in dry_purged[0]
        assert orphan_dir.exists()

        purged = clean_workspace.clean_orphaned_dirs(bare_dir, apps_dir, dry_run=False, root=tmp_path)
        assert len(purged) == 1
        assert "apps/orphan_wt" in purged[0]
        assert not orphan_dir.exists()
        assert registered_wt.exists()

    def test_clean_worktrees_spares_parked_checkpoint_at_origin_main(self, tmp_path, monkeypatch) -> None:
        mock_pr_status = stub_attribute(monkeypatch, clean_workspace, "get_pr_status")
        mock_clean = stub_attribute(monkeypatch, clean_workspace, "is_git_clean")
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / ".git"
        bare_dir.mkdir()
        main_wt = tmp_path / "main"
        main_wt.mkdir()
        slug = "module-budget-default-350"
        flow_wt = tmp_path / f"flow-{slug}"
        cp_dir = flow_wt / ".holon" / "flow"
        cp_dir.mkdir(parents=True)
        (cp_dir / f"checkpoint-{slug}.json").write_text(
            json.dumps(
                {
                    "intent_slug": slug,
                    "current_stage": "plan",
                    "completed_stages": ["intent"],
                    "admission": {"status": "blocked"},
                }
            ),
            encoding="utf-8",
        )

        porcelain = (
            f"worktree {main_wt}\nHEAD 111111\nbranch refs/heads/main\n\n"
            f"worktree {flow_wt}\nHEAD 111111\nbranch refs/heads/flow-{slug}\n\n"
        )
        mock_clean.return_value = True
        mock_pr_status.return_value = None
        removed_calls: list[list[str]] = []

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            if "log" in cmd and "origin/main..HEAD" in cmd:
                return (0, "", "")
            if "worktree" in cmd and "remove" in cmd:
                removed_calls.append(cmd)
                return (0, "", "")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        rm_wt, del_br = clean_workspace.clean_worktrees(bare_dir, main_wt, "org/repo", dry_run=False, root=tmp_path)

        assert rm_wt == []
        assert del_br == []
        assert removed_calls == []
        assert flow_wt.exists()
        assert (cp_dir / f"checkpoint-{slug}.json").exists()

    def test_clean_worktrees_spares_live_flock_even_when_pr_merged(self, tmp_path, monkeypatch) -> None:
        mock_pr_status = stub_attribute(monkeypatch, clean_workspace, "get_pr_status")
        mock_clean = stub_attribute(monkeypatch, clean_workspace, "is_git_clean")
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / ".git"
        bare_dir.mkdir()
        main_wt = tmp_path / "main"
        main_wt.mkdir()
        slug = "agent-runner-spec-per-agent"
        flow_wt = tmp_path / f"flow-{slug}"
        flow_wt.mkdir()
        lock_path = bare_dir / f"holon-flow-run-{slug}.lock"

        porcelain = (
            f"worktree {main_wt}\nHEAD 111111\nbranch refs/heads/main\n\n"
            f"worktree {flow_wt}\nHEAD 222222\nbranch refs/heads/I-1795665991-{slug}/P-1/E-2/_\n\n"
        )
        mock_clean.return_value = True
        mock_pr_status.return_value = "MERGED"
        removed_calls: list[list[str]] = []

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            if "worktree" in cmd and "remove" in cmd:
                removed_calls.append(cmd)
                return (0, "", "")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            rm_wt, del_br = clean_workspace.clean_worktrees(bare_dir, main_wt, "org/repo", dry_run=False, root=tmp_path)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

        assert rm_wt == []
        assert del_br == []
        assert removed_calls == []
        assert flow_wt.exists()

    def test_clean_worktrees_spares_live_ps_runner_even_when_pr_merged(self, tmp_path, monkeypatch) -> None:
        mock_pr_status = stub_attribute(monkeypatch, clean_workspace, "get_pr_status")
        mock_clean = stub_attribute(monkeypatch, clean_workspace, "is_git_clean")
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / ".git"
        bare_dir.mkdir()
        main_wt = tmp_path / "main"
        main_wt.mkdir()
        slug = "live-ps-flow"
        flow_wt = tmp_path / f"flow-{slug}"
        flow_wt.mkdir()

        porcelain = (
            f"worktree {main_wt}\nHEAD 111111\nbranch refs/heads/main\n\n"
            f"worktree {flow_wt}\nHEAD 222222\nbranch refs/heads/I-1795665991-{slug}/P-1/E-2/_\n\n"
        )
        mock_clean.return_value = True
        mock_pr_status.return_value = "MERGED"

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if cmd[:1] == ["ps"]:
                chk = f"{flow_wt}/.holon/flow/checkpoint-{slug}.json"
                return (
                    0,
                    f"uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py --checkpoint {chk}",
                    "",
                )
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        rm_wt, del_br = clean_workspace.clean_worktrees(bare_dir, main_wt, "org/repo", dry_run=False, root=tmp_path)

        assert rm_wt == []
        assert del_br == []
        assert flow_wt.exists()

    def test_clean_orphaned_dirs_spares_parked_checkpoint_and_live_lock(self, tmp_path, monkeypatch) -> None:
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        apps_dir = tmp_path / "apps" / "holon-agentic-coder"
        bare_dir = apps_dir / ".git"
        bare_dir.mkdir(parents=True)

        parked_dir = apps_dir / "flow-parked-orphan"
        cp_dir = parked_dir / ".holon" / "flow"
        cp_dir.mkdir(parents=True)
        (cp_dir / "checkpoint-parked-orphan.json").write_text(
            json.dumps({"current_stage": "plan", "completed_stages": ["intent"]}),
            encoding="utf-8",
        )

        locked_dir = apps_dir / "flow-locked-orphan"
        locked_dir.mkdir()
        lock_path = bare_dir / "holon-flow-run-locked-orphan.lock"

        stale_dir = apps_dir / "stale-orphan"
        stale_dir.mkdir()

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, "", "")
            if "status" in cmd:
                return (128, "", "fatal: this operation must be run in a work tree")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            purged = clean_workspace.clean_orphaned_dirs(bare_dir, apps_dir, dry_run=False, root=tmp_path)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

        assert purged == ["apps/holon-agentic-coder/stale-orphan"]
        assert parked_dir.exists()
        assert locked_dir.exists()
        assert not stale_dir.exists()

    def test_clean_todo_files_spares_intents_for_active_or_parked_checkpoints(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        todo_dir = tmp_path / "todo"
        todo_dir.mkdir()

        parked_slug = "module-budget-default-350"
        parked_cp_dir = tmp_path / "apps" / "holon-agentic-coder" / f"flow-{parked_slug}" / ".holon" / "flow"
        parked_cp_dir.mkdir(parents=True)
        (parked_cp_dir / f"checkpoint-{parked_slug}.json").write_text(
            json.dumps(
                {
                    "intent_slug": parked_slug,
                    "current_stage": "plan",
                    "completed_stages": ["intent"],
                    "admission": {"status": "blocked"},
                }
            ),
            encoding="utf-8",
        )

        done_slug = "finished-flow"
        done_cp_dir = tmp_path / "apps" / "holon-agentic-coder" / f"flow-{done_slug}" / ".holon" / "flow"
        done_cp_dir.mkdir(parents=True)
        (done_cp_dir / f"checkpoint-{done_slug}.json").write_text(
            json.dumps(
                {
                    "intent_slug": done_slug,
                    "current_stage": "completed",
                    "completed_stages": ["intent", "plan", "execute", "review", "calibrate"],
                }
            ),
            encoding="utf-8",
        )

        parked_intent = todo_dir / f"intent-0489-{parked_slug}.json"
        parked_intent.write_text(json.dumps({"slug": parked_slug, "goal": "parked"}), encoding="utf-8")

        done_intent = todo_dir / f"intent-0500-{done_slug}.json"
        done_intent.write_text(json.dumps({"slug": done_slug, "goal": "done"}), encoding="utf-8")
        _age(parked_intent)
        _age(done_intent)

        purged, preserved = clean_workspace.clean_todo_files(tmp_path, dry_run=False)

        assert parked_intent.exists()
        assert parked_intent.name in preserved
        assert not done_intent.exists()
        assert done_intent.name in purged

    def test_clean_worktrees_removes_completed_checkpoint_when_pr_merged_and_unlocked(
        self, tmp_path, monkeypatch
    ) -> None:
        mock_pr_status = stub_attribute(monkeypatch, clean_workspace, "get_pr_status")
        mock_clean = stub_attribute(monkeypatch, clean_workspace, "is_git_clean")
        mock_run = stub_attribute(monkeypatch, clean_workspace, "run_cmd")
        bare_dir = tmp_path / ".git"
        bare_dir.mkdir()
        main_wt = tmp_path / "main"
        main_wt.mkdir()
        slug = "completed-flow"
        flow_wt = tmp_path / f"flow-{slug}"
        cp_dir = flow_wt / ".holon" / "flow"
        cp_dir.mkdir(parents=True)
        (cp_dir / f"checkpoint-{slug}.json").write_text(
            json.dumps(
                {
                    "intent_slug": slug,
                    "current_stage": "completed",
                    "completed_stages": ["intent", "plan", "execute", "review", "calibrate"],
                }
            ),
            encoding="utf-8",
        )

        blocked_slug = "blocked-context-state"
        blocked_wt = tmp_path / f"flow-{blocked_slug}"
        blocked_cp_dir = blocked_wt / ".holon" / "flow"
        blocked_cp_dir.mkdir(parents=True)
        (blocked_cp_dir / f"checkpoint-{blocked_slug}.json").write_text(
            json.dumps(
                {
                    "intent_slug": blocked_slug,
                    "current_stage": "plan",
                    "completed_stages": ["intent"],
                    "context": {"admission": {"state": "blocked"}},
                }
            ),
            encoding="utf-8",
        )

        porcelain = (
            f"worktree {main_wt}\nHEAD 111111\nbranch refs/heads/main\n\n"
            f"worktree {flow_wt}\nHEAD 222222\nbranch refs/heads/I-1795665991-{slug}/P-1/E-2/_\n\n"
            f"worktree {blocked_wt}\nHEAD 111111\nbranch refs/heads/flow-{blocked_slug}\n\n"
        )
        mock_clean.return_value = True
        mock_pr_status.side_effect = lambda _repo, br: "MERGED" if slug in br else None

        def fake_run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
            if "worktree" in cmd and "list" in cmd:
                return (0, porcelain, "")
            if "log" in cmd and "origin/main..HEAD" in cmd:
                return (0, "", "")
            return (0, "", "")

        mock_run.side_effect = fake_run_cmd

        rm_wt, del_br = clean_workspace.clean_worktrees(bare_dir, main_wt, "org/repo", dry_run=False, root=tmp_path)

        assert rm_wt == [f"flow-{slug}"]
        assert del_br == [f"I-1795665991-{slug}/P-1/E-2/_"]
        assert blocked_wt.exists()


class TestLiveFlowTodoAndRunLocks:
    def test_todo_cleanup_spares_logs_and_issue_side_files_of_an_active_checkpoint(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        _write_checkpoint(
            tmp_path,
            "holon-agentic-coder",
            "hac-live-fix",
            {"current_stage": "execute", "completed_stages": ["intent"]},
        )
        files = _aged_todo_files(
            tmp_path,
            "intent-0727-hac-live-fix.json",
            "intent-coverage-0727.json",
            "flow-hac-live-fix.log",
            "flow-hac-long-gone.log",
            "intent-coverage-0100.json",
        )

        purged, preserved = clean_workspace.clean_todo_files(tmp_path, dry_run=False)

        for live in ("intent-0727-hac-live-fix.json", "intent-coverage-0727.json", "flow-hac-live-fix.log"):
            assert files[live].exists()
            assert live in preserved
        assert sorted(purged) == ["flow-hac-long-gone.log", "intent-coverage-0100.json"]

    def test_todo_cleanup_spares_files_of_a_held_run_lock(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        bare_dir = tmp_path / "apps" / "holon-coherence" / ".git"
        bare_dir.mkdir(parents=True)
        files = _aged_todo_files(tmp_path, "flow-coh-held-run.log", "intent-coh-held-run.json", "flow-coh-free-run.log")

        with _held_flock(bare_dir / "holon-flow-run-coh-held-run.lock"):
            purged, _ = clean_workspace.clean_todo_files(tmp_path, dry_run=False)

        assert files["flow-coh-held-run.log"].exists()
        assert files["intent-coh-held-run.json"].exists()
        assert purged == ["flow-coh-free-run.log"]

    def test_todo_cleanup_spares_files_of_a_running_flow_process(self, tmp_path, monkeypatch) -> None:
        files = _aged_todo_files(
            tmp_path,
            "intent-0800-hac-running.json",
            "intent-coverage-0800.json",
            "flow-hac-running.log",
            "flow-hac-other.log",
        )
        runner = (
            f"python .agents/skills/holon_flow/scripts/run_holon_flow.py {tmp_path}/todo/intent-0800-hac-running.json "
            f"--issue holon-agentic-coder#800 --target-worktree {tmp_path}/apps/holon-agentic-coder/flow-hac-running"
        )

        stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[runner])
        purged, _ = clean_workspace.clean_todo_files(tmp_path, dry_run=False)

        assert files["intent-0800-hac-running.json"].exists()
        assert files["intent-coverage-0800.json"].exists()
        assert files["flow-hac-running.log"].exists()
        assert purged == ["flow-hac-other.log"]

    def test_todo_cleanup_spares_files_a_live_checkpoint_references(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        _write_checkpoint(
            tmp_path,
            "holon-agentic-coder",
            "hac-probe",
            {"current_stage": "review", "context": {"notes": "see todo/probe-findings.tmp"}},
        )
        files = _aged_todo_files(tmp_path, "probe-findings.tmp", "unrelated.tmp")

        purged, _ = clean_workspace.clean_todo_files(tmp_path, dry_run=False)

        assert files["probe-findings.tmp"].exists()
        assert purged == ["unrelated.tmp"]

    def test_todo_cleanup_spares_recently_modified_files_within_the_window(self, tmp_path, monkeypatch) -> None:
        _mock_ps = stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[])
        files = _aged_todo_files(tmp_path, "fresh.log", "stale.log")
        _age(files["fresh.log"], seconds=3600)

        purged, preserved = clean_workspace.clean_todo_files(tmp_path, dry_run=False, recent_hours=2)

        assert files["fresh.log"].exists()
        assert "fresh.log" in preserved
        assert purged == ["stale.log"]

        purged, _ = clean_workspace.clean_todo_files(tmp_path, dry_run=False, recent_hours=0.5)

        assert purged == ["fresh.log"]

    def test_prune_stale_run_locks_removes_only_unheld_locks_no_runner_names(self, tmp_path, monkeypatch) -> None:
        bare_dir = tmp_path / "apps" / "holon-agentic-coder" / ".git"
        bare_dir.mkdir(parents=True)
        stale = bare_dir / "holon-flow-run-hac-stale.lock"
        held = bare_dir / "holon-flow-run-hac-held.lock"
        named = bare_dir / "holon-flow-run-hac-starting.lock"
        for lock in (stale, held, named):
            lock.touch()
        runner = "holon flow todo/intent-hac-starting.json --target-worktree apps/holon-agentic-coder/flow-hac-starting"

        stub_attribute(monkeypatch, clean_workspace, "_list_process_commands", return_value=[runner])
        with _held_flock(held):
            dry_pruned, _ = clean_workspace.prune_stale_run_locks(tmp_path, dry_run=True)
            assert dry_pruned == ["[dry-run] apps/holon-agentic-coder/.git/holon-flow-run-hac-stale.lock"]
            assert stale.exists()

            pruned, kept = clean_workspace.prune_stale_run_locks(tmp_path, dry_run=False)

        assert pruned == ["apps/holon-agentic-coder/.git/holon-flow-run-hac-stale.lock"]
        assert sorted(kept) == [
            "apps/holon-agentic-coder/.git/holon-flow-run-hac-held.lock",
            "apps/holon-agentic-coder/.git/holon-flow-run-hac-starting.lock",
        ]
        assert not stale.exists()
        assert held.exists()
        assert named.exists()


class TestCliMain:
    def test_cli_dry_run_flag(self, monkeypatch, tmp_path) -> None:
        stub_attribute(monkeypatch, clean_workspace, "run_cmd", return_value=(0, "", ""))
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("sys.argv", ["clean_workspace.py", "--dry-run", "--todo-only"])
        mock_todo = stub_attribute(monkeypatch, clean_workspace, "clean_todo_files", return_value=([], []))
        clean_workspace.main()
        assert len(mock_todo.calls) == 1
        assert mock_todo.call_args[0][1] is True


class TestFlowTodoCleaning:
    def test_a_merged_flow_of_a_closed_issue_loses_its_intent_coverage_logs_and_attempts(self, tmp_path) -> None:
        ISSUE_STATES[800] = "CLOSED"
        files = _aged_todo_files(
            tmp_path,
            "intent-0800-hac-merged.json",
            "intent-coverage-0800.json",
            "intent-coverage-0800-b2.json",
            "flow-hac-merged.log",
            "flow-hac-merged.log.attempt1",
            "flow-hac-merged.log.attempt2",
        )
        others = _aged_todo_files(
            tmp_path,
            "intent-coverage-08001.json",
            "flow-hac-merged-v2.log",
            "ecosystem-audit-report-2026-12-05T09-55-08Z-hac.json",
            "ecosystem-baseline-hac.json",
        )
        (tmp_path / "todo" / "stale-worktree-backups").mkdir()
        (tmp_path / "todo" / "post-merge-backups").mkdir()

        removed, kept = clean_workspace.clean_flow_todo_files(tmp_path, {"hac-merged"}, False, commands=[])

        assert sorted(removed) == sorted(files)
        assert not any(path.exists() for path in files.values())
        assert all(path.exists() for path in others.values())
        assert (tmp_path / "todo" / "stale-worktree-backups").is_dir()
        assert (tmp_path / "todo" / "post-merge-backups").is_dir()
        assert kept == []

    def test_an_issue_with_more_slices_keeps_its_intent_and_coverage_but_loses_the_flow_log(self, tmp_path) -> None:
        ISSUE_STATES[801] = "OPEN"
        files = _aged_todo_files(
            tmp_path, "intent-0801-coh-slice-a.json", "intent-coverage-0801.json", "flow-coh-slice-a.log"
        )

        removed, kept = clean_workspace.clean_flow_todo_files(tmp_path, {"coh-slice-a"}, False, commands=[])

        assert removed == ["flow-coh-slice-a.log"]
        assert files["intent-0801-coh-slice-a.json"].exists()
        assert files["intent-coverage-0801.json"].exists()
        assert any("issue 801 is open" in line for line in kept)

    def test_recent_or_live_flow_files_stay(self, tmp_path) -> None:
        ISSUE_STATES[802] = "CLOSED"
        files = _aged_todo_files(tmp_path, "intent-0802-hac-live.json", "flow-hac-live.log", "flow-hac-fresh.log")
        _age(files["flow-hac-fresh.log"], 60)
        command = "python .agents/skills/holon_flow/scripts/run_holon_flow.py todo/intent-0802-hac-live.json"

        removed, kept = clean_workspace.clean_flow_todo_files(
            tmp_path, {"hac-live", "hac-fresh"}, False, commands=[command]
        )

        assert removed == []
        assert all(path.exists() for path in files.values())
        assert len(kept) == 3

    def test_the_guarded_sweep_keeps_intents_of_open_issues(self, tmp_path) -> None:
        ISSUE_STATES[803] = "OPEN"
        ISSUE_STATES[804] = "CLOSED"
        files = _aged_todo_files(tmp_path, "intent-0803-hac-next.json", "intent-0804-hac-done.json")

        purged, _ = clean_workspace.clean_todo_files(tmp_path, dry_run=False, commands=[])

        assert purged == ["intent-0804-hac-done.json"]
        assert files["intent-0803-hac-next.json"].exists()
