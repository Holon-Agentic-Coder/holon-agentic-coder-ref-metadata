import json
from datetime import UTC, datetime
from pathlib import Path

import prioritise_beans
import prioritise_beans_document
import prioritise_beans_live
import pytest


def make_bean(beans_dir: Path, bean_num: str, frontmatter: str, body: str = "## Summary\n\nA bean.\n") -> Path:
    path = beans_dir / f"holon-agentic-coder-ref-metadata-{bean_num}--test-bean.md"
    path.write_text(f"---\n{frontmatter}\n---\n\n{body}", encoding="utf-8")
    return path


class TestParseFrontmatter:
    def test_folded_quoted_title_real_bean_0153_shape(self) -> None:
        content = (
            "---\n"
            "# holon-agentic-coder-ref-metadata-0153\n"
            "title:\n"
            '  "Remove comments and docstrings from all code (Python, shell, JavaScript, build and CI files); '
            "make code\n"
            '  self-documenting"\n'
            "status: todo\n"
            "---\n"
        )
        fm = prioritise_beans.parse_frontmatter(content)
        assert fm["title"] == (
            "Remove comments and docstrings from all code (Python, shell, JavaScript, build and CI files); "
            "make code self-documenting"
        )
        assert fm["status"] == "todo"

    def test_tags_list_after_key_is_not_a_scalar_continuation(self) -> None:
        content = "---\ntitle: Short title\ntags:\n  - ledger\n  - calibration\nstatus: todo\n---\n"
        fm = prioritise_beans.parse_frontmatter(content)
        assert fm["title"] == "Short title"
        assert fm["tags"] == ""
        assert fm["status"] == "todo"

    def test_blank_indented_line_ends_continuation(self) -> None:
        content = '---\ntitle:\n  "A title"\n   \nstatus: todo\n---\n'
        fm = prioritise_beans.parse_frontmatter(content)
        assert fm["title"] == "A title"
        assert fm["status"] == "todo"

    def test_paired_quote_stripping(self) -> None:
        content = '---\na: "double quoted"\nb: \'single quoted\'\nc: "unpaired\nd: plain\n---\n'
        fm = prioritise_beans.parse_frontmatter(content)
        assert fm["a"] == "double quoted"
        assert fm["b"] == "single quoted"
        assert fm["c"] == '"unpaired'
        assert fm["d"] == "plain"

    def test_missing_frontmatter_returns_empty(self) -> None:
        assert prioritise_beans.parse_frontmatter("# No frontmatter here\n") == {}


class TestPriorityMapping:
    def test_critical_maps_to_p0(self, tmp_path: Path) -> None:
        path = make_bean(tmp_path, "9001", "title: T\nstatus: todo\npriority: critical")
        bean = prioritise_beans.extract_bean_metadata(str(path))
        assert bean is not None
        assert bean["priority_level"] == "P0"

    def test_high_normal_medium_map_to_p1(self, tmp_path: Path) -> None:
        for i, priority in enumerate(("high", "normal", "medium")):
            path = make_bean(tmp_path, f"900{2 + i}", f"title: T\nstatus: todo\npriority: {priority}")
            bean = prioritise_beans.extract_bean_metadata(str(path))
            assert bean is not None
            assert bean["priority_level"] == "P1", priority

    def test_low_and_minor_map_to_p2(self, tmp_path: Path) -> None:
        for i, priority in enumerate(("low", "minor")):
            path = make_bean(tmp_path, f"900{5 + i}", f"title: T\nstatus: todo\npriority: {priority}")
            bean = prioritise_beans.extract_bean_metadata(str(path))
            assert bean is not None
            assert bean["priority_level"] == "P2", priority

    def test_template_and_non_bean_files_are_skipped(self, tmp_path: Path) -> None:
        template = tmp_path / "template.md"
        template.write_text("---\ntitle: T\n---\n", encoding="utf-8")
        assert prioritise_beans.extract_bean_metadata(str(template)) is None


class TestScanBeansSortAndStats:
    def test_sort_overrides_order_then_priority_then_number_desc(self, tmp_path: Path) -> None:
        override_nums = list(prioritise_beans.OVERRIDES)
        first, second = override_nums[0], override_nums[1]
        make_bean(tmp_path, second, "title: B\nstatus: todo\npriority: normal")
        make_bean(tmp_path, first, "title: A\nstatus: in-progress\npriority: critical")
        make_bean(tmp_path, "9998", "title: C\nstatus: todo\npriority: critical")
        make_bean(tmp_path, "9999", "title: D\nstatus: todo\npriority: normal")
        active, stats = prioritise_beans.scan_beans(str(tmp_path))
        assert [b["bean_num"] for b in active] == [first, second, "9998", "9999"]
        assert active[0]["priority_display"] == prioritise_beans.OVERRIDES[first]["priority"]
        assert active[2]["priority_display"] == "**P0**"

    def test_number_descending_breaks_priority_ties(self, tmp_path: Path) -> None:
        make_bean(tmp_path, "9001", "title: Old\nstatus: todo\npriority: normal")
        make_bean(tmp_path, "9002", "title: New\nstatus: todo\npriority: normal")
        active, _ = prioritise_beans.scan_beans(str(tmp_path))
        assert [b["bean_num"] for b in active] == ["9002", "9001"]

    def test_out_of_audit_scope_sorts_after_all_audit_beans_as_p3(self, tmp_path: Path) -> None:
        override_num = next(iter(prioritise_beans.OVERRIDES))
        out_num = next(iter(prioritise_beans.OUT_OF_AUDIT_SCOPE))
        make_bean(tmp_path, out_num, "title: Unrelated\nstatus: in-progress\npriority: critical")
        make_bean(tmp_path, "9997", "title: Audit low\nstatus: todo\npriority: low")
        make_bean(tmp_path, override_num, "title: Audit override\nstatus: todo\npriority: high")
        active, _ = prioritise_beans.scan_beans(str(tmp_path))
        assert [b["bean_num"] for b in active] == [override_num, "9997", out_num]
        assert active[-1]["priority_display"] == "**P3**"

    def test_stats_count_statuses_separately(self, tmp_path: Path) -> None:
        make_bean(tmp_path, "9001", "title: A\nstatus: completed")
        make_bean(tmp_path, "9002", "title: B\nstatus: scrapped")
        make_bean(tmp_path, "9003", "title: C\nstatus: in-progress")
        make_bean(tmp_path, "9004", "title: D\nstatus: todo")
        make_bean(tmp_path, "9005", "title: E\nstatus: draft")
        _, stats = prioritise_beans.scan_beans(str(tmp_path))
        assert stats == {
            "total_tracked": 5,
            "completed": 1,
            "scrapped": 1,
            "active": 3,
            "in_progress": 1,
            "draft": 1,
        }


class TestGenerateTriageDocument:
    @staticmethod
    def _stats(active: int, in_progress: int, draft: int) -> dict[str, int]:
        return {
            "total_tracked": 163,
            "completed": 138,
            "scrapped": 2,
            "active": active,
            "in_progress": in_progress,
            "draft": draft,
        }

    def test_zero_drafts_keeps_committed_wording(self) -> None:
        doc = prioritise_beans.generate_triage_document([], self._stats(23, 3, 0), timestamp_str="TS")
        assert "- **Active**: 23 (14.1%), of which 3 are in progress and 20 are todo" in doc

    def test_draft_beans_are_not_counted_as_todo(self) -> None:
        doc = prioritise_beans.generate_triage_document([], self._stats(23, 3, 2), timestamp_str="TS")
        assert "of which 3 are in progress, 18 are todo and 2 are draft" in doc

    def test_live_context_and_parked_flows_render_without_completed_beans(self) -> None:
        active = [
            {
                "bean_num": "9101",
                "title": "Active item",
                "status": "todo",
                "priority_display": "**P0**",
                "impact": "High",
                "sizing": "S",
                "domain": "Flow",
                "notes": "Fix bug",
            }
        ]
        live = {
            "main_commits": {"holon-agentic-coder": "abc1234", "holon-coherence": "def5678"},
            "open_prs": {"holon-agentic-coder": [{"number": 801}], "holon-coherence": []},
            "parked_flows": [
                {
                    "repo": "holon-agentic-coder",
                    "slug": "parked-demo",
                    "beans": "9101",
                    "blocked_by": "PR #801 (cli.py)",
                }
            ],
        }
        doc = prioritise_beans.generate_triage_document(
            active,
            self._stats(1, 0, 0),
            timestamp_str="TS",
            live_context=live,
            out_of_scope_ids=set(),
        )
        assert "`holon-agentic-coder` at `abc1234`" in doc
        assert "`holon-agentic-coder`: 1 open (#801)" in doc
        assert "## Parked Flows" in doc
        assert "| 9101 | holon-agentic-coder | `parked-demo` | PR #801 (cli.py) |" in doc
        assert "9101" in doc.split("## Recommended Next Execution Sequence")[1]

    def test_untouched_critical_and_high_harness_beans_age_summary(self, tmp_path: Path) -> None:
        make_bean(
            tmp_path,
            "9110",
            "title: Critical harness\nstatus: todo\npriority: critical\ntags:\n  - harness\n"
            "created_at: 2026-12-13T08:00:00Z\nupdated_at: 2026-12-13T09:00:00Z",
        )
        make_bean(
            tmp_path,
            "9111",
            "title: High harness\nstatus: todo\npriority: high\ntags:\n  - harness\n"
            "created_at: 2026-12-13T11:30:00Z\nupdated_at: 2026-12-13T11:30:00Z",
        )
        make_bean(
            tmp_path,
            "9112",
            "title: Active harness\nstatus: in-progress\npriority: critical\ntags:\n  - harness\n"
            "updated_at: 2026-12-13T01:00:00Z",
        )
        make_bean(
            tmp_path,
            "9113",
            "title: Normal harness\nstatus: todo\npriority: normal\ntags:\n  - harness\n"
            "updated_at: 2026-12-13T01:00:00Z",
        )
        make_bean(
            tmp_path,
            "9114",
            "title: Non-harness critical\nstatus: todo\npriority: critical\ntags:\n  - flow\n"
            "updated_at: 2026-12-13T01:00:00Z",
        )
        out_id = next(iter(prioritise_beans.OUT_OF_AUDIT_SCOPE))
        make_bean(
            tmp_path,
            out_id,
            "title: Deferred harness\nstatus: todo\npriority: high\ntags:\n  - harness\n"
            "updated_at: 2026-12-13T01:00:00Z",
        )
        active, stats = prioritise_beans.scan_beans(str(tmp_path))
        now = datetime(2026, 12, 13, 12, 0, 0, tzinfo=UTC)
        doc = prioritise_beans_document.generate_triage_document(
            active,
            stats,
            timestamp_str="2026-12-13 12:00:00 UTC",
            out_of_scope_ids=set(prioritise_beans.OUT_OF_AUDIT_SCOPE),
            now=now,
        )
        assert "- **Untouched critical/high harness beans**: 2 (oldest 3h00m: 9110 (3h00m), 9111 (30m))" in doc


class TestStaleNarrativeValidationAndParkedScan:
    def test_validate_narrative_references_rejects_completed_beans_and_closed_prs(self) -> None:
        statuses = {"0333": "completed", "0400": "scrapped", "0900": "todo"}
        errors = prioritise_beans_live.validate_narrative_references(
            statuses,
            open_pr_numbers={700},
            narrative_lines=["PR #243 is open and READY."],
            next_sequence_lines=["Recommend bean 0333 next."],
            recommended_lines=["- `0400`: scrapped bean"],
        )
        assert any("0333" in e for e in errors)
        assert any("0400" in e for e in errors)
        assert any("#243" in e for e in errors)

    def test_scrub_stale_override_notes_clears_merged_ready_pr_claim(self) -> None:
        active = [
            {
                "bean_num": "0713",
                "notes": "READY PR #670 (APPROVED 3/3)",
                "from_override": True,
            }
        ]
        prioritise_beans_live.scrub_stale_override_notes(active, {801}, {"0713": "Bean summary"})
        assert active[0]["notes"] == "Bean summary"

    def test_main_collects_parked_flows_and_fails_on_stale_narrative(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir()
        make_bean(beans_dir, "0333", "title: Done bean\nstatus: completed\n")
        make_bean(beans_dir, "0901", "title: Parked bean\nstatus: in-progress\n")

        todo_dir = tmp_path / "todo"
        todo_dir.mkdir()
        (todo_dir / "intent-0901-parked-demo.json").write_text(
            json.dumps({"slug": "parked-demo", "goal": "g", "scope": ["a.py"]}),
            encoding="utf-8",
        )
        cp_dir = tmp_path / "apps" / "holon-agentic-coder" / "flow-parked-demo" / ".holon" / "flow"
        cp_dir.mkdir(parents=True)
        (cp_dir / "checkpoint-parked-demo.json").write_text(
            json.dumps({"admission": {"state": "blocked", "blocked_by": [{"number": 802, "files": ["cli.py"]}]}}),
            encoding="utf-8",
        )

        out = tmp_path / "triage.md"
        rc = prioritise_beans.main(["--beans-dir", str(beans_dir), "--output", str(out), "--no-gh"])
        assert rc == 0
        text = out.read_text(encoding="utf-8")
        assert "| 0901 | holon-agentic-coder | `parked-demo` | PR #802 (cli.py) |" in text
        assert "parked `parked-demo` (blocked by PR #802 (cli.py))" in text
        assert "0333" not in text.split("## Recommended Next Execution Sequence")[1]

        monkeypatch.setattr(prioritise_beans, "EXECUTIVE_SUMMARY_NARRATIVE", ["Ready now: bean 0333"])
        bad_rc = prioritise_beans.main(["--beans-dir", str(beans_dir), "--output", str(out), "--no-gh"])
        assert bad_rc == 1
        assert "0333" in capsys.readouterr().err
