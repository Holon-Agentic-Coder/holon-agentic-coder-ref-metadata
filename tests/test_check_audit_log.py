import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import check_audit_log
import staged_validation

ROOT = Path(__file__).resolve().parent.parent


def test_incomplete_entry_without_supersede_fails() -> None:
    log = (
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-11-28T00:03:59Z — Fifth-Merge Audit\n\n"
        "- **Per-step timing table:** **not completed**.\n"
    )
    problems = check_audit_log.check_audit_log(log)
    assert len(problems) == 1
    assert "2026-11-28T00:03:59Z" in problems[0]
    assert "not completed" in problems[0]


def test_incomplete_entry_with_inline_superseded_by_passes() -> None:
    log = (
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-11-28T00:03:59Z — Fifth-Merge Audit\n\n"
        "- **Per-step timing table:** **not completed** (Superseded by 2026-11-30T23:15:01Z).\n"
    )
    assert check_audit_log.check_audit_log(log) == []


def test_incomplete_entry_superseded_by_newer_entry_passes() -> None:
    log = (
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-11-30T23:15:01Z — Session-Start Audit (supersedes the 2026-11-28T00:03:59Z entry)\n\n"
        "- **Supersede note:** the 2026-11-28T00:03:59Z entry stayed partial.\n\n"
        "### 2026-11-28T00:03:59Z — Fifth-Merge Audit\n\n"
        "- **Per-step timing table:** **not completed**.\n"
    )
    assert check_audit_log.check_audit_log(log) == []


def test_older_entry_cannot_supersede_a_newer_incomplete_entry() -> None:
    log = (
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-11-30T23:15:01Z — Session-Start Audit\n\n"
        "- **Per-step timing table:** **not completed**.\n\n"
        "### 2026-11-28T00:03:59Z — Fifth-Merge Audit\n\n"
        "- Supersedes 2026-11-30T23:15:01Z.\n"
    )
    problems = check_audit_log.check_audit_log(log)
    assert len(problems) == 1
    assert "2026-11-30T23:15:01Z" in problems[0]


def test_real_audit_log_passes() -> None:
    assert check_audit_log.main([str(ROOT / ".beans" / "self-improvement-audits.md")]) == 0


def test_hygiene_workflow_and_audit_doc_reference_write_once_last_rule() -> None:
    workflow = (ROOT / ".github" / "workflows" / "test-hygiene.yml").read_text(encoding="utf-8")
    audit_doc = (ROOT / ".agents" / "self-improvement-audit.md").read_text(encoding="utf-8")
    assert "check_audit_log.py" in workflow
    assert "Write once, last" in audit_doc
    assert "check_audit_log.py" in audit_doc


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1"},
    )


def test_staged_validation_rejects_incomplete_staged_audit_entry(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "t")
    audits = tmp_path / ".beans" / "self-improvement-audits.md"
    audits.parent.mkdir(parents=True)
    audits.write_text(
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-12-01T00:00:00Z — Audit\n\n"
        "- **Per-step timing table:** **not completed**.\n",
        encoding="utf-8",
    )
    _git(tmp_path, "add", ".beans/self-improvement-audits.md")
    problems = staged_validation.staged_problems(tmp_path, datetime(2026, 12, 1, 0, 5, 0, tzinfo=UTC))
    assert any("not completed" in problem for problem in problems)


def test_audit_due_trigger_flags_fifth_merge_and_session_start_and_passes_under_threshold(tmp_path: Path) -> None:
    log_path = tmp_path / "self-improvement-audits.md"
    log_path.write_text(
        "# Self-Improvement Audit Log\n\n## Entries\n\n"
        "### 2026-12-13T10:00:00Z — Fifth-Merge Audit (supersedes the 2026-12-13T09:00:00Z entry)\n\n"
        "- **Trigger:** merge 5.\n\n"
        "### 2026-12-13T09:00:00Z — Partial Audit\n\n"
        "- **Per-step timing table:** **not completed** (Superseded by 2026-12-13T10:00:00Z).\n",
        encoding="utf-8",
    )
    four_merges = {
        "Holon-Agentic-Coder/holon-agentic-coder": [
            {"number": 1, "mergedAt": "2026-12-13T10:30:00Z"},
            {"number": 2, "mergedAt": "2026-12-13T11:30:00Z"},
        ],
        "Holon-Agentic-Coder/holon-coherence": [
            {"number": 3, "mergedAt": "2026-12-13T12:00:00Z"},
            {"number": 4, "mergedAt": "2026-12-13T12:30:00Z"},
            {"number": 9, "mergedAt": "2026-12-13T09:00:00Z"},
        ],
    }
    text = log_path.read_text(encoding="utf-8")
    msg, errs = check_audit_log.audit_due_problems(
        text, four_merges, session_started_at=datetime(2026, 12, 13, 9, 30, 0, tzinfo=UTC)
    )
    assert errs == [] and "4 of 5 merges" in msg

    five_merges = {
        **four_merges,
        "Holon-Agentic-Coder/holon-coherence": [
            *four_merges["Holon-Agentic-Coder/holon-coherence"],
            {"number": 5, "mergedAt": "2026-12-13T13:00:00Z"},
        ],
    }
    due_msg, due_errs = check_audit_log.audit_due_problems(text, five_merges)
    assert len(due_errs) == 1 and "5 merges since" in due_msg

    sess_msg, sess_errs = check_audit_log.audit_due_problems(
        text, four_merges, session_started_at=datetime(2026, 12, 13, 10, 15, 0, tzinfo=UTC)
    )
    assert len(sess_errs) == 1 and "session start" in sess_msg

    assert (
        check_audit_log.main(
            [str(log_path), "--check-due"],
            pr_fetcher=lambda repo: four_merges[repo],
        )
        == 0
    )
    assert (
        check_audit_log.main(
            [str(log_path), "--check-due"],
            pr_fetcher=lambda repo: five_merges[repo],
        )
        == 1
    )
