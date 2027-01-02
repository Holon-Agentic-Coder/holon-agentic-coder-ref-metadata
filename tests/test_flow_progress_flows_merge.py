from __future__ import annotations

import json
from pathlib import Path

import flow_progress
from flow_progress_fixtures import NOW, _card, _pr, _wt


def _live(wt: flow_progress.WorktreeFlow, pid: int, slug: str) -> flow_progress.LiveFlowTree:
    return flow_progress.LiveFlowTree(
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


def _closed(number: int, head: str, state: str) -> flow_progress.PullRequestInfo:
    return flow_progress.PullRequestInfo("HAC", number, "t", f"u/{number}", head, "", False, 0, 0, "", state)


class TestMultiRowFlows:
    def _cards(self, nums: list[str], status: str = "in progress") -> list[flow_progress.ProjectCard]:
        return [_card(n, title=f"Issue {n}", status=status) for n in nums]

    def _three_flows(
        self, tmp_path: Path
    ) -> tuple[list[flow_progress.ProjectCard], list[flow_progress.IntentMapping], list[flow_progress.WorktreeFlow]]:
        cards = self._cards(["405"])
        slugs = ["tests-a", "tests-b", "tests-c"]
        intents = [flow_progress.IntentMapping(tmp_path / f"{s}.json", s, ["405"], s) for s in slugs]
        wts = [_wt(tmp_path, f"flow-{s}", s) for s in slugs]
        return cards, intents, wts

    def test_two_concurrent_flows_of_one_issue_get_two_rows(self, tmp_path: Path) -> None:
        cards, intents, wts = self._three_flows(tmp_path)
        wts = wts[:2]
        prs = [_pr(325, "I-1-tests-a/P-1/E-1/_"), _pr(327, "I-2-tests-b/P-1/E-1/_")]
        wts[0].execution_branch, wts[1].execution_branch = prs[0].head_ref_name, prs[1].head_ref_name
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, prs, {}, now=NOW)
        assert [r.issue_nums for r in rows] == [["405"], ["405"]]
        assert {r.slug for r in rows} == {"tests-a", "tests-b"}
        assert sorted("#325" in r.pr_ci or "#327" in r.pr_ci for r in rows) == [True, True]
        text = flow_progress.render_markdown_table(rows)
        assert "- **#405** `tests-a`" in text and "- **#405** `tests-b`" in text

    def test_live_column_dots_and_json(self, tmp_path: Path) -> None:
        cards, intents, wts = self._three_flows(tmp_path)
        live = {str(wts[0].path): _live(wts[0], 1, wts[0].slug)}
        pr = _pr(325, "I-2-tests-b/P-1/E-1/_")
        wts[1].execution_branch = pr.head_ref_name
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [pr], live, now=NOW)
        by_slug = {r.slug: r for r in rows}
        assert by_slug[wts[0].slug].live is True and by_slug[wts[1].slug].live is False
        md = flow_progress.render_markdown_table(rows)
        header = [c.strip() for c in md.splitlines()[0].split("|")]
        assert header[header.index("In Stage") + 1] == "Live"
        lines = md.splitlines()[2 : 2 + len(rows)]
        assert sum(ln.count("🟢") for ln in lines) == 1 and sum(ln.count("🔴") for ln in lines) == 3 and len(rows) == 2
        data = {r["flow"]: r["live"] for r in (r.as_dict() for r in rows)}
        assert data[wts[0].slug] is True and data[wts[1].slug] is False

    def test_not_started_active_card_is_red(self) -> None:
        cards = self._cards(["500"])
        rows = flow_progress.build_in_flight_rows(cards, [], [], [], {}, now=NOW)
        assert rows[0].stage == "Not started" and rows[0].live is False
        assert "🔴" in flow_progress.render_markdown_table(rows) and rows[0].as_dict()["live"] is False

    def test_in_review_card_without_pr_renders_in_review_stage(self) -> None:
        cards = [_card("501", title="Review card", status="in review", host="m5-max.local")]
        rows = flow_progress.build_in_flight_rows(cards, [], [], [], {}, now=NOW)
        assert rows[0].stage == "In review"
        assert "host: m5-max.local" in rows[0].notes

    def test_live_concurrent_flow_is_never_a_stale_attempt(self, tmp_path: Path) -> None:
        cards, intents, wts = self._three_flows(tmp_path)
        live = {str(w.path): _live(w, i + 1, w.slug) for i, w in enumerate(wts)}
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [], live, now=NOW)
        assert len(rows) == 3
        assert all("stale attempt" not in r.notes_cell() for r in rows)
        assert [r.source for r in rows] == sorted(r.source for r in rows)

    def test_dead_idle_attempt_still_collapses_into_stale_note(self, tmp_path: Path) -> None:
        cards, intents, wts = self._three_flows(tmp_path)
        live = {str(wts[0].path): _live(wts[0], 1, wts[0].slug)}
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [], live, now=NOW)
        assert len(rows) == 1
        assert rows[0].notes_cell().count("stale attempt") == 2

    def test_merged_pr_pending_post_merge(self, tmp_path: Path) -> None:
        cards = self._cards(["404", "419"])
        intents = [flow_progress.IntentMapping(tmp_path / "a.json", "done-flow", ["404"], "done-flow")]
        head = "I-3-done-flow/P-1/E-1/_"
        wts = [_wt(tmp_path, "flow-done-flow", "done-flow", execution_branch=head, current_stage="calibrate")]
        merged = [_closed(321, head, "MERGED"), _closed(330, "I-9-x/issue-419/_", "MERGED")]
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW, closed_prs=merged)
        by_issue = {r.issue_nums[0]: r for r in rows}
        assert by_issue["404"].stage == flow_progress.MERGED_STAGE
        assert "#321" in by_issue["404"].pr_ci and "merged" in by_issue["404"].pr_ci
        assert by_issue["419"].stage == flow_progress.MERGED_STAGE
        assert "post-pr-merge" in by_issue["419"].notes_cell()

    def test_closed_pr_with_dead_runner_and_done_card_omitted(self, tmp_path: Path) -> None:
        cards = self._cards(["404"])
        intents = [flow_progress.IntentMapping(tmp_path / "a.json", "gone", ["404"], "gone")]
        wts = [_wt(tmp_path, "flow-gone", "gone")]
        closed = [_closed(7, "I-4-gone/P-1/E-1/_", "CLOSED")]
        (row,) = flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW, closed_prs=closed)
        assert row.stage == flow_progress.CLOSED_STAGE
        cards[0].status = "done"
        assert flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW, closed_prs=closed) == []

    def test_non_flow_worktree_is_ignored(self, tmp_path: Path) -> None:
        app = tmp_path / "apps" / "holon-agentic-coder"
        (app / "main").mkdir(parents=True)
        (app / "audit-tmp").mkdir()
        (app / "audit-test-suite").mkdir()
        (app / "proto-demo").mkdir()
        (app / "flow-real").mkdir()
        (app / "other" / ".holon" / "flow").mkdir(parents=True)
        (app / "other" / ".holon" / "flow" / "checkpoint-other.json").write_text("{}", encoding="utf-8")
        repo = flow_progress.RepoTarget("HAC", app, True)
        worktrees = flow_progress.scan_worktrees([repo])
        assert {w.dir_name for w in worktrees} == {"flow-real", "other"}
        rows = flow_progress.collect_progress(tmp_path, project_cards=[], no_gh=True, no_ps=True)
        assert {r.slug for r in rows} == {"real", "other"}

    def test_decomposed_flow_shows_child_n_of_m_and_child_prs(self, tmp_path: Path) -> None:
        cards = self._cards(["201"])
        intents = [flow_progress.IntentMapping(tmp_path / "s.json", "big", ["201"], "big")]
        root = "I-100-big"
        child = f"{root}/P-5-CLA--4-route-ci/P-6/E-7/_"
        children = [{"index": i, "slug": f"c{i}", "pr_number": 310 + i, "merged": i < 4} for i in range(1, 6)]
        wts = [_wt(tmp_path, "flow-big", "big", execution_branch=child, intent_branch=f"{root}/P-5-CLA--4-route-ci/_")]
        wts[0].children = children
        prs = [_pr(340, child)]
        (row,) = flow_progress.build_in_flight_rows(cards, intents, wts, prs, {}, now=NOW)
        assert row.stage == "Stage 3 (child 4 of 5: route-ci)"
        assert "#340" in row.pr_ci and "merged #311 #312 #313" in row.pr_ci
        parent = _pr(350, f"{root}/P-5/_")
        (row2,) = flow_progress.build_in_flight_rows(cards, intents, wts, [prs[0], parent], {}, now=NOW)
        assert "#350" in row2.pr_ci
        wts[0].children = []
        (row3,) = flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW)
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
        assert flow_progress.is_merge_ready(_gh_item(), _no_compare) is True

    def test_approved_but_checks_running_is_red(self) -> None:
        rollup = [{"status": "IN_PROGRESS", "conclusion": ""}]
        assert flow_progress.is_merge_ready(_gh_item(statusCheckRollup=rollup), _no_compare) is False

    def test_approved_but_not_calibrated_is_red(self) -> None:
        assert flow_progress.is_merge_ready(_gh_item(files=[{"path": "src/a.py"}]), _no_compare) is False

    def test_conflicting_is_red(self) -> None:
        item = _gh_item(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
        assert flow_progress.is_merge_ready(item, _no_compare) is False

    def test_merged_is_red(self) -> None:
        assert flow_progress.is_merge_ready(_gh_item(state="MERGED"), _no_compare) is False

    def test_unapproved_is_red(self) -> None:
        assert flow_progress.is_merge_ready(_gh_item(reviews=[]), _no_compare) is False

    def test_comment_approval_counts_for_commit_before_it(self) -> None:
        comment = {"body": "Ensemble Consensus Review — APPROVED", "createdAt": "2026-11-27T02:10:00Z"}
        assert flow_progress.is_merge_ready(_gh_item(reviews=[], comments=[comment]), _no_compare) is True

    def test_approval_on_older_head_ok_only_after_bookkeeping_changes(self) -> None:
        old = [{"body": "Ensemble Consensus Review — APPROVED", "submittedAt": "t", "commit": {"oid": "h1"}}]
        item = _gh_item(reviews=old)
        assert flow_progress.is_merge_ready(item, lambda b, h: ["plans/a.md", "executions/b.json"]) is True
        assert flow_progress.is_merge_ready(item, lambda b, h: ["plans/a.md", "src/a.py"]) is False
        assert flow_progress.is_merge_ready(item, _no_compare) is False

    def test_large_pr_finds_calibration_through_tree_compare(self) -> None:
        files = [{"path": f"src/f{i}.py"} for i in range(150)]
        item = _gh_item(files=files, baseRefOid="b0")
        seen: list[tuple[str, str]] = []

        def added(base: str, head: str) -> bool:
            seen.append((base, head))
            return True

        assert flow_progress.is_merge_ready(item, _no_compare, added) is True
        assert seen == [("b0", OK_HEAD)]
        assert flow_progress.is_merge_ready(item, _no_compare, lambda b, h: False) is False

    def test_small_pr_without_calibration_skips_tree_compare(self) -> None:
        item = _gh_item(files=[{"path": "src/a.py"}])
        assert flow_progress.is_merge_ready(item, _no_compare, lambda b, h: True) is False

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

        monkeypatch.setattr(flow_progress.subprocess, "run", fake_run)
        assert flow_progress._calibration_added("o/r", "b", "h") is True
        trees["b:plans/I-1"] = {"P-1_calibration.md": ("c1", "blob")}
        assert flow_progress._calibration_added("o/r", "b", "h") is False

    def test_column_after_pr_and_ci_and_json_field(self, tmp_path: Path) -> None:
        cards = [_card("600", title="Issue 600", status="in progress")]
        ready = _pr(9, "I-1-m/P-1/E-1/_")
        ready.merge_ready = True
        intents = [flow_progress.IntentMapping(tmp_path / "m.json", "m", ["600"], "m")]
        wts = [_wt(tmp_path, "flow-m", "m", execution_branch=ready.head_ref_name)]
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [ready], {}, now=NOW)
        for wide in (False, True):
            md = flow_progress.render_markdown_table(rows, wide=wide)
            header = [c.strip() for c in md.splitlines()[0].split("|")]
            assert header[header.index("PR & CI") + 1] == "Merge"
            cells = [c.strip() for c in md.splitlines()[2].split("|")]
            assert cells[header.index("Merge")] == "🟢"
        assert rows[0].as_dict()["mergeable_now"] is True
        assert rows[0].as_dict()["merge_state"] == "ready"
        ready.merge_ready = False
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [ready], {}, now=NOW)
        assert rows[0].as_dict()["mergeable_now"] is False
        assert rows[0].as_dict()["merge_state"] == "not-ready"
        assert flow_progress._merge_dot(rows[0]) == "🔴"

    def test_merged_pr_is_yellow(self, tmp_path: Path) -> None:
        cards = [_card("404", title="Issue 404", status="in progress")]
        head = "I-9-x/issue-404/_"
        intents = [flow_progress.IntentMapping(tmp_path / "m.json", "m", ["404"], "m")]
        wts = [_wt(tmp_path, "flow-m", "m", execution_branch=head)]
        merged = [_closed(321, head, "MERGED")]
        rows = flow_progress.build_in_flight_rows(cards, intents, wts, [], {}, now=NOW, closed_prs=merged)
        assert rows[0].stage == flow_progress.MERGED_STAGE
        assert rows[0].as_dict()["merge_state"] == "merged"
        assert flow_progress._merge_dot(rows[0]) == "🟡"


class TestSlotPrefixedSlugs:
    def test_worktree_and_checkpoint_extract_card_not_slot_index(self, tmp_path: Path) -> None:
        root = tmp_path / "apps" / "holon-agentic-coder"
        for slug, branch_num in (("agy-4-c2356", "2356"), ("claude-2-c1998", "1998")):
            wt = root / f"flow-{slug}"
            (wt / ".holon" / "flow").mkdir(parents=True)
            (wt / ".holon" / "flow" / f"checkpoint-{slug}.json").write_text(
                json.dumps(
                    {
                        "intent_slug": slug,
                        "current_stage": "execute",
                        "context": {
                            "intent_branch": f"I-1798796132-{slug}/_",
                            "intent_data": {"title": f"Card {branch_num}"},
                        },
                    }
                ),
                encoding="utf-8",
            )
        flows = {f.slug: f for f in flow_progress.scan_worktrees([flow_progress.RepoTarget("HAC", root, True)])}
        assert flows["agy-4-c2356"].embedded_issue_nums == ["2356"]
        assert flows["claude-2-c1998"].embedded_issue_nums == ["1998"]

    def test_pr_branch_slot_slug_maps_to_card_not_slot_index(self) -> None:
        cards = [
            _card("4", title="Unrelated issue 4", status="in progress"),
            _card("2", title="Unrelated issue 2", status="in progress"),
            _card("2356", title="Review path distinction", status="in progress"),
            _card("1998", title="Slot card 1998", status="in progress"),
        ]
        prs = [
            _pr(2411, "I-1798796132-agy-4-c2356/P-1798796184-ANA-G4N/E-1798796430-ANA-G4N/_", "feat(agy): 4 c2356"),
            _pr(2415, "I-1798796200-claude-2-c1998/P-1/E-1/_", "chore(claude): 2-c1998"),
        ]
        rows = flow_progress.build_in_flight_rows(cards, [], [], prs, {}, now=NOW)
        by_pr = {r.source: r.issue_nums for r in rows}
        assert by_pr["PR #2411"] == ["2356"]
        assert by_pr["PR #2415"] == ["1998"]
