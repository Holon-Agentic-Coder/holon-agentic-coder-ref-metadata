from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import flow_progress
from flow_progress_fixtures import NOW, _card, _pr, _wt


def _gql_item(
    number: int,
    *,
    repo: str = "Holon-Agentic-Coder/holon-agentic-coder",
    status: str = "In progress",
    host: str = "",
    title: str = "",
    is_archived: bool = False,
) -> dict[str, Any]:
    fields: list[dict[str, Any]] = [{"name": status, "field": {"name": "Status"}}]
    if host:
        fields.append({"text": host, "field": {"name": "Host"}})
    return {
        "id": f"PVTI_{number}",
        "isArchived": is_archived,
        "fieldValues": {"nodes": fields},
        "content": {
            "number": number,
            "title": title or f"Issue {number}",
            "url": f"https://github.com/{repo}/issues/{number}",
            "state": "OPEN",
            "repository": {"nameWithOwner": repo},
        },
    }


class TestProjectCardsAndNoIssuesScan:
    def test_collect_progress_ignores_issues_directory(self, tmp_path: Path) -> None:
        issues_dir = tmp_path / ".issues"
        issues_dir.mkdir()
        (issues_dir / "holon-agentic-coder-ref-metadata-0999--noisy.md").write_text(
            "---\ntitle: Noisy issue\nstatus: in-progress\n---\n",
            encoding="utf-8",
        )
        rows = flow_progress.collect_progress(tmp_path, project_cards=[], no_gh=True, no_ps=True)
        assert rows == []

    def test_fetch_project_cards_paginates_graphql(self, monkeypatch) -> None:
        pages = [
            {
                "data": {
                    "node": {
                        "items": {
                            "pageInfo": {"hasNextPage": True, "endCursor": "c1"},
                            "nodes": [
                                _gql_item(1150, status="In progress", host="m5-max.local", title="Impacted tests"),
                                _gql_item(815, status="Ready", title="Ready item"),
                                {"id": "PVTI_draft", "isArchived": False, "fieldValues": {"nodes": []}, "content": {}},
                            ],
                        }
                    }
                }
            },
            {
                "data": {
                    "node": {
                        "items": {
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                            "nodes": [
                                _gql_item(
                                    187,
                                    repo="Holon-Agentic-Coder/holon-coherence",
                                    status="In review",
                                    title="Coherence issues",
                                ),
                                _gql_item(100, status="Done", title="Done item"),
                            ],
                        }
                    }
                }
            },
        ]
        calls: list[list[str]] = []

        def fake_run(cmd: list[str], **kwargs: object) -> object:
            calls.append(cmd)
            idx = 1 if any(a.startswith("after=") for a in cmd) else 0
            return type("P", (), {"returncode": 0, "stdout": json.dumps(pages[idx])})()

        monkeypatch.setattr("flow_progress_project.subprocess.run", fake_run)
        repos = [
            flow_progress.RepoTarget("HAC", Path("/tmp/hac"), True, "Holon-Agentic-Coder/holon-agentic-coder"),
            flow_progress.RepoTarget("Coherence", Path("/tmp/coh"), True, "Holon-Agentic-Coder/holon-coherence"),
        ]
        cards = flow_progress.fetch_project_cards(repos)
        assert len(calls) == 2
        assert [(c.repo_name, c.issue_num, c.is_active, c.is_closed) for c in cards] == [
            ("HAC", "1150", True, False),
            ("HAC", "815", False, False),
            ("Coherence", "187", True, False),
            ("HAC", "100", False, True),
        ]
        assert cards[0].host == "m5-max.local"

    def test_scan_intents_handles_variable_issue_digits_and_json_fields(self, tmp_path: Path) -> None:
        todo = tmp_path / "todo"
        todo.mkdir()
        (todo / "intent-82-dev-env.json").write_text(
            json.dumps({"slug": "dev-env-fix", "issue_number": 82}),
            encoding="utf-8",
        )
        (todo / "intent-1150-hac-impacted-tests.json").write_text(
            json.dumps({"slug": "hac-impacted-tests", "goal": "Implement GitHub issue #1150"}),
            encoding="utf-8",
        )
        (todo / "intent-187-coh-issues.json").write_text(
            json.dumps(
                {"slug": "coh-issues", "issue_url": "https://github.com/Holon-Agentic-Coder/holon-coherence/issues/187"}
            ),
            encoding="utf-8",
        )
        intents = flow_progress.scan_intents(todo)
        by_slug = {i.slug: i for i in intents}
        assert by_slug["dev-env-fix"].issue_nums == ["82"]
        assert by_slug["hac-impacted-tests"].issue_nums == ["1150"]
        assert by_slug["hac-impacted-tests"].repo_name == "HAC"
        assert by_slug["coh-issues"].issue_nums == ["187"]
        assert by_slug["coh-issues"].repo_name == "Coherence"


class TestExclusionAndCorrelation:
    def test_excludes_done_and_archived_even_with_stale_flow_and_pr(self, tmp_path: Path) -> None:
        cards = [
            _card("199", title="Done work", status="done"),
            _card("200", title="Scrapped work", status="scrapped"),
            _card("354", title="Active bug", status="in progress"),
            _card("351", repo_name="dev-env", title="Ready with wt", status="ready"),
            _card("353", repo_name="harness", title="Needs worktree", status="in progress", host="linux-box"),
            _card("400", repo_name="Coherence", title="Ready only", status="ready"),
        ]
        intents = [
            flow_progress.IntentMapping(path=tmp_path / "intent-199-done.json", slug="done", issue_nums=["199"]),
            flow_progress.IntentMapping(
                path=tmp_path / "intent-199-354-mixed.json",
                slug="mixed-flow",
                issue_nums=["199", "354"],
            ),
            flow_progress.IntentMapping(
                path=tmp_path / "intent-351-todo.json",
                slug="todo-flow",
                issue_nums=["351"],
                repo_name="dev-env",
            ),
        ]
        worktrees = [
            _wt(
                tmp_path,
                "flow-done",
                "done",
                current_stage="calibrate",
                completed_stages=["intent", "plan", "execute", "review", "calibrate"],
                execution_branch="I-1-done/P-2/E-3/_",
            ),
            _wt(
                tmp_path,
                "flow-mixed-flow",
                "mixed-flow",
                current_stage="review",
                completed_stages=["intent", "plan", "execute"],
                execution_branch="I-10-mixed-flow/P-2/E-3/_",
                review_iterations_done=6,
                admission={"state": "admitted"},
                stage_results={"review": {"status": "failed", "error": "Autonomous review halted: verdict FAILED."}},
                dirty_count=2,
            ),
            _wt(
                tmp_path,
                "flow-todo-flow",
                "todo-flow",
                repo_name="dev-env",
                current_stage="plan",
                completed_stages=["intent"],
                plan_branch="I-20-todo-flow/P-1/_",
                intent_branch="I-20-todo-flow/_",
            ),
        ]
        prs = [
            _pr(227, "I-1-done/P-2/E-3/_", "Done PR"),
            _pr(230, "I-10-mixed-flow/P-2/E-3/_", "Mixed active PR"),
        ]

        rows = flow_progress.build_in_flight_rows(cards, intents, worktrees, prs, {})
        all_issue_ids = [n for r in rows for n in r.issue_nums]
        assert "199" not in all_issue_ids
        assert "200" not in all_issue_ids
        assert "400" not in all_issue_ids
        assert sorted(all_issue_ids) == ["351", "353", "354"]

        by_first = {r.issue_nums[0]: r for r in rows}
        assert "#230" in by_first["354"].pr_ci
        assert by_first["354"].stage == "Stage 4 (Halted iter 6)"
        assert "dirty: 2 file(s)" in by_first["354"].notes
        assert by_first["351"].target == "dev-env"
        assert "card status: ready" in by_first["351"].notes
        assert by_first["353"].stage == "Not started"
        assert by_first["353"].target == "harness"
        assert "host: linux-box" in by_first["353"].notes

    def test_done_in_one_repo_does_not_hide_same_issue_in_another_repo(self, tmp_path: Path) -> None:
        cards = [
            _card("82", repo_name="HAC", title="Old HAC", status="done"),
            _card("82", repo_name="harness", title="Harness #82", status="in progress"),
        ]
        rows = flow_progress.build_in_flight_rows(cards, [], [], [], {})
        assert [(r.target, r.issue_nums) for r in rows] == [("harness", ["82"])]

    def test_groups_combined_multi_issue_flow(self, tmp_path: Path) -> None:
        cards = [
            _card("347", title="Part A", status="in progress"),
            _card("354", title="Part B", status="in progress"),
        ]
        intents = [
            flow_progress.IntentMapping(
                path=tmp_path / "intent-347-354-combined.json",
                slug="combined",
                issue_nums=["347", "354"],
            )
        ]
        wt = _wt(
            tmp_path,
            "flow-combined",
            "combined",
            current_stage="review",
            completed_stages=["intent", "plan", "execute"],
            execution_branch="I-1-combined/P-1/E-1/_",
            stage_results={"calibrate": {"status": "success"}, "review": {"status": "skipped"}},
        )
        rows = flow_progress.build_in_flight_rows(cards, intents, [wt], [], {})
        assert len(rows) == 1
        assert rows[0].issue_nums == ["347", "354"]
        assert rows[0].stage == "Stage 5 (Calibrated; review skipped)"
        assert "--skip-review" in rows[0].notes


class TestLiveProcessesAndChecks:
    def test_ancestor_owner_ignores_child_claude_agent_flag(self, tmp_path: Path) -> None:
        wt_path = (tmp_path / "flow-review").resolve()
        wt_path.mkdir()
        wt = _wt(
            tmp_path,
            "flow-review",
            "review",
            path=wt_path,
            current_stage="review",
            completed_stages=["intent", "plan", "execute"],
            review_iterations_done=6,
            admission={"state": "admitted"},
            stage_results={"review": {"status": "failed", "error": "Autonomous review halted: verdict FAILED."}},
        )
        procs = [
            flow_progress.ProcessInfo(1, 0, "05:00:00", "Ss", "/sbin/launchd"),
            flow_progress.ProcessInfo(41784, 1, "04:00:00", "S", "/Users/u/.local/bin/agy serve"),
            flow_progress.ProcessInfo(
                32031,
                41784,
                "32:03",
                "Ss+",
                f"python3 run_holon_flow.py --target-worktree {wt_path} --agent claude-agent --model claude-opus-5-5",
            ),
            flow_progress.ProcessInfo(
                34515,
                32031,
                "13:33",
                "S+",
                f"docker run -e HOLON_ROLE=review-loop -v {wt_path}:/home/holon/.holon-sandbox/workspace "
                "holon/agent-claude claude-agent claude-opus-5-5 --resolve --iteration=7",
            ),
        ]
        live = flow_progress.match_live_flows(procs, [wt], [])
        tree = live[str(wt_path)]
        assert tree.session_owner == "Antigravity"
        assert tree.root_pid == 32031
        assert tree.model == "claude-opus-5-5"
        assert tree.docker_role == "review-loop"
        assert tree.docker_resolve is True
        assert tree.docker_iteration == 7

        assert flow_progress._derive_stage(wt, tree, True) == "Stage 4 (Resolve iter 7)"
        assert flow_progress._derive_live_runner(wt, tree) == "live · 32m (PID 32031, Antigravity)"
        assert flow_progress._derive_notes([], wt, None, tree) == "Resolving review findings"

    def test_detects_claude_code_parent_and_duplicate_trees(self, tmp_path: Path) -> None:
        wt_path = (tmp_path / "flow-exec").resolve()
        wt_path.mkdir()
        wt = _wt(
            tmp_path,
            "flow-exec",
            "exec",
            path=wt_path,
            current_stage="execute",
            agent="antigravity-agent",
            model="gemini-3.8-flash-medium",
            admission={"state": "blocked", "blocked_by": [{"number": 228, "files": ["flow/__init__.py"]}]},
        )
        procs = [
            flow_progress.ProcessInfo(77752, 1, "03:00:00", "Ss", "claude --dangerously-skip-permissions"),
            flow_progress.ProcessInfo(
                12804,
                77752,
                "02:49:30",
                "Ss+",
                f"python3 run_holon_flow.py --target-worktree {wt_path} --model gemini-3.8-flash-medium",
            ),
            flow_progress.ProcessInfo(
                12900,
                77752,
                "00:05:00",
                "Ss+",
                f"holon flow --target-worktree {wt_path} --model gemini-3.8-flash-medium",
            ),
        ]
        live = flow_progress.match_live_flows(procs, [wt], [])
        tree = live[str(wt_path)]
        assert tree.session_owner == "Claude Code"
        assert tree.duplicate_trees == 2
        assert tree.kind == "polling"
        assert flow_progress._derive_stage(wt, tree, False) == "Stage 3 (Blocked: #228)"
        runner = flow_progress._derive_live_runner(wt, tree)
        assert "polling #228" in runner
        assert "2h49m" in runner
        assert "Claude Code" in runner

    def test_summarize_checks(self) -> None:
        assert flow_progress.summarize_checks([]) == "no checks"
        rollup = [
            {"status": "COMPLETED", "conclusion": "SUCCESS"},
            {"status": "COMPLETED", "conclusion": "FAILURE"},
            {"status": "IN_PROGRESS", "conclusion": ""},
            {"state": "SUCCESS"},
        ]
        assert flow_progress.summarize_checks(rollup) == "2/4 pass, 1 fail, 1 running"

    def test_table_escaping_and_empty_cli(self, tmp_path: Path, capsys) -> None:
        row = flow_progress.InFlightRow(
            issue_nums=["1150"],
            target="HAC",
            title="Pipe | inside title",
            stage="Stage 4",
            pr_ci="—",
            live_runner="Idle",
            notes="a | b",
            sort_bucket=0,
        )
        md = flow_progress.render_markdown_table([row])
        assert "| #1150 |" in md
        assert "Pipe \\| inside title" in md
        assert "- **#1150**: Idle; a | b" in md
        assert "a | b" not in md.split("**Last activity and notes**")[0]
        wide = flow_progress.render_markdown_table([row], wide=True)
        assert "Pipe \\| inside title" in wide
        assert "a \\| b" in wide

        rc = flow_progress.main(["--repo-root", str(tmp_path), "--no-gh", "--no-ps"])
        assert rc == 0
        out = capsys.readouterr().out.strip()
        assert out == "No flows are currently in flight."

        rc_json = flow_progress.main(["--repo-root", str(tmp_path), "--no-gh", "--no-ps", "--json"])
        assert rc_json == 0
        assert json.loads(capsys.readouterr().out) == []


class TestTimesAndColumns:
    def test_format_duration(self) -> None:
        f = flow_progress.format_duration
        assert f(None, NOW) == "—"
        assert f(datetime(2026, 11, 23, 11, 48, tzinfo=UTC), NOW) == "12m"
        assert f(datetime(2026, 11, 23, 10, 55, tzinfo=UTC), NOW) == "1h05m"
        assert f(datetime(2026, 11, 21, 9, 0, tzinfo=UTC), NOW) == "2d3h"
        assert f(datetime(2026, 11, 23, 11, 59, 30, tzinfo=UTC), NOW) == "30s"

    def test_stage_started_sources(self) -> None:
        mtime = datetime(2026, 11, 23, 1, 0, tzinfo=UTC)
        sr = {
            "execute": {"start_time": "2026-11-23T05:00:00Z", "end_time": "2026-11-23T06:00:00Z"},
            "review": {"status": "failed", "start_time": "2026-11-23T07:00:00Z", "end_time": "2026-11-23T08:00:00Z"},
        }
        assert flow_progress.derive_stage_started("review", sr, None, mtime) == parse(sr["review"]["start_time"])
        assert flow_progress.derive_stage_started(
            "plan", {"intent": {"end_time": "2026-11-23T03:23:20Z"}}, "x", mtime
        ) == parse("2026-11-23T03:23:20Z")
        assert flow_progress.derive_stage_started("plan", {}, "2026-11-23T02:00:00Z", mtime) == parse(
            "2026-11-23T02:00:00Z"
        )
        assert flow_progress.derive_stage_started("plan", {}, None, mtime) == mtime

    def test_total_time_earliest_of_branch_and_ledger(self, tmp_path: Path) -> None:
        ledger = tmp_path / "ledger.jsonl"
        ledger.write_text(
            json.dumps({"branch": "I-100-foo/_", "created_at": "2026-11-23T10:00:00Z"})
            + "\n"
            + json.dumps({"branch": "I-100-foo/P-1--1-child/_", "created_at": "2026-11-23T09:00:00Z"})
            + "\n"
            + json.dumps({"branch": "I-100-other/_", "created_at": "2026-11-01T00:00:00Z"})
            + "\n",
            encoding="utf-8",
        )
        assert flow_progress.ledger_first_created(ledger, "foo") == parse("2026-11-23T09:00:00Z")
        branch_ts = flow_progress.branch_started("I-1795388456-foo/_")
        assert branch_ts is not None
        assert flow_progress.earliest_of(branch_ts, parse("2030-01-01T00:00:00Z")) == branch_ts
        assert flow_progress.earliest_of(None, None) is None

    def test_row_columns_and_runner_in_notes(self, tmp_path: Path) -> None:
        intents = [flow_progress.IntentMapping(tmp_path / "i.json", "foo", ["100"], "foo")]
        wt = _wt(
            tmp_path,
            "flow-foo",
            "foo",
            stage_started=parse("2026-11-23T11:48:00Z"),
            flow_started=parse("2026-11-21T09:00:00Z"),
        )
        rows = flow_progress.build_in_flight_rows([], intents, [wt], [], {}, now=NOW)
        assert len(rows) == 1
        assert rows[0].time_in_stage == "12m"
        assert rows[0].total_time == "2d3h"
        md = flow_progress.render_markdown_table(rows)
        header = md.splitlines()[0]
        assert (
            header == "| Issue # | Target | Title | Agent | Model | Stage | In Stage | Live | PR & CI | Merge | Total |"
        )
        line = md.splitlines()[2]
        assert "| #100 |" in line and "| 12m |" in line and "| 2d3h |" in line
        assert "idle" in md.split("**Last activity and notes**")[1]
        wide_header = flow_progress.render_markdown_table(rows, wide=True).splitlines()[0]
        assert wide_header == (
            "| Issue # | Target | Title | Agent | Model | Stage | Time in Stage | Live | PR & CI | Merge "
            "| Total Time | Last Activity | Notes |"
        )
        wt2 = _wt(tmp_path, "flow-bar", "bar")
        assert flow_progress.build_in_flight_rows([], [], [wt2], [], {}, now=NOW)[0].time_in_stage == "—"

    def test_scan_worktrees_reads_real_checkpoint_and_embedded_issue(self, tmp_path: Path) -> None:
        root = tmp_path / "apps" / "holon-agentic-coder"
        wt = root / "flow-parent"
        (wt / ".holon" / "flow").mkdir(parents=True)
        (wt / "holon-knowledge" / "ledger").mkdir(parents=True)
        (wt / "holon-knowledge" / "ledger" / "intents.jsonl").write_text(
            json.dumps({"branch": "I-1795388456-parent/_", "created_at": "2026-11-22T23:00:00Z"}) + "\n"
        )
        (wt / ".holon" / "flow" / "checkpoint-child.json").write_text(
            json.dumps(
                {
                    "intent_slug": "child",
                    "current_stage": "review",
                    "completed_stages": ["intent", "plan", "execute"],
                    "timestamp": "2026-11-23T03:19:33.661Z",
                    "context": {
                        "intent_branch": "I-1795388456-parent/P-1--1-child/_",
                        "intent_data": {
                            "title": "Child issue title",
                            "goal": "Implement GitHub issue #1150",
                        },
                        "stage_results": {"review": {"status": "failed", "start_time": "2026-11-23T03:00:47Z"}},
                    },
                }
            )
        )
        repo = flow_progress.RepoTarget("HAC", root, True)
        (flow,) = flow_progress.scan_worktrees([repo])
        assert flow.slug == "parent"
        assert flow.embedded_issue_nums == ["1150"]
        assert flow.intent_title == "Child issue title"
        assert flow.stage_started == parse("2026-11-23T03:00:47Z")
        assert flow.flow_started == parse("2026-11-22T23:00:00Z")


def parse(text: str) -> datetime:
    parsed = flow_progress.parse_iso(text)
    assert parsed is not None
    return parsed


class TestMappingFixes:
    def _cards(self, nums: list[str]) -> list[flow_progress.ProjectCard]:
        return [_card(n, title=f"Issue {n}", status="in progress") for n in nums]

    def test_child_pr_maps_to_parent_issue_only(self, tmp_path: Path) -> None:
        cards = self._cards(["174", "191", "198"])
        intents = [
            flow_progress.IntentMapping(tmp_path / "a.json", "github-adapter-pr-ci-review", ["191"], "x"),
            flow_progress.IntentMapping(tmp_path / "b.json", "document-env", ["174"], "document-env"),
            flow_progress.IntentMapping(tmp_path / "c.json", "runner-spec", ["198"], "runner-spec"),
        ]
        child_head = "I-1795401745-github-adapter-pr-ci-review/P-1795397463-CLA--2-add-the-repository-scoped/E-1/_"
        wts = [
            _wt(
                tmp_path, "flow-github-adapter-pr-ci-review", "github-adapter-pr-ci-review", execution_branch=child_head
            ),
            _wt(tmp_path, "flow-document-env", "document-env"),
            _wt(tmp_path, "flow-runner-spec", "runner-spec"),
        ]
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [_pr(245, child_head)], {}, now=NOW)
        by_issue = {r.issue_nums[0]: r for r in rows}
        assert "#245" in by_issue["191"].pr_ci or "u/245" in by_issue["191"].pr_ci
        assert by_issue["174"].pr_ci == "—"
        assert by_issue["198"].pr_ci == "—"
        assert by_issue["191"].stage != "Not started"
        assert len(rows) == 3

    def test_timestamp_digits_do_not_match_issue_number(self) -> None:
        pr = _pr(9, "I-1795401745-other/_")
        assert flow_progress._match_pr_for_unit(None, None, ["174"], [pr]) is None
        pr2 = _pr(10, "I-5-x/issue-174/_")
        assert flow_progress._match_pr_for_unit(None, None, ["174"], [pr2]) is pr2
        pr3 = _pr(11, "I-5-x/fix/_", title="Fix #174")
        assert flow_progress._match_pr_for_unit(None, None, ["174"], [pr3]) is pr3

    def test_duplicate_attempts_merge_per_issue(self, tmp_path: Path) -> None:
        cards = self._cards(["175"])
        intents = [
            flow_progress.IntentMapping(tmp_path / "1.json", "scopes", ["175"], "scopes"),
            flow_progress.IntentMapping(tmp_path / "2.json", "scopes-v2", ["175"], "scopes-v2"),
        ]
        wts = [
            _wt(tmp_path, "flow-scopes", "scopes", current_stage="execute"),
            _wt(tmp_path, "flow-scopes-v2", "scopes-v2", current_stage="review"),
        ]
        live = {
            str(wts[1].path): flow_progress.LiveFlowTree(
                1,
                "01:00:00",
                "running",
                "Claude Code",
                str(wts[1].path),
                "scopes-v2",
                [],
                None,
                "claude-opus-5-5",
                "review-loop",
                False,
                1,
            )
        }
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [], live, now=NOW)
        assert len(rows) == 1
        assert rows[0].stage.startswith("Stage 4")
        assert "live · 1h00m (PID 1, Claude Code)" in rows[0].notes_cell()
        assert rows[0].model == "claude-opus-5-5"
        assert "stale attempt flow-scopes" in rows[0].notes_cell()

    def test_untracked_flow_gets_issue_from_intent_file_slug(self, tmp_path: Path) -> None:
        cards = self._cards(["175"])
        intents = [flow_progress.IntentMapping(tmp_path / "i.json", "scopes", ["175"], "scopes-v2")]
        wts = [_wt(tmp_path, "flow-scopes-v2", "scopes-v2")]
        (row,) = flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW)
        assert row.issue_nums == ["175"]
        (row2,) = flow_progress.build_in_flight_rows(
            cards, intents, [], [_pr(5, "I-100-scopes-v2/P-1/E-1/_")], {}, now=NOW
        )
        assert row2.issue_nums == ["175"]
        assert row2.total_time != "—"


class TestBlockedStage:
    def _run(
        self,
        tmp_path: Path,
        blocked_by: object,
        prs: list[flow_progress.PullRequestInfo] | None = None,
        live: dict[str, flow_progress.LiveFlowTree] | None = None,
        pr_state: Callable[[str, int], str | None] | None = None,
    ) -> flow_progress.InFlightRow:
        cards = [_card(n, title=f"Issue {n}", status="in progress") for n in ("376", "400", "401")]
        intents = [
            flow_progress.IntentMapping(tmp_path / "a.json", "resolve-conflicts-in-flow", ["376"], "x"),
            flow_progress.IntentMapping(tmp_path / "b.json", "blocked-flow", ["400"], "blocked-flow"),
            flow_progress.IntentMapping(tmp_path / "c.json", "other-flow", ["401"], "other-flow"),
        ]
        wt = _wt(
            tmp_path,
            "flow-blocked-flow",
            "blocked-flow",
            admission={"state": "blocked", "blocked_by": blocked_by},
        )
        rows = flow_progress.build_in_flight_rows(
            cards, intents, [wt], prs or [], live or {}, now=NOW, pr_state=pr_state
        )
        return next(r for r in rows if r.issue_nums == ["400"])

    @staticmethod
    def _local(slug: str, worktree: Path, files=("calibrate.py",)) -> dict:
        return {
            "kind": "local_flow",
            "number": None,
            "plan_branch": f"I-1795425253-{slug}/P-1795425271-CLA-CO5.5/_",
            "worktree": str(worktree),
            "files": list(files),
        }

    def test_pull_request_blocker(self, tmp_path: Path) -> None:
        row = self._run(tmp_path, [{"kind": "pull_request", "number": 275, "files": ["a.py"]}])
        assert row.stage == "Stage 3 (Blocked: #275)"
        assert row.blockers[0].kind == "pull_request"
        assert row.blockers[0].pr == 275

    def test_local_flow_with_open_pr(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        wt_dir.mkdir()
        prs = [_pr(281, "I-1795425253-resolve-conflicts-in-flow/P-1/E-1/_")]
        row = self._run(tmp_path, [self._local("resolve-conflicts-in-flow", wt_dir)], prs=prs)
        assert row.stage == "Stage 3 (Blocked: #281 (issue #376))"
        assert row.blockers[0].issue == "376"
        assert row.blockers[0].pr == 281

    def test_local_flow_without_pr(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        wt_dir.mkdir()
        row = self._run(tmp_path, [self._local("resolve-conflicts-in-flow", wt_dir)])
        assert row.stage == "Stage 3 (Blocked: issue #376, no PR yet)"
        assert "overlap" not in row.stage

    def test_local_flow_without_issue_and_slug_from_worktree(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-mystery"
        wt_dir.mkdir()
        entry: dict[str, Any] = {"kind": "local_flow", "number": None, "worktree": str(wt_dir), "files": []}
        row = self._run(tmp_path, [entry])
        assert row.stage == "Stage 3 (Blocked: flow mystery, no PR yet)"

    def test_duplicate_blocker_shown_once(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        wt_dir.mkdir()
        entry = self._local("resolve-conflicts-in-flow", wt_dir)
        row = self._run(tmp_path, [entry, dict(entry, files=["flow.py"])])
        assert row.stage == "Stage 3 (Blocked: issue #376, no PR yet)"
        assert len(row.blockers) == 1
        assert row.blockers[0].files == ["calibrate.py", "flow.py"]

    def test_two_distinct_blockers(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        wt_dir.mkdir()
        row = self._run(
            tmp_path,
            [{"kind": "pull_request", "number": 275}, self._local("resolve-conflicts-in-flow", wt_dir)],
        )
        assert row.stage == "Stage 3 (Blocked: #275, issue #376, no PR yet)"
        assert row.stage_compact == "Stage 3 (Blocked: #275 +1 more)"
        assert "Blocked by #275, issue #376, no PR yet" in row.notes_cell()
        md = flow_progress.render_markdown_table([row])
        table, _, details = md.partition("**Last activity and notes**")
        assert "+1 more" in table
        assert "issue #376, no PR yet" not in table
        assert "issue #376, no PR yet" in details

    def test_short_cell_is_not_truncated(self, tmp_path: Path) -> None:
        row = self._run(tmp_path, [{"number": 1}, {"number": 2}])
        assert row.stage == "Stage 3 (Blocked: #1, #2)"
        assert row.stage_compact == row.stage

    def test_blocker_gone_not_resumed(self, tmp_path: Path) -> None:
        gone_dir = tmp_path / "flow-removed"
        states = {275: "MERGED"}
        row = self._run(
            tmp_path,
            [{"kind": "pull_request", "number": 275}, self._local("removed", gone_dir)],
            pr_state=lambda _repo, n: states.get(n),
        )
        assert row.stage.endswith("; blocker gone, not resumed)")
        assert row.stage.startswith("Stage 3 (Blocked: #275, flow removed, no PR yet")
        assert all(b.gone for b in row.blockers)

    def test_not_gone_when_one_blocker_remains_or_unknown(self, tmp_path: Path) -> None:
        live_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        live_dir.mkdir()
        row = self._run(
            tmp_path,
            [{"kind": "pull_request", "number": 275}, self._local("resolve-conflicts-in-flow", live_dir)],
            pr_state=lambda _repo, _n: "MERGED",
        )
        assert "blocker gone" not in row.stage
        assert [b.gone for b in row.blockers] == [True, False]
        row = self._run(tmp_path, [{"kind": "pull_request", "number": 275}])
        assert "blocker gone" not in row.stage
        row = self._run(
            tmp_path,
            [{"kind": "pull_request", "number": 275}],
            prs=[_pr(275, "I-5-x/_")],
            pr_state=lambda _repo, _n: "MERGED",
        )
        assert "blocker gone" not in row.stage

    def test_live_runner_suppresses_gone(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-blocked-flow"
        live = {
            str(wt_dir): flow_progress.LiveFlowTree(
                9, "01:00", "polling", "terminal", str(wt_dir), "blocked-flow", [], None, None, None, False, None
            )
        }
        row = self._run(
            tmp_path,
            [{"kind": "pull_request", "number": 275}],
            live=live,
            pr_state=lambda _repo, _n: "MERGED",
        )
        assert row.stage == "Stage 3 (Blocked: #275)"

    def test_empty_or_unreadable_list_keeps_overlap(self, tmp_path: Path) -> None:
        assert self._run(tmp_path, []).stage == "Stage 3 (Blocked: overlap)"
        assert self._run(tmp_path, "garbage").stage == "Stage 3 (Blocked: overlap)"
        assert self._run(tmp_path, [None, "x"]).blockers == []

    def test_json_blocked_by_field(self, tmp_path: Path) -> None:
        wt_dir = tmp_path / "flow-resolve-conflicts-in-flow"
        wt_dir.mkdir()
        row = self._run(tmp_path, [self._local("resolve-conflicts-in-flow", wt_dir)])
        assert row.as_dict()["blocked_by"] == [
            {
                "kind": "local_flow",
                "pr": None,
                "issue": "376",
                "slug": "resolve-conflicts-in-flow",
                "files": ["calibrate.py"],
                "gone": False,
            }
        ]
        other = flow_progress.InFlightRow(["1"], "HAC", "t", "Not started", "—", "idle", "—", 3)
        assert other.as_dict()["blocked_by"] == []


class TestLiveStageAndTruncatedSlugs:
    def test_env_file_and_name_role_suppress_stale_halted_stage(self, tmp_path: Path) -> None:
        wt_path = (tmp_path / "flow-review-live").resolve()
        wt_path.mkdir()
        env_file = tmp_path / "holon-env-123"
        env_file.write_text("HOLON_ROLE=review-loop\n", encoding="utf-8")
        wt = _wt(
            tmp_path,
            "flow-review-live",
            "review-live",
            current_stage="review",
            review_iterations_done=2,
            stage_results={"review": {"status": "failed", "error": "Autonomous review halted."}},
        )
        procs = [
            flow_progress.ProcessInfo(
                501,
                1,
                "05:00",
                "Ss+",
                f"python3 run_holon_flow.py --target-worktree {wt_path}",
            ),
            flow_progress.ProcessInfo(
                502,
                501,
                "03:00",
                "S+",
                f"docker run --rm --env-file {env_file} --name holon-review-live-review-loop-r1-1 "
                f"--label holon.flow.run=r1 -v {wt_path}:/home/holon/.holon-sandbox/workspace "
                "holon/agent-antigravity antigravity-agent gemini-4-neon --iteration=3",
            ),
        ]
        live = flow_progress.match_live_flows(procs, [wt], [])
        tree = live[str(wt_path)]
        assert tree.docker_role == "review-loop"
        assert tree.docker_iteration == 3
        assert flow_progress._derive_stage(wt, tree, True) == "Stage 4 (Review iter 3)"

        no_docker_tree = flow_progress.LiveFlowTree(
            501, "05:00", "running", "terminal", str(wt_path), "review-live", [], None, None, None, False, None
        )
        assert flow_progress._derive_stage(wt, no_docker_tree, True) == "Stage 4 (Review)"
        assert flow_progress._derive_stage(wt, None, True) == "Stage 4 (Halted iter 2)"

    def test_orchestrator_and_name_roles_detected(self, tmp_path: Path) -> None:
        wt_path = (tmp_path / "flow-plan-live").resolve()
        wt_path.mkdir()
        wt = _wt(
            tmp_path,
            "flow-plan-live",
            "plan-live",
            current_stage="review",
            review_iterations_done=1,
            stage_results={"review": {"status": "failed"}},
        )
        procs = [
            flow_progress.ProcessInfo(
                601,
                1,
                "01:00",
                "S+",
                f"docker run --rm --name holon-plan-live-planner-r2-1 --label holon.flow.run=r2 "
                f"-v {wt_path}:/home/holon/.holon-sandbox/workspace holon/agent-antigravity",
            ),
        ]
        live = flow_progress.match_live_flows(procs, [wt], [])
        assert flow_progress._derive_stage(wt, live[str(wt_path)], False) == "Stage 2 (Plan)"

        orch_procs = [
            flow_progress.ProcessInfo(
                602,
                1,
                "00:30",
                "S+",
                f"docker run --rm --name holon-plan-live-intent-creator-r3-1 --label holon.flow.run=r3 "
                f"-v {wt_path}:/home/holon/.holon-sandbox/workspace holon/orchestrator",
            ),
        ]
        orch_live = flow_progress.match_live_flows(orch_procs, [wt], [])
        assert flow_progress._derive_stage(wt, orch_live[str(wt_path)], False) == "Stage 1 (Intent)"

    def test_truncated_slug_attributes_issue_worktree_pr_and_live(self, tmp_path: Path) -> None:
        cards = [
            _card("380", title="Module line budget", status="in progress"),
            _card("393", title="Preflight retry", status="in progress"),
        ]
        full_slug = "coherence-module-line-budget-all-packages"
        truncated_slug = "coherence-module-line-budget-all"
        intents = [
            flow_progress.IntentMapping(
                path=tmp_path / f"intent-380-{full_slug}.json",
                slug=full_slug,
                issue_nums=["380"],
                file_slug=full_slug,
            )
        ]
        wt_380 = _wt(tmp_path, f"flow-{truncated_slug}", truncated_slug, current_stage="review")
        wt_393 = _wt(tmp_path, "flow-issue-393-preflight-retry", "preflight-retry", current_stage="execute")
        wt_393.embedded_issue_nums = ["393"]
        pr = _pr(55, f"I-1795521016-{truncated_slug}/P-1/E-1/_")
        procs = [
            flow_progress.ProcessInfo(
                701,
                1,
                "02:00",
                "Ss+",
                f"python3 run_holon_flow.py todo/intent-380-{full_slug}.json --model gemini-4-neon",
            )
        ]
        live = flow_progress.match_live_flows(procs, [wt_380, wt_393], intents)
        rows = flow_progress.build_in_flight_rows(cards, intents, [wt_380, wt_393], [pr], live, now=NOW)
        by_issue = {tuple(r.issue_nums): r for r in rows}
        assert ("380",) in by_issue
        assert "#55" in by_issue[("380",)].pr_ci
        assert by_issue[("380",)].live is True
        assert ("393",) in by_issue
