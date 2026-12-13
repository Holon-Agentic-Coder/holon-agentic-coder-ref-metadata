from __future__ import annotations

import json
from pathlib import Path

import bean_progress
from bean_progress_fixtures import NOW, _make_bean, _pr, _wt


def _live(wt: bean_progress.WorktreeFlow, pid: int, slug: str) -> bean_progress.LiveFlowTree:
    return bean_progress.LiveFlowTree(
        pid,
        "00:10:00",
        "running",
        "Claude Code",
        str(wt.path),
        slug,
        [],
        None,
        "claude-opus-5-5",
        "executor",
        False,
        None,
    )


def _closed(number: int, head: str, state: str) -> bean_progress.PullRequestInfo:
    return bean_progress.PullRequestInfo("HAC", number, "t", f"u/{number}", head, "", False, 0, 0, "", state)


class TestMultiRowFlows:
    def _beans(self, tmp_path: Path, nums: list[str], status: str = "in-progress") -> dict:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir(exist_ok=True)
        for n in nums:
            _make_bean(beans_dir, n, f"b{n}", f"title: Bean {n}\nstatus: {status}\n")
        return bean_progress.scan_beans(beans_dir)

    def _three_flows(
        self, tmp_path: Path
    ) -> tuple[dict, list[bean_progress.IntentMapping], list[bean_progress.WorktreeFlow]]:
        beans = self._beans(tmp_path, ["0405"])
        slugs = ["tests-a", "tests-b", "tests-c"]
        intents = [bean_progress.IntentMapping(tmp_path / f"{s}.json", s, ["0405"], s) for s in slugs]
        wts = [_wt(tmp_path, f"flow-{s}", s) for s in slugs]
        return beans, intents, wts

    def test_two_concurrent_flows_of_one_bean_get_two_rows(self, tmp_path: Path) -> None:
        beans, intents, wts = self._three_flows(tmp_path)
        wts = wts[:2]
        prs = [_pr(325, "I-1-tests-a/P-1/E-1/_"), _pr(327, "I-2-tests-b/P-1/E-1/_")]
        wts[0].execution_branch, wts[1].execution_branch = prs[0].head_ref_name, prs[1].head_ref_name
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, prs, {}, now=NOW)
        assert [r.bean_nums for r in rows] == [["0405"], ["0405"]]
        assert {r.slug for r in rows} == {"tests-a", "tests-b"}
        assert sorted("#325" in r.pr_ci or "#327" in r.pr_ci for r in rows) == [True, True]
        text = bean_progress.render_markdown_table(rows)
        assert "- **0405** `tests-a`" in text and "- **0405** `tests-b`" in text

    def test_live_column_dots_and_json(self, tmp_path: Path) -> None:
        beans, intents, wts = self._three_flows(tmp_path)
        live = {str(wts[0].path): _live(wts[0], 1, wts[0].slug)}
        pr = _pr(325, "I-2-tests-b/P-1/E-1/_")
        wts[1].execution_branch = pr.head_ref_name
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [pr], live, now=NOW)
        by_slug = {r.slug: r for r in rows}
        assert by_slug[wts[0].slug].live is True and by_slug[wts[1].slug].live is False
        md = bean_progress.render_markdown_table(rows)
        header = [c.strip() for c in md.splitlines()[0].split("|")]
        assert header[header.index("In Stage") + 1] == "Live"
        lines = md.splitlines()[2 : 2 + len(rows)]
        assert sum(ln.count("🟢") for ln in lines) == 1 and sum(ln.count("🔴") for ln in lines) == 3 and len(rows) == 2
        data = {r["flow"]: r["live"] for r in (r.as_dict() for r in rows)}
        assert data[wts[0].slug] is True and data[wts[1].slug] is False

    def test_not_started_bean_is_red(self, tmp_path: Path) -> None:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir()
        _make_bean(beans_dir, "0500", "x", "title: X\nstatus: in-progress\n")
        beans = bean_progress.scan_beans(beans_dir)
        rows = bean_progress.build_in_flight_rows(beans, [], [], [], {}, now=NOW)
        assert rows[0].stage == "Not started" and rows[0].live is False
        assert "🔴" in bean_progress.render_markdown_table(rows) and rows[0].as_dict()["live"] is False

    def test_live_concurrent_flow_is_never_a_stale_attempt(self, tmp_path: Path) -> None:
        beans, intents, wts = self._three_flows(tmp_path)
        live = {str(w.path): _live(w, i + 1, w.slug) for i, w in enumerate(wts)}
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [], live, now=NOW)
        assert len(rows) == 3
        assert all("stale attempt" not in r.notes_cell() for r in rows)
        assert [r.source for r in rows] == sorted(r.source for r in rows)

    def test_dead_idle_attempt_still_collapses_into_stale_note(self, tmp_path: Path) -> None:
        beans, intents, wts = self._three_flows(tmp_path)
        live = {str(wts[0].path): _live(wts[0], 1, wts[0].slug)}
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [], live, now=NOW)
        assert len(rows) == 1
        assert rows[0].notes_cell().count("stale attempt") == 2

    def test_merged_pr_pending_post_merge(self, tmp_path: Path) -> None:
        beans = self._beans(tmp_path, ["0404", "0419"])
        intents = [bean_progress.IntentMapping(tmp_path / "a.json", "done-flow", ["0404"], "done-flow")]
        head = "I-3-done-flow/P-1/E-1/_"
        wts = [_wt(tmp_path, "flow-done-flow", "done-flow", execution_branch=head, current_stage="calibrate")]
        merged = [_closed(321, head, "MERGED"), _closed(330, "I-9-x/bean-0419/_", "MERGED")]
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [], {}, now=NOW, closed_prs=merged)
        by_bean = {r.bean_nums[0]: r for r in rows}
        assert by_bean["0404"].stage == bean_progress.MERGED_STAGE
        assert "#321" in by_bean["0404"].pr_ci and "merged" in by_bean["0404"].pr_ci
        assert by_bean["0419"].stage == bean_progress.MERGED_STAGE
        assert "post-pr-merge" in by_bean["0419"].notes_cell()

    def test_closed_pr_with_dead_runner_and_completed_bean_omitted(self, tmp_path: Path) -> None:
        beans = self._beans(tmp_path, ["0404"])
        intents = [bean_progress.IntentMapping(tmp_path / "a.json", "gone", ["0404"], "gone")]
        wts = [_wt(tmp_path, "flow-gone", "gone")]
        closed = [_closed(7, "I-4-gone/P-1/E-1/_", "CLOSED")]
        (row,) = bean_progress.build_in_flight_rows(beans, intents, wts, [], {}, now=NOW, closed_prs=closed)
        assert row.stage == bean_progress.CLOSED_STAGE
        beans["0404"].status = "completed"
        assert bean_progress.build_in_flight_rows(beans, intents, wts, [], {}, now=NOW, closed_prs=closed) == []

    def test_non_flow_worktree_is_ignored(self, tmp_path: Path) -> None:
        app = tmp_path / "apps" / "holon-agentic-coder"
        (app / "main").mkdir(parents=True)
        (app / "audit-tmp").mkdir()
        (app / "audit-test-suite").mkdir()
        (app / "proto-demo").mkdir()
        (app / "flow-real").mkdir()
        (app / "other" / ".holon" / "flow").mkdir(parents=True)
        (app / "other" / ".holon" / "flow" / "checkpoint-other.json").write_text("{}", encoding="utf-8")
        repo = bean_progress.RepoTarget("HAC", app, True)
        worktrees = bean_progress.scan_worktrees([repo])
        assert {w.dir_name for w in worktrees} == {"flow-real", "other"}
        (tmp_path / ".beans").mkdir()
        rows = bean_progress.collect_progress(tmp_path, no_gh=True, no_ps=True)
        assert {r.slug for r in rows} == {"real", "other"}

    def test_decomposed_flow_shows_child_n_of_m_and_child_prs(self, tmp_path: Path) -> None:
        beans = self._beans(tmp_path, ["0201"])
        intents = [bean_progress.IntentMapping(tmp_path / "s.json", "big", ["0201"], "big")]
        root = "I-100-big"
        child = f"{root}/P-5-CLA--4-route-ci/P-6/E-7/_"
        children = [{"index": i, "slug": f"c{i}", "pr_number": 310 + i, "merged": i < 4} for i in range(1, 6)]
        wts = [_wt(tmp_path, "flow-big", "big", execution_branch=child, intent_branch=f"{root}/P-5-CLA--4-route-ci/_")]
        wts[0].children = children
        prs = [_pr(340, child)]
        (row,) = bean_progress.build_in_flight_rows(beans, intents, wts, prs, {}, now=NOW)
        assert row.stage == "Stage 3 (child 4 of 5: route-ci)"
        assert "#340" in row.pr_ci and "merged #311 #312 #313" in row.pr_ci
        parent = _pr(350, f"{root}/P-5/_")
        (row2,) = bean_progress.build_in_flight_rows(beans, intents, wts, [prs[0], parent], {}, now=NOW)
        assert "#350" in row2.pr_ci
        wts[0].children = []
        (row3,) = bean_progress.build_in_flight_rows(beans, intents, wts, [], {}, now=NOW)
        assert row3.stage == "Stage 3 (child 4: route-ci)"


OK_HEAD = "h2"


def _gh_item(**over) -> dict:
    item = {
        "state": "OPEN",
        "isDraft": False,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN",
        "headRefOid": OK_HEAD,
        "statusCheckRollup": [{"status": "COMPLETED", "conclusion": "SUCCESS"}, {"state": "SUCCESS"}],
        "files": [{"path": "plans/x/p_calibration.md"}, {"path": "src/a.py"}],
        "commits": [
            {"oid": "h1", "committedDate": "2026-11-27T01:00:00Z"},
            {"oid": OK_HEAD, "committedDate": "2026-11-27T02:00:00Z"},
        ],
        "reviews": [
            {
                "body": "Ensemble Consensus Review — APPROVED",
                "submittedAt": "2026-11-27T02:30:00Z",
                "commit": {"oid": OK_HEAD},
            }
        ],
        "comments": [],
    }
    item.update(over)
    return item


def _no_compare(base: str, head: str) -> list[str] | None:
    return None


class TestMergeColumn:
    def test_ready_pr_is_green(self) -> None:
        assert bean_progress.is_merge_ready(_gh_item(), _no_compare) is True

    def test_approved_but_checks_running_is_red(self) -> None:
        rollup = [{"status": "IN_PROGRESS", "conclusion": ""}]
        assert bean_progress.is_merge_ready(_gh_item(statusCheckRollup=rollup), _no_compare) is False

    def test_approved_but_not_calibrated_is_red(self) -> None:
        assert bean_progress.is_merge_ready(_gh_item(files=[{"path": "src/a.py"}]), _no_compare) is False

    def test_conflicting_is_red(self) -> None:
        item = _gh_item(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
        assert bean_progress.is_merge_ready(item, _no_compare) is False

    def test_merged_is_red(self) -> None:
        assert bean_progress.is_merge_ready(_gh_item(state="MERGED"), _no_compare) is False

    def test_unapproved_is_red(self) -> None:
        assert bean_progress.is_merge_ready(_gh_item(reviews=[]), _no_compare) is False

    def test_comment_approval_counts_for_commit_before_it(self) -> None:
        comment = {"body": "Ensemble Consensus Review — APPROVED", "createdAt": "2026-11-27T02:10:00Z"}
        assert bean_progress.is_merge_ready(_gh_item(reviews=[], comments=[comment]), _no_compare) is True

    def test_approval_on_older_head_ok_only_after_bookkeeping_changes(self) -> None:
        old = [{"body": "Ensemble Consensus Review — APPROVED", "submittedAt": "t", "commit": {"oid": "h1"}}]
        item = _gh_item(reviews=old)
        assert bean_progress.is_merge_ready(item, lambda b, h: ["plans/a.md", "executions/b.json"]) is True
        assert bean_progress.is_merge_ready(item, lambda b, h: ["plans/a.md", "src/a.py"]) is False
        assert bean_progress.is_merge_ready(item, _no_compare) is False

    def test_large_pr_finds_calibration_through_tree_compare(self) -> None:
        files = [{"path": f"src/f{i}.py"} for i in range(150)]
        item = _gh_item(files=files, baseRefOid="b0")
        seen: list[tuple[str, str]] = []

        def added(base: str, head: str) -> bool:
            seen.append((base, head))
            return True

        assert bean_progress.is_merge_ready(item, _no_compare, added) is True
        assert seen == [("b0", OK_HEAD)]
        assert bean_progress.is_merge_ready(item, _no_compare, lambda b, h: False) is False

    def test_small_pr_without_calibration_skips_tree_compare(self) -> None:
        item = _gh_item(files=[{"path": "src/a.py"}])
        assert bean_progress.is_merge_ready(item, _no_compare, lambda b, h: True) is False

    def test_calibration_added_compares_plan_trees(self, monkeypatch) -> None:
        trees = {
            "h:plans": {"I-1": ("s2", "tree"), "I-0": ("s0", "tree")},
            "b:plans": {"I-0": ("s0", "tree")},
            "h:plans/I-1": {"P-1_calibration.md": ("c1", "blob"), "x.md": ("x1", "blob")},
            "b:plans/I-1": {},
        }

        def fake_run(cmd: list[str], **kwargs: object) -> object:
            ref = cmd[2].rsplit("/git/trees/", 1)[1]
            tree = [{"path": p, "sha": s, "type": t} for p, (s, t) in trees.get(ref, {}).items()]
            return type("P", (), {"returncode": 0, "stdout": json.dumps({"tree": tree})})()

        monkeypatch.setattr(bean_progress.subprocess, "run", fake_run)
        assert bean_progress._calibration_added("o/r", "b", "h") is True
        trees["b:plans/I-1"] = {"P-1_calibration.md": ("c1", "blob")}
        assert bean_progress._calibration_added("o/r", "b", "h") is False

    def test_column_after_pr_and_ci_and_json_field(self, tmp_path: Path) -> None:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir()
        _make_bean(beans_dir, "0600", "m", "title: M\nstatus: in-progress\n")
        beans = bean_progress.scan_beans(beans_dir)
        ready = _pr(9, "I-1-m/P-1/E-1/_")
        ready.merge_ready = True
        intents = [bean_progress.IntentMapping(tmp_path / "m.json", "m", ["0600"], "m")]
        wts = [_wt(tmp_path, "flow-m", "m", execution_branch=ready.head_ref_name)]
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [ready], {}, now=NOW)
        for wide in (False, True):
            md = bean_progress.render_markdown_table(rows, wide=wide)
            header = [c.strip() for c in md.splitlines()[0].split("|")]
            assert header[header.index("PR & CI") + 1] == "Merge"
            cells = [c.strip() for c in md.splitlines()[2].split("|")]
            assert cells[header.index("Merge")] == "🟢"
        assert rows[0].as_dict()["mergeable_now"] is True
        assert rows[0].as_dict()["merge_state"] == "ready"
        ready.merge_ready = False
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [ready], {}, now=NOW)
        assert rows[0].as_dict()["mergeable_now"] is False
        assert rows[0].as_dict()["merge_state"] == "not-ready"
        assert bean_progress._merge_dot(rows[0]) == "🔴"

    def test_merged_pr_is_yellow(self, tmp_path: Path) -> None:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir()
        _make_bean(beans_dir, "0404", "m", "title: M\nstatus: in-progress\n")
        beans = bean_progress.scan_beans(beans_dir)
        head = "I-9-x/bean-0404/_"
        intents = [bean_progress.IntentMapping(tmp_path / "m.json", "m", ["0404"], "m")]
        wts = [_wt(tmp_path, "flow-m", "m", execution_branch=head)]
        merged = [_closed(321, head, "MERGED")]
        rows = bean_progress.build_in_flight_rows(beans, intents, wts, [], {}, now=NOW, closed_prs=merged)
        assert rows[0].stage == bean_progress.MERGED_STAGE
        assert rows[0].as_dict()["merge_state"] == "merged"
        assert bean_progress._merge_dot(rows[0]) == "🟡"
