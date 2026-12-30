import json
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import merge_queue_watcher
import merge_queue_watcher_post as watcher_post
import pytest
from fake_project_gh import FakeProjectGh

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"

NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
FORBIDDEN_GH_SUBCOMMANDS = frozenset({"merge", "comment", "close", "edit", "create", "review", "ready"})
FORBIDDEN_GH_FLAGS = frozenset({"--auto", "--comment"})
FORBIDDEN_GH_METHODS = frozenset({"POST", "PATCH", "PUT", "DELETE"})


class FakeGraphQL:
    def __init__(self, pages_by_repo: dict[str, list[dict[str, Any]]]) -> None:
        self.pages_by_repo = pages_by_repo
        self.calls: list[list[str]] = []
        self._cursors: dict[str, int] = {}

    def __call__(self, args: Sequence[str]) -> str:
        arg_list = list(args)
        self.calls.append(arg_list)
        owner = _arg_value(arg_list, "owner")
        name = _arg_value(arg_list, "name")
        repo = f"{owner}/{name}"
        pages = self.pages_by_repo[repo]
        cursor = _arg_value(arg_list, "cursor")
        index = 0 if cursor is None else int(cursor.removeprefix("page-"))
        self._cursors[repo] = index
        return json.dumps(pages[index])


class FakePruneGitHub:
    def __init__(self, pulls: dict[int, dict[str, Any]], open_heads: Sequence[str] = ()) -> None:
        self.pulls = pulls
        self.open_heads = set(open_heads)

    def pull(self, number: int) -> dict[str, Any]:
        return self.pulls[number]

    def open_head_refs(self) -> set[str]:
        return set(self.open_heads)


def _arg_value(args: Sequence[str], key: str) -> str | None:
    prefix = f"{key}="
    for idx, token in enumerate(args):
        if token == "-f" and idx + 1 < len(args) and args[idx + 1].startswith(prefix):
            return args[idx + 1].removeprefix(prefix)
    return None


def _page(
    nodes: list[dict[str, Any]],
    *,
    queue_count: int = 0,
    has_next: bool = False,
    end_cursor: str | None = None,
) -> dict[str, Any]:
    return {
        "data": {
            "repository": {"mergeQueue": {"entries": {"totalCount": queue_count}}},
            "search": {
                "pageInfo": {"hasNextPage": has_next, "endCursor": end_cursor},
                "nodes": nodes,
            },
        }
    }


def _pr_node(number: int, merged_at: str, oid: str, head: str, title: str = "") -> dict[str, Any]:
    return {
        "number": number,
        "mergedAt": merged_at,
        "mergeCommit": {"oid": oid},
        "headRefName": head,
        "title": title or f"PR #{number}",
        "url": f"https://github.com/example/repo/pull/{number}",
    }


def _git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _assert_read_only_gh_calls(calls: Sequence[Sequence[str]]) -> None:
    assert calls
    for args in calls:
        tokens = set(args)
        assert not (tokens & FORBIDDEN_GH_SUBCOMMANDS), f"non-read-only gh subcommand in {args}"
        assert not (tokens & FORBIDDEN_GH_FLAGS), f"non-read-only gh flag in {args}"
        for idx, token in enumerate(args):
            if token in {"-X", "--method"} and idx + 1 < len(args):
                assert args[idx + 1].upper() not in FORBIDDEN_GH_METHODS
        query = _arg_value(args, "query")
        if query is not None:
            assert not query.lstrip().startswith("mutation")


def _write_intent(todo_dir: Path, issue_number: int, slug: str) -> Path:
    todo_dir.mkdir(parents=True, exist_ok=True)
    path = todo_dir / f"intent-{issue_number}-{slug}.json"
    payload = {"slug": slug, "goal": "test", "issue_number": issue_number}
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    return path


def test_five_merges_in_one_poll_are_all_detected_and_state_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    state_path.parent.mkdir(parents=True)
    state_path.write_text(
        json.dumps(
            {
                "last_polled_at": "2026-12-10T11:00:00Z",
                "repos": {
                    "Holon-Agentic-Coder/holon-agentic-coder": {
                        "last_seen_merged_at": "2026-12-10T11:00:00Z",
                        "last_seen_prs": [765],
                        "queue_history": [0],
                    },
                    "Holon-Agentic-Coder/holon-coherence": {
                        "last_seen_merged_at": "2026-12-10T11:00:00Z",
                        "last_seen_prs": [110],
                        "queue_history": [0],
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    hac_nodes = [
        _pr_node(770, "2026-12-10T11:50:00Z", "sha770", "I-5-fifth/_"),
        _pr_node(767, "2026-12-10T11:09:00Z", "sha767", "I-2-second/_"),
        _pr_node(769, "2026-12-10T11:40:00Z", "sha769", "I-4-fourth/_"),
        _pr_node(766, "2026-12-10T11:05:00Z", "sha766", "I-1-first/_"),
        _pr_node(768, "2026-12-10T11:20:00Z", "sha768", "I-3-third/_"),
        _pr_node(765, "2026-12-10T11:00:00Z", "sha765", "I-0-old/_"),
    ]
    coh_nodes = [_pr_node(111, "2026-12-10T11:15:00Z", "sha111", "I-9-coh/_")]
    fake_gh = FakeGraphQL(
        {
            "Holon-Agentic-Coder/holon-agentic-coder": [_page(hac_nodes, queue_count=3)],
            "Holon-Agentic-Coder/holon-coherence": [_page(coh_nodes, queue_count=1)],
            merge_queue_watcher.HARNESS_REPO: [_page([])],
        }
    )

    rc = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "REPO Holon-Agentic-Coder/holon-agentic-coder: queue=3" in out
    assert "BATCH 5 merged PR(s):" in out
    for num in (766, 767, 768, 769, 770):
        assert f"PR #{num} commit=sha{num}" in out
    assert "PR #765" not in out
    assert "REPO Holon-Agentic-Coder/holon-coherence: queue=1" in out
    assert "PR #111 commit=sha111 head=I-9-coh/_" in out

    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["last_polled_at"] == "2026-12-10T12:00:00Z"
    hac_state = saved["repos"]["Holon-Agentic-Coder/holon-agentic-coder"]
    assert hac_state["last_seen_merged_at"] == "2026-12-10T11:50:00Z"
    assert hac_state["last_seen_prs"] == [770]

    rc2 = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once"],
        gh_call=fake_gh,
        now_fn=lambda: NOW + timedelta(seconds=240),
    )
    assert rc2 == 0
    out2 = capsys.readouterr().out
    assert "no new merges" in out2
    assert "PR #770" not in out2


def test_pagination_collects_merges_across_multiple_pages_without_fixed_limit(tmp_path: Path) -> None:
    state_path = tmp_path / "state.json"
    fake_gh = FakeGraphQL(
        {
            "Holon-Agentic-Coder/holon-agentic-coder": [
                _page(
                    [
                        _pr_node(101, "2026-12-10T11:01:00Z", "c101", "I-1-a/_"),
                        _pr_node(102, "2026-12-10T11:02:00Z", "c102", "I-2-b/_"),
                    ],
                    queue_count=2,
                    has_next=True,
                    end_cursor="page-1",
                ),
                _page(
                    [
                        _pr_node(103, "2026-12-10T11:03:00Z", "c103", "I-3-c/_"),
                        _pr_node(104, "2026-12-10T11:04:00Z", "c104", "I-4-d/_"),
                    ],
                    has_next=False,
                ),
            ]
        }
    )

    report, _ = merge_queue_watcher.poll_once(
        repos=("Holon-Agentic-Coder/holon-agentic-coder",),
        state_path=state_path,
        since="2026-12-10T11:00:00Z",
        gh_call=fake_gh,
        now_fn=lambda: NOW,
    )
    assert not report.errors
    assert [pr.number for pr in report.batches[0].merges] == [101, 102, 103, 104]
    assert "merged:>=2026-12-10T11:00:00Z" in (_arg_value(fake_gh.calls[0], "searchQuery") or "")


def test_same_second_merges_are_not_dropped_or_duplicated(tmp_path: Path) -> None:
    state_path = tmp_path / "state.json"
    repo = "Holon-Agentic-Coder/holon-coherence"
    first_gh = FakeGraphQL({repo: [_page([_pr_node(50, "2026-12-10T11:10:00Z", "s50", "I-50-a/_")])]})
    report1, _ = merge_queue_watcher.poll_once(
        repos=(repo,),
        state_path=state_path,
        since="2026-12-10T11:00:00Z",
        gh_call=first_gh,
        now_fn=lambda: NOW,
    )
    assert [pr.number for pr in report1.batches[0].merges] == [50]

    second_gh = FakeGraphQL(
        {
            repo: [
                _page(
                    [
                        _pr_node(50, "2026-12-10T11:10:00Z", "s50", "I-50-a/_"),
                        _pr_node(51, "2026-12-10T11:10:00Z", "s51", "I-51-b/_"),
                    ]
                )
            ]
        }
    )
    report2, _ = merge_queue_watcher.poll_once(
        repos=(repo,),
        state_path=state_path,
        gh_call=second_gh,
        now_fn=lambda: NOW + timedelta(minutes=4),
    )
    assert [pr.number for pr in report2.batches[0].merges] == [51]


def test_a_given_interval_still_polls_all_repositories(tmp_path: Path) -> None:
    assert merge_queue_watcher.DEFAULT_REPOS == (
        "Holon-Agentic-Coder/holon-agentic-coder",
        "Holon-Agentic-Coder/holon-coherence",
        "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
    )
    sleeps: list[float] = []
    fake_gh = FakeGraphQL(
        {
            "Holon-Agentic-Coder/holon-agentic-coder": [_page([])],
            "Holon-Agentic-Coder/holon-coherence": [_page([])],
            "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata": [_page([])],
        }
    )
    rc = merge_queue_watcher.main(
        ["--state", str(tmp_path / "state.json"), "--max-cycles", "2", "--interval", "240"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        sleep_fn=sleeps.append,
    )
    assert rc == 0
    assert sleeps == [240]
    assert len(fake_gh.calls) == 6


def test_rising_merge_queue_across_three_polls_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    state_path = tmp_path / "state.json"
    repo = "Holon-Agentic-Coder/holon-agentic-coder"
    for count in (1, 3, 5):
        fake_gh = FakeGraphQL({repo: [_page([], queue_count=count)]})
        merge_queue_watcher.main(
            ["--state", str(state_path), "--repo", repo, "--since", "2026-12-10T11:00:00Z", "--once"],
            gh_call=fake_gh,
            now_fn=lambda: NOW,
        )
    out = capsys.readouterr().out
    assert "RISING across 3 polls: 1 -> 3 -> 5" in out


def test_cold_start_records_baseline_without_emitting_history(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / "state.json"
    repo = "Holon-Agentic-Coder/holon-agentic-coder"
    fake_gh = FakeGraphQL({repo: [_page([_pr_node(400, "2026-12-10T09:00:00Z", "s400", "I-400/_")], queue_count=2)]})
    rc = merge_queue_watcher.main(
        ["--state", str(state_path), "--repo", repo, "--once"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "baseline recorded" in out
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["repos"][repo]["last_seen_merged_at"] == "2026-12-10T09:00:00Z"


def test_gh_calls_are_strictly_read_only(tmp_path: Path) -> None:
    fake_gh = FakeGraphQL(
        {
            "Holon-Agentic-Coder/holon-agentic-coder": [
                _page([_pr_node(771, "2026-12-10T11:30:00Z", "sha771", "I-100-feat-a/_")], queue_count=1)
            ],
            "Holon-Agentic-Coder/holon-coherence": [_page([], queue_count=0)],
            merge_queue_watcher.HARNESS_REPO: [_page([])],
        }
    )
    merge_queue_watcher.main(
        ["--root", str(tmp_path), "--since", "2026-12-10T11:00:00Z", "--once"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
    )
    _assert_read_only_gh_calls(fake_gh.calls)


def test_issue_with_unticked_acceptance_is_noted_and_returned_to_ready_not_closed(tmp_path: Path) -> None:
    gh = FakeProjectGh()
    partial_item = gh.add_issue(
        "holon-agentic-coder", 950, body="## Acceptance\n\n- [x] First slice delivered\n- [ ] Second slice remaining\n"
    )
    complete_item = gh.add_issue(
        "holon-agentic-coder", 951, body="## Acceptance\n\n- [x] Everything implemented\n- [x] Tests passing\n"
    )
    _write_intent(tmp_path / "todo", 950, "multi-slice")

    pr_partial = watcher_post.MergedPull(801, "2026-12-10T11:10:00Z", "abcdef123456", "I-100-multi-slice/_")
    pr_complete = watcher_post.MergedPull(
        802, "2026-12-10T11:20:00Z", "fedcba654321", "I-101-single-slice/_", body="Delivers it.\n\nCloses #951"
    )

    result = watcher_post.apply_repo_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", [pr_partial, pr_complete], issue_gh=gh
    )
    assert [(u.issue, u.action) for u in result.issue_updates] == [
        ("holon-agentic-coder#950", "noted"),
        ("holon-agentic-coder#951", "closed"),
    ]
    assert gh.closed == [951]
    assert (950, "PR #801 merged (abcdef1); 1 acceptance item(s) remain open.") in gh.comments
    assert gh.field_values[partial_item]["Status"] == "Ready"
    assert gh.field_values[complete_item]["Status"] == "Done"
    assert {(complete_item, "Host"), (complete_item, "Lease Until")} <= set(gh.cleared)
    [(_, delivered)] = [c for c in gh.comments if c[0] == 951]
    assert "Delivered via PR #802 (`fedcba6`, `I-101-single-slice/_`)" in delivered


def test_a_closed_issue_with_unticked_acceptance_is_reopened_and_a_closed_complete_one_only_moves_to_done(
    tmp_path: Path,
) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-coherence", 60, state="CLOSED", body="## Acceptance\n\n- [ ] Still open\n")
    done_item = gh.add_issue("holon-coherence", 61, state="CLOSED", body="## Acceptance\n\n- [x] Done\n")
    pr = watcher_post.MergedPull(
        5, "2026-12-10T11:10:00Z", "1234567890", "x/_", title="fix", body="Fixes #60, closes #61"
    )

    result = watcher_post.apply_repo_batch(tmp_path, "Holon-Agentic-Coder/holon-coherence", [pr], issue_gh=gh)
    assert [(u.issue, u.action) for u in result.issue_updates] == [
        ("holon-coherence#60", "reopened"),
        ("holon-coherence#61", "already-closed"),
    ]
    assert gh.reopened == [60]
    assert gh.closed == []
    assert gh.field_values[done_item]["Status"] == "Done"


def test_pruning_removes_merged_worktree_and_leaves_unrelated_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("clean_workspace_todo.issue_state_via_gh", lambda _ref: "CLOSED")
    origin = tmp_path / "origin.git"
    _git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    repo = tmp_path / "apps" / "holon-coherence"
    repo.parent.mkdir(parents=True)
    _git("clone", "-q", str(origin), str(repo), cwd=tmp_path)
    _git("config", "user.email", "t@example.com", cwd=repo)
    _git("config", "user.name", "t", cwd=repo)
    _git("commit", "-q", "--allow-empty", "-m", "base", cwd=repo)
    _git("push", "-q", "origin", "HEAD:main", cwd=repo)

    merged_head = "I-100-feat-a/P-101-M/E-102-M/_"
    unrelated_head = "I-50-unrelated/_"
    for branch in ("I-100-feat-a/_", merged_head, unrelated_head, "flow-feat-a", "flow-unrelated"):
        _git("branch", branch, cwd=repo)
    _git("push", "-q", "origin", "I-100-feat-a/_", merged_head, unrelated_head, cwd=repo)

    merged_wt = repo / "flow-feat-a"
    unrelated_wt = repo / "flow-unrelated"
    _git("worktree", "add", "-q", str(merged_wt), merged_head, cwd=repo)
    _git("worktree", "add", "-q", str(unrelated_wt), unrelated_head, cwd=repo)

    gh_issues = FakeProjectGh()
    gh_issues.add_issue("holon-coherence", 952, body="## Acceptance\n\n- [x] Done\n")
    _write_intent(tmp_path / "todo", 952, "feat-a")
    unrelated_intent = _write_intent(tmp_path / "todo", 953, "unrelated")
    (tmp_path / ".subagent").mkdir(parents=True, exist_ok=True)
    unrelated_subagent = tmp_path / ".subagent" / "holon-coherence_pr99_state.json"
    unrelated_subagent.write_text("{}\n", encoding="utf-8")

    fake_gh = FakeGraphQL(
        {
            "Holon-Agentic-Coder/holon-coherence": [
                _page([_pr_node(7, "2026-12-10T11:30:00Z", "abc123456", merged_head)], queue_count=0)
            ]
        }
    )
    fake_prune_gh = FakePruneGitHub({7: {"state": "MERGED", "headRefName": merged_head}}, open_heads=[unrelated_head])

    rc = merge_queue_watcher.main(
        [
            "--root",
            str(tmp_path),
            "--repo",
            "Holon-Agentic-Coder/holon-coherence",
            "--since",
            "2026-12-10T11:00:00Z",
            "--once",
            "--apply",
        ],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        github=fake_prune_gh,
        processes=[],
        issue_gh=gh_issues,
    )
    assert rc == 0
    assert gh_issues.closed == [952]
    _assert_read_only_gh_calls(fake_gh.calls)
    assert not merged_wt.exists()
    assert unrelated_wt.exists()
    wt_list = _git("worktree", "list", "--porcelain", cwd=repo)
    assert str(unrelated_wt) in wt_list
    assert str(merged_wt) not in wt_list
    local_branches = set(_git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=repo).splitlines())
    assert unrelated_head in local_branches
    assert merged_head not in local_branches
    assert unrelated_intent.exists()
    assert unrelated_subagent.exists()


@pytest.mark.parametrize(("prune_exit", "cursor_moves"), [(0, True), (3, True), (1, False)])
def test_a_postponed_cleanup_is_not_repeated_with_every_poll(
    tmp_path: Path, prune_exit: int, cursor_moves: bool
) -> None:
    repo = "Holon-Agentic-Coder/holon-coherence"
    node = _pr_node(7, "2026-12-10T11:30:00Z", "abc123456", "I-100-feat-a/P-101-M/E-102-M/_")
    batches: list[int] = []

    def apply(name: str, merges: Any) -> merge_queue_watcher.RepoApplyResult:
        batches.append(len(merges))
        return merge_queue_watcher.RepoApplyResult(name, [], True, prune_exit)

    for _ in range(2):
        merge_queue_watcher.poll_once(
            repos=[repo],
            state_path=tmp_path / "state.json",
            since="2026-12-10T11:00:00Z",
            gh_call=FakeGraphQL({repo: [_page([node], queue_count=0)] * 2}),
            now_fn=lambda: NOW,
            apply_fn=apply,
        )
    assert batches == ([1] if cursor_moves else [1, 1])


def test_status_exits_zero_when_polled_within_ten_minutes_and_nonzero_when_stopped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / "state.json"
    assert merge_queue_watcher.main(["--status", "--state", str(state_path)], now_fn=lambda: NOW) == 1
    assert "MERGE WATCHER DOWN" in capsys.readouterr().err

    state_path.write_text("{not-json", encoding="utf-8")
    assert merge_queue_watcher.main(["--status", "--state", str(state_path)], now_fn=lambda: NOW) == 1
    capsys.readouterr()

    state_path.write_text(json.dumps({"last_polled_at": "2026-12-10T11:50:00Z", "repos": {}}), encoding="utf-8")
    assert merge_queue_watcher.main(["--status", "--state", str(state_path)], now_fn=lambda: NOW) == 0
    assert "MERGE WATCHER OK" in capsys.readouterr().out

    stale_time = NOW + timedelta(seconds=1)
    assert merge_queue_watcher.main(["--status", "--state", str(state_path)], now_fn=lambda: stale_time) == 1
    assert "MERGE WATCHER DOWN" in capsys.readouterr().err

    fresh_state = tmp_path / "fresh.json"
    fresh_state.write_text(
        json.dumps({"last_polled_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "repos": {}}),
        encoding="utf-8",
    )
    ok_proc = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "merge_queue_watcher.py"), "--status", "--state", str(fresh_state)],
        capture_output=True,
        text=True,
    )
    assert ok_proc.returncode == 0
    assert "MERGE WATCHER OK" in ok_proc.stdout

    stale_state = tmp_path / "stale.json"
    stale_state.write_text(json.dumps({"last_polled_at": "2026-12-10T00:00:00Z", "repos": {}}), encoding="utf-8")
    fail_proc = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "merge_queue_watcher.py"), "--status", "--state", str(stale_state)],
        capture_output=True,
        text=True,
    )
    assert fail_proc.returncode != 0
    assert "MERGE WATCHER DOWN" in fail_proc.stderr


def test_gh_failure_does_not_advance_last_polled_at_and_exits_nonzero(tmp_path: Path) -> None:
    state_path = tmp_path / "state.json"
    state_path.write_text(json.dumps({"last_polled_at": "2026-12-10T11:00:00Z", "repos": {}}), encoding="utf-8")

    def failing_gh(_args: Sequence[str]) -> str:
        raise RuntimeError("gh failed")

    rc = merge_queue_watcher.main(
        ["--state", str(state_path), "--repo", "Holon-Agentic-Coder/holon-agentic-coder", "--once"],
        gh_call=failing_gh,
        now_fn=lambda: NOW,
    )
    assert rc == 2
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["last_polled_at"] == "2026-12-10T11:00:00Z"


def test_real_workspace_guard_refuses_real_harness_state_under_test() -> None:
    with pytest.raises(RuntimeError, match="refusing"):
        merge_queue_watcher.save_state(merge_queue_watcher.default_state_path(ROOT), {})


def test_docs_and_skill_name_merge_queue_watcher() -> None:
    pr_merging = (ROOT / ".agents" / "pr-merging.md").read_text(encoding="utf-8")
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text(encoding="utf-8")
    assert ".agents/scripts/merge_queue_watcher.py" in pr_merging
    assert "--status" in pr_merging
    assert ".agents/scripts/merge_queue_watcher.py" in skill
