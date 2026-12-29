import json
import os
import re
import socket
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import clean_workspace
import clean_workspace_cards
import clean_workspace_todo
import cleanup_backup
import merge_queue_post_merge
import post_merge_prune
import pytest
from cleanup_guard import DEFERRED_EXIT, CleanupGuard
from harness_shell import git_checked
from merge_queue_watcher_post import MergedPull

ROOT = Path(__file__).resolve().parent.parent
GH_REPO = "Holon-Agentic-Coder/holon-agentic-coder"
SLUG = "hac-notes"
PREFIX = f"I-100-{SLUG}"
HEAD = f"{PREFIX}/P-101-M/E-102-M/_"
BRANCHES = {f"{PREFIX}/_", HEAD}
DEAD_PID = 2**22 + 12345


def git(*args: str, cwd: Path) -> str:
    return git_checked(cwd, *args).stdout.strip()


class World:
    def __init__(self, harness: Path) -> None:
        self.harness = harness
        self.repo = harness / "apps" / "holon-agentic-coder"
        self.origin = harness.parent / "origin.git"
        self.worktree = self.repo / f"flow-{SLUG}"
        self.flows = harness / ".subagent" / "flows"
        self.states: dict[int, str | None] = {}
        self.pulls: dict[int, dict[str, Any]] = {}

    def build(self) -> None:
        (self.harness / "todo").mkdir(parents=True)
        self.flows.mkdir(parents=True)
        self.repo.mkdir(parents=True)
        git("init", "-q", "--bare", "-b", "main", str(self.origin), cwd=self.harness)
        git("clone", "-q", "--bare", str(self.origin), str(self.repo / ".git"), cwd=self.harness)
        git("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*", cwd=self.repo / ".git")
        git("config", "user.email", "t@example.com", cwd=self.repo / ".git")
        git("config", "user.name", "t", cwd=self.repo / ".git")
        main = self.repo / "main"
        git("worktree", "add", "-q", "--orphan", "-b", "main", str(main), cwd=self.repo / ".git")
        (main / "code.py").write_text("base\n")
        (self.repo / ".git" / "info" / "exclude").write_text(".holon/\n")
        git("add", "code.py", cwd=main)
        git("commit", "-q", "-m", "base", cwd=main)
        git("push", "-q", "origin", "main", cwd=main)
        git("branch", f"{PREFIX}/_", cwd=main)
        git("worktree", "add", "-q", "-b", HEAD, str(self.worktree), "main", cwd=main)
        git("commit", "-q", "--allow-empty", "-m", "flow work", cwd=self.worktree)
        git("push", "-q", "origin", *BRANCHES, cwd=self.worktree)
        git("fetch", "-q", "origin", cwd=main)
        self.records({"turns.jsonl": '{"turn": 1}\n'})
        self.pulls[7] = self.pull(7, HEAD, "Closes #2207")

    def pull(self, number: int, head: str, body: str, state: str = "MERGED") -> dict[str, Any]:
        oid = git("rev-parse", head, cwd=self.repo / ".git")
        return {"number": number, "state": state, "headRefName": head, "headRefOid": oid, "body": body}

    def records(self, files: dict[str, str]) -> None:
        for directory in ("observability", "flow"):
            (self.worktree / ".holon" / directory).mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (self.worktree / ".holon" / "observability" / name).write_text(text)
        checkpoint = {"intent_slug": SLUG, "current_stage": "completed"}
        (self.worktree / ".holon" / "flow" / f"checkpoint-{SLUG}.json").write_text(json.dumps(checkpoint))

    def claim(self, slug: str = "hac-other", pid: int | None = None, repo: str = "holon-agentic-coder") -> Path:
        entry = self.flows / f"{slug}.json"
        worktree = str(self.harness / "apps" / repo / f"flow-{slug}")
        payload = {"slug": slug, "pid": pid or os.getpid(), "host": socket.gethostname(), "worktree": worktree}
        entry.write_text(json.dumps(payload))
        return entry

    def local(self) -> set[str]:
        return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=self.repo / ".git").split())

    def remote(self) -> set[str]:
        return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=self.origin).split())

    def untouched(self) -> bool:
        return self.worktree.exists() and self.local() >= BRANCHES and self.remote() >= BRANCHES

    def gone(self) -> bool:
        return not self.worktree.exists() and not (self.local() | self.remote()) & BRANCHES

    def pending(self) -> str:
        note = self.harness / "todo" / "flow-baseline" / "cleanup-pending.md"
        return note.read_text() if note.exists() else ""

    def bundles(self) -> list[Path]:
        return sorted((self.harness / "todo" / "stale-worktree-backups").glob("*.bundle"))


class GitHub:
    gh_repo = GH_REPO

    def __init__(self, world: World) -> None:
        self.world = world

    def pull(self, number: int) -> dict[str, Any]:
        return self.world.pulls[number]

    def open_pulls(self) -> list[dict[str, Any]]:
        return [pull for pull in self.world.pulls.values() if pull["state"] == "OPEN"]

    def pulls_of_head(self, branch: str) -> list[dict[str, Any]] | None:
        return clean_workspace.pulls_of_head(self.gh_repo, branch)

    def open_head_refs(self) -> set[str]:
        return {pull["headRefName"] for pull in self.open_pulls()}


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    built = World(tmp_path / "harness")
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(built.harness / ".subagent"))
    built.build()
    built.states[2207] = "CLOSED"
    monkeypatch.setattr(clean_workspace_todo, "issue_state_via_gh", lambda ref: built.states.get(ref.number))
    monkeypatch.setattr(clean_workspace, "_list_process_commands", lambda: [])
    monkeypatch.setattr(clean_workspace_cards, "pulls_of_repository", lambda _repo: tuple(built.pulls.values()))

    def newest_state(_repo: str, branch: str) -> str | None:
        return next((pull["state"] for pull in built.pulls.values() if pull["headRefName"] == branch), None)

    monkeypatch.setattr(clean_workspace, "get_pr_status", newest_state)
    return built


def prune(world: World, extra: Iterable[str] = ()) -> int:
    backups = str(world.harness / "todo" / "stale-worktree-backups")
    argv = ["--repo", str(world.repo), "--pr", "7", "--harness-root", str(world.harness), "--backup-dir", backups]
    return post_merge_prune.main([*argv, "--no-sweep", *extra], github=GitHub(world), processes=[])


def sweep(world: World, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.chdir(world.harness)
    monkeypatch.setattr("sys.argv", ["clean_workspace.py", "--git-only"])
    try:
        clean_workspace.main()
    except SystemExit as stop:
        return int(str(stop.code))
    return 0


@pytest.fixture(params=["post_merge_prune", "clean_workspace"])
def cleanup(request: pytest.FixtureRequest, world: World, monkeypatch: pytest.MonkeyPatch) -> Any:
    if request.param == "post_merge_prune":
        return lambda: prune(world)
    return lambda: sweep(world, monkeypatch)


def test_a_finished_flow_of_a_closed_card_is_backed_up_and_removed(world: World, cleanup: Any) -> None:
    tip = git("rev-parse", HEAD, cwd=world.repo / ".git")
    assert cleanup() == 0
    assert world.gone()
    heads = [git("bundle", "list-heads", str(bundle), cwd=world.repo / ".git") for bundle in world.bundles()]
    assert any(tip in listing for listing in heads)
    assert (world.harness / "todo" / "flow-baseline" / f"{SLUG}.turns.jsonl").read_text() == '{"turn": 1}\n'
    saved = (world.harness / "todo" / "stale-worktree-backups").glob(f"flow-{SLUG}-*.flow/checkpoint-{SLUG}.json")
    assert list(saved)


def test_a_live_flow_postpones_the_cleanup_before_the_first_git_fetch(
    world: World, cleanup: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    world.claim()
    config = (world.repo / ".git" / "config").stat().st_ino
    main = world.repo / "main"
    git("push", "-q", "origin", "main:refs/heads/seen-only-after-a-fetch", cwd=main)
    git("update-ref", "-d", "refs/remotes/origin/seen-only-after-a-fetch", cwd=main)
    assert cleanup() == DEFERRED_EXIT
    assert world.untouched()
    assert (world.repo / ".git" / "config").stat().st_ino == config
    assert "seen-only-after-a-fetch" not in git("branch", "-r", cwd=main)
    assert "CLEANUP DEFERRED: live flows: hac-other" in capsys.readouterr().out
    assert "hac-other" in world.pending() and "uv run python .agents/" in world.pending()


def test_a_dead_entry_does_not_block(world: World, cleanup: Any) -> None:
    world.claim(pid=DEAD_PID)
    assert cleanup() == 0
    assert world.gone()


@pytest.mark.parametrize("text", ["{broken", "[]", "{}", '{"pid": "12"}', '{"pid": true}', '{"pid": 0}'])
def test_an_entry_that_cannot_be_read_counts_as_live(world: World, cleanup: Any, text: str) -> None:
    (world.flows / "hac-unclear.json").write_text(text)
    assert cleanup() == DEFERRED_EXIT
    assert world.untouched()
    assert "hac-unclear (entry cannot be read)" in world.pending()


def test_a_live_flow_of_the_other_repository_does_not_block(world: World, cleanup: Any) -> None:
    world.claim("coh-other", repo="holon-coherence")
    assert cleanup() == 0
    assert world.gone()


def test_a_live_flow_without_a_known_worktree_blocks(world: World) -> None:
    entry = world.claim()
    entry.write_text(json.dumps({"pid": os.getpid(), "host": socket.gethostname()}))
    assert CleanupGuard(world.harness, world.repo).live_flows() == [f"hac-other (pid {os.getpid()})"]


def test_a_registry_that_cannot_be_listed_counts_as_live(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(_path: Path) -> list[str]:
        raise PermissionError("denied")

    monkeypatch.setattr("cleanup_guard.os.listdir", denied)
    assert "cannot be read" in CleanupGuard(world.harness, world.repo).live_flows()[0]


def test_a_run_from_a_harness_worktree_sees_the_flows_beside_the_real_apps(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("HOLON_FLOW_STATE_DIR")
    world.claim()
    assert CleanupGuard(tmp_path / "harness-worktree", world.repo).live_flows()


def test_a_flow_that_starts_during_the_cleanup_stops_it_before_the_next_deletion(
    world: World, cleanup: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_bundle = cleanup_backup.bundle_refs

    def bundle_while_a_flow_starts(*args: Any) -> Path | None:
        world.claim("hac-started-meanwhile")
        return make_bundle(*args)

    for module in ("post_merge_prune_intents", "clean_workspace_git"):
        monkeypatch.setattr(f"{module}.bundle_refs", bundle_while_a_flow_starts)
    assert cleanup() == DEFERRED_EXIT
    assert world.untouched()
    assert "hac-started-meanwhile" in world.pending()


def test_a_dry_run_is_not_postponed_and_deletes_nothing(world: World) -> None:
    world.claim()
    assert prune(world, ["--dry-run"]) == 0
    assert world.untouched() and world.pending() == ""


def test_the_merge_watcher_reports_a_postponed_cleanup_without_calling_it_a_failure(tmp_path: Path) -> None:
    line = "CLEANUP DEFERRED: live flows: hac-other (pid 1)"
    ctx = merge_queue_post_merge._BatchCtx(
        tmp_path, GH_REPO, lambda _cmd, _cwd: (DEFERRED_EXIT, line, ""), lambda _: ""
    )
    pull = MergedPull(7, "", "", HEAD)
    assert merge_queue_post_merge._prune_step(ctx, [pull], None, None) == (True, DEFERRED_EXIT)
    assert ctx.steps == ["post_merge_prune:deferred"]
    assert ctx.alerts == [f"{GH_REPO}: {line}"]


def fail_bundle_step(monkeypatch: pytest.MonkeyPatch, step: str) -> None:
    checked = cleanup_backup.git_checked

    def failing(repo: Path | str, *arguments: str, **options: Any) -> Any:
        if arguments[:2] == ("bundle", step):
            raise options["error"](f"bundle {step} failed")
        return checked(repo, *arguments, **options)

    monkeypatch.setattr(cleanup_backup, "git_checked", failing)


@pytest.mark.parametrize("step", ["create", "verify"])
def test_a_failed_bundle_keeps_everything(
    world: World, cleanup: Any, step: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fail_bundle_step(monkeypatch, step)
    cleanup()
    assert world.worktree.exists() and HEAD in world.local() and HEAD in world.remote()
    assert "BACKUP FAILED" in capsys.readouterr().out


def test_a_backup_directory_that_cannot_be_made_keeps_everything(world: World, cleanup: Any) -> None:
    (world.harness / "todo" / "stale-worktree-backups").write_text("a file, not a directory")
    cleanup()
    assert world.worktree.exists() and HEAD in world.local() and HEAD in world.remote()


def test_a_token_log_that_cannot_be_copied_keeps_everything(world: World, cleanup: Any) -> None:
    (world.harness / "todo" / "flow-baseline").write_text("a file, not a directory")
    cleanup()
    assert world.worktree.exists() and world.local() >= BRANCHES and HEAD in world.remote()


@pytest.mark.parametrize(
    ("earlier", "kept_name", "kept_text"),
    [
        ('{"turn": 0}\n', f"{SLUG}.turns-2.jsonl", '{"turn": 1}\n'),
        ('{"turn": 1}\n{"turn": 2}\n', f"{SLUG}.turns.jsonl", '{"turn": 1}\n{"turn": 2}\n'),
        ("", f"{SLUG}.turns.jsonl", '{"turn": 1}\n'),
    ],
)
def test_an_earlier_token_log_is_never_lost(world: World, earlier: str, kept_name: str, kept_text: str) -> None:
    baseline = world.harness / "todo" / "flow-baseline"
    baseline.mkdir()
    log = baseline / f"{SLUG}.turns.jsonl"
    log.write_text(earlier)
    assert prune(world) == 0
    assert (baseline / kept_name).read_text() == kept_text
    assert log.read_text().startswith(earlier)


def test_uncommitted_and_untracked_files_are_saved_with_their_content(world: World) -> None:
    (world.worktree / "code.py").write_bytes(b"changed\r\n\xff\n")
    (world.worktree / "notes").mkdir()
    (world.worktree / "notes" / "new.txt").write_text("draft")
    assert prune(world) == 0
    backups = world.harness / "todo" / "stale-worktree-backups"
    patch = next(backups.glob(f"flow-{SLUG}-*.patch"))
    assert next(backups.glob(f"flow-{SLUG}-*.untracked/notes/new.txt")).read_text() == "draft"
    git("apply", str(patch), cwd=world.repo / "main")
    assert (world.repo / "main" / "code.py").read_bytes() == b"changed\r\n\xff\n"


def test_commits_only_on_origin_are_in_the_bundle(world: World) -> None:
    tip = push_from_elsewhere(world)
    assert prune(world) == 0
    heads = [git("bundle", "list-heads", str(bundle), cwd=world.repo / ".git") for bundle in world.bundles()]
    assert any(tip in listing for listing in heads)


@pytest.mark.parametrize("state", ["OPEN", None])
@pytest.mark.parametrize(
    "body",
    ["Closes #2207", "Refs #2207", "Refs #1, hac#2207", "Refs #1 <!-- holon-closes:2207 -->", "no card named"],
)
def test_an_open_card_keeps_its_worktree_and_branches(
    world: World, cleanup: Any, body: str, state: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    world.states |= {1: "CLOSED", 2207: state}
    world.pulls[7] = world.pull(7, HEAD, body)
    if body == "no card named":
        (world.harness / "todo" / f"intent-2207-{SLUG}.json").write_text(json.dumps({"slug": SLUG, "work_item": 2207}))
    cleanup()
    assert world.untouched()
    assert "card holon-agentic-coder#2207 is" in capsys.readouterr().out


def test_an_open_parent_does_not_keep_the_flow_of_its_closed_child(world: World, cleanup: Any) -> None:
    world.states[900] = "OPEN"
    world.pulls[7] = world.pull(7, HEAD, "Closes #2207\nRefs #900")
    assert cleanup() == 0
    assert world.gone()


def test_a_flow_of_a_closed_card_without_a_pull_request_is_swept(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    world.pulls.clear()
    (world.harness / "todo" / f"intent-2207-{SLUG}.json").write_text(json.dumps({"slug": SLUG}))
    assert sweep(world, monkeypatch) == 0
    assert world.gone()


def test_a_worktree_without_a_card_and_without_a_pull_request_is_kept(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.pulls.clear()
    assert sweep(world, monkeypatch) == 0
    assert world.untouched()


def test_an_unreadable_pull_request_list_keeps_everything(
    world: World, cleanup: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(clean_workspace_cards, "pulls_of_repository", lambda _repo: None)
    cleanup()
    assert world.untouched()
    assert prune(world) == 1


def listed_pulls(monkeypatch: pytest.MonkeyPatch, code: int, text: str) -> tuple[Any, list[str]]:
    command: list[str] = []

    def fake(cmd: list[str], **_options: Any) -> tuple[int, str, str]:
        command.extend(cmd)
        return code, text, ""

    monkeypatch.setattr(clean_workspace_cards, "run_cmd", fake)
    return clean_workspace_cards.pulls_of_repository.__wrapped__(GH_REPO), command


def test_the_complete_pull_request_list_is_read_and_a_cut_or_broken_one_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pulls, command = listed_pulls(monkeypatch, 0, '[{"number": 7}]')
    assert pulls == ({"number": 7},) and "--search" not in command and command[command.index("--state") + 1] == "all"
    assert listed_pulls(monkeypatch, 1, "")[0] is None
    assert listed_pulls(monkeypatch, 0, "no json")[0] is None
    monkeypatch.setattr(clean_workspace_cards, "PULL_LIMIT", 1)
    assert listed_pulls(monkeypatch, 0, '[{"number": 7}]')[0] is None


@pytest.mark.parametrize("extra", [[], ["--pr", "8"]])
@pytest.mark.parametrize("state", ["CLOSED", "MERGED"])
def test_another_pull_request_of_the_flow_with_an_open_card_keeps_it(
    world: World, extra: list[str], state: str
) -> None:
    world.states[900] = "OPEN"
    calibrated = f"{PREFIX}/P-101-M/E-102-M/calibrated"
    git("branch", calibrated, HEAD, cwd=world.repo / "main")
    world.pulls[8] = world.pull(8, calibrated, "Closes #900", state=state)
    prune(world, extra)
    assert world.untouched()


def test_the_open_card_of_an_earlier_attempt_keeps_that_attempt(world: World) -> None:
    world.states[900] = "OPEN"
    earlier = f"I-50-{SLUG}-v1/_"
    git("branch", earlier, HEAD, cwd=world.repo / "main")
    git("push", "-q", "origin", earlier, cwd=world.repo / "main")
    world.pulls[5] = world.pull(5, earlier, "Closes #900", state="CLOSED")
    assert prune(world) == 0
    assert world.gone() and earlier in world.local() and earlier in world.remote()


def test_an_open_pull_request_keeps_a_flow_whose_worktree_is_on_another_branch(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.pulls[7] = world.pull(7, HEAD, "Closes #2207", state="OPEN")
    git("checkout", "-q", f"{PREFIX}/_", cwd=world.worktree)
    assert sweep(world, monkeypatch) == 0
    assert world.untouched()


def test_the_work_item_of_an_intent_file_names_the_card(world: World, cleanup: Any) -> None:
    world.states[900] = "OPEN"
    world.pulls[7] = world.pull(7, HEAD, "no card named")
    intent = {"slug": SLUG, "work_item": 900}
    (world.harness / "todo" / f"intent-modified-{SLUG}.json").write_text(json.dumps(intent))
    cleanup()
    assert world.untouched()


@pytest.mark.parametrize("body", ["Closes [#900](https://x/900)", "Closes **#900**", "Refs:\n- #1\n- hac#900"])
def test_a_card_is_read_from_marked_up_text(body: str) -> None:
    assert 900 in {card.number for card in clean_workspace.cards_of_pull(body, GH_REPO)}


def leave_directory_without_registration(world: World) -> None:
    (world.worktree / ".git").unlink()
    (world.worktree / "code.py").unlink()
    git("worktree", "prune", cwd=world.repo / "main")


def test_a_leftover_directory_goes_only_without_authored_files(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    leave_directory_without_registration(world)
    (world.worktree / "draft.md").write_text("only copy")
    sweep(world, monkeypatch)
    assert (world.worktree / "draft.md").exists()
    (world.worktree / "draft.md").unlink()
    sweep(world, monkeypatch)
    assert not world.worktree.exists()


def test_a_leftover_directory_of_an_open_card_stays(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    leave_directory_without_registration(world)
    world.states[2207] = "OPEN"
    sweep(world, monkeypatch)
    assert world.worktree.exists()


def test_a_flow_that_starts_while_a_leftover_directory_is_saved_stops_its_deletion(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    leave_directory_without_registration(world)
    monkeypatch.setattr("clean_workspace_git.save_records", lambda *_args: world.claim())
    assert sweep(world, monkeypatch) == DEFERRED_EXIT
    assert world.worktree.exists()


def push_from_elsewhere(world: World) -> str:
    other = world.harness.parent / "other"
    git("clone", "-q", "-b", HEAD, str(world.origin), str(other), cwd=world.harness)
    git("-c", "user.name=t", "-c", "user.email=t@e", "commit", "-q", "--allow-empty", "-m", "pushed", cwd=other)
    git("push", "-q", "origin", HEAD, cwd=other)
    return git("rev-parse", "HEAD", cwd=other)


def test_a_failed_fetch_deletes_nothing(world: World, cleanup: Any, capsys: pytest.CaptureFixture[str]) -> None:
    push_from_elsewhere(world)
    lock = world.repo / ".git" / "refs" / "remotes" / "origin" / f"{HEAD}.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.touch()
    cleanup()
    assert world.untouched()
    assert "FETCH FAILED" in capsys.readouterr().out


def test_a_commit_pushed_after_the_backup_keeps_the_origin_branch(world: World) -> None:
    tips = cleanup_backup.origin_tips(world.repo / "main", [HEAD])
    pushed = push_from_elsewhere(world)
    assert not cleanup_backup.delete_on_origin(world.repo / "main", tips)
    assert git("rev-parse", HEAD, cwd=world.origin) == pushed


def test_a_commit_pushed_and_fetched_right_after_the_bundle_stays_on_origin(
    world: World, cleanup: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_bundle, pushed = cleanup_backup.bundle_refs, []

    def bundle_and_then_push(*args: Any) -> Path | None:
        bundle = make_bundle(*args)
        if not pushed and any(ref.startswith("refs/remotes/") for ref in args[1]):
            pushed.append(push_from_elsewhere(world))
            git("fetch", "-q", "origin", cwd=world.repo / "main")
        return bundle

    for module in ("post_merge_prune_intents", "clean_workspace_git"):
        monkeypatch.setattr(f"{module}.bundle_refs", bundle_and_then_push)
    cleanup()
    assert [git("rev-parse", HEAD, cwd=world.origin)] == pushed


def test_a_worktree_on_the_flow_branch_is_kept_by_the_open_card_of_its_pull_request(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.states |= {1: "CLOSED", 2207: "OPEN"}
    git("checkout", "-q", "-b", f"flow-{SLUG}", cwd=world.worktree)
    (world.harness / "todo" / f"intent-1-{SLUG}.json").write_text(json.dumps({"slug": SLUG, "work_item": 1}))
    assert sweep(world, monkeypatch) == 0
    assert world.untouched() and f"flow-{SLUG}" in world.local()


def test_a_merged_pull_request_named_like_a_card_does_not_keep_the_flow(world: World, cleanup: Any) -> None:
    world.states[2207] = "MERGED"
    assert cleanup() == 0
    assert world.gone()


def test_branches_that_only_share_a_folder_name_with_the_worktree_stay(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    main = world.repo / "main"
    git("worktree", "add", "-q", "-b", "fix/one", str(world.repo / "fix"), "main", cwd=main)
    git("branch", "fix/two", cwd=main)
    world.pulls[9] = world.pull(9, "fix/one", "Closes #2207")
    assert sweep(world, monkeypatch) == 0
    assert "fix/one" not in world.local() and "fix/two" in world.local()


def test_a_locked_worktree_stays_with_its_branches(world: World, cleanup: Any) -> None:
    git("worktree", "lock", str(world.worktree), cwd=world.repo / "main")
    cleanup()
    assert world.untouched()


def test_content_that_only_the_index_holds_is_saved(world: World) -> None:
    (world.worktree / "code.py").write_text("staged only\n")
    git("add", "code.py", cwd=world.worktree)
    (world.worktree / "code.py").write_text("base\n")
    assert prune(world) == 0
    patches = (world.harness / "todo" / "stale-worktree-backups").glob("*.staged.patch")
    assert any("staged only" in patch.read_text() for patch in patches)


def test_a_note_that_cannot_be_written_still_postpones(world: World, cleanup: Any) -> None:
    world.claim()
    (world.harness / "todo" / "flow-baseline").write_text("a file, not a directory")
    assert cleanup() == DEFERRED_EXIT
    assert world.untouched()


def test_a_review_worktree_of_the_merged_pull_request_is_removed(world: World) -> None:
    review = world.repo / "pr7-notes"
    git("worktree", "add", "-q", "--detach", str(review), "main", cwd=world.repo / "main")
    other = world.repo / "pr70-notes"
    git("worktree", "add", "-q", "--detach", str(other), "main", cwd=world.repo / "main")
    assert prune(world) == 0
    assert not review.exists() and other.exists()


DELETION = re.compile(
    r"worktree (?:remove|prune)|branch (?:-[dD]\b|--delete)|push [^\n]*(?:--delete|-d\b| :)|rm -rf|bundle create"
)


def test_step_4_of_the_post_merge_skill_is_done_by_the_scripts_of_the_repository() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("### Step 4: Clean Up", 1)[1].split("### Step 5:", 1)[0]
    assert "uv run python .agents/scripts/post_merge_prune.py --repo" in step
    assert "uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only" in step
    assert "Never write a script of your own" in step and "exit 3" in step
    assert not DELETION.search(step)


@pytest.mark.parametrize("name", ["clean_branches", "clean_workspace"])
def test_the_cleanup_skills_leave_target_repositories_to_the_script(name: str) -> None:
    skill = (ROOT / ".agents" / "skills" / name / "SKILL.md").read_text()
    guide = skill.split("## 🛠️ Step-by-Step Execution Guide", 1)[1]
    for_target_repositories = re.sub(r"### Step 2: The Harness Repository Only.*?\n---\n", "", guide, flags=re.DOTALL)
    commands = "".join(re.findall(r"```bash\n(.*?)```", for_target_repositories, re.DOTALL))
    assert "clean_workspace.py --git-only" in for_target_repositories
    assert "Never write a script of your own" in for_target_repositories
    assert not DELETION.search(commands)
