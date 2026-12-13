import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import pre_commit_check  # noqa: E402


def _write_bean(
    repo_root: Path,
    number: str,
    slug: str = "sample-bean",
    *,
    header_id: str | None = None,
    title_line: str = 'title: "Unique Bean Title"',
    status: str = "todo",
    created_at: str = "2026-12-01T00:00:00Z",
    updated_at: str = "2026-12-01T00:00:00Z",
) -> str:
    beans_dir = repo_root / ".beans"
    beans_dir.mkdir(parents=True, exist_ok=True)
    rel = f".beans/holon-agentic-coder-ref-metadata-{number}--{slug}.md"
    header = f"# {header_id}\n" if header_id else ""
    (repo_root / rel).write_text(
        f"---\n{header}{title_line}\nstatus: {status}\ntype: task\n"
        f"created_at: {created_at}\nupdated_at: {updated_at}\n---\n\n## Notes\n\n- note\n",
        encoding="utf-8",
    )
    return rel


class TestPreCommitCheck:
    def test_disallowed_scratch_paths(self) -> None:
        assert pre_commit_check.is_disallowed_scratch_path("tmp/test_write.txt") is not None
        assert pre_commit_check.is_disallowed_scratch_path("debug.tmp") is not None
        assert pre_commit_check.is_disallowed_scratch_path("run.log") is not None
        assert pre_commit_check.is_disallowed_scratch_path(".index/action_index.db") is not None
        assert pre_commit_check.is_disallowed_scratch_path("holon-knowledge/.index/action_index.db") is not None

        assert pre_commit_check.is_disallowed_scratch_path("src/main.py") is None
        assert pre_commit_check.is_disallowed_scratch_path("README.md") is None

    def test_scan_file_for_secrets_detects_credentials(self, tmp_path: Path) -> None:
        secret_file = tmp_path / "leaked.py"
        # why: tokens are built at run time so this file itself never trips a secret scanner
        google_key = "AIza" + "SyB1234567890abcdefghijklmnopqrstuv"
        gh_pat = "ghp_" + "1234567890abcdefghijklmnopqrstuvwxyzABCD"
        openai_key = "sk-proj-" + "1234567890abcdefghijklmnopqrstuvwx"
        secret_file.write_text(f"GOOGLE_KEY = '{google_key}'\nGITHUB_TOKEN = '{gh_pat}'\nOPENAI_KEY = '{openai_key}'\n")

        findings = pre_commit_check.scan_file_for_secrets(secret_file, display_path="leaked.py")
        assert len(findings) == 3
        assert any("Google AI API Key" in f and "leaked.py:1" in f for f in findings)
        assert any("GitHub Personal Access Token" in f and "leaked.py:2" in f for f in findings)
        assert any("OpenAI API Key" in f and "leaked.py:3" in f for f in findings)

    def test_clean_files_pass(self, tmp_path: Path) -> None:
        clean_file = tmp_path / "clean.py"
        clean_file.write_text("def add(a: int, b: int) -> int:\n    return a + b\n")

        exit_code = pre_commit_check.main(["--repo-root", str(tmp_path), "--files", "clean.py"])
        assert exit_code == 0

    def test_cli_fails_on_scratch_or_secret(self, tmp_path: Path) -> None:
        scratch_dir = tmp_path / "tmp"
        scratch_dir.mkdir()
        scratch = scratch_dir / "test.txt"
        scratch.write_text("hello\n")

        exit_code = pre_commit_check.main(["--repo-root", str(tmp_path), "--files", "tmp/test.txt"])
        assert exit_code == 1

    @pytest.mark.parametrize("status", ["draft", "todo", "in-progress", "completed", "scrapped"])
    def test_valid_bean_passes_all_statuses_and_multiline_title(self, tmp_path: Path, status: str) -> None:
        rel = _write_bean(
            tmp_path,
            "0417",
            header_id="holon-agentic-coder-ref-metadata-0417",
            title_line='title:\n  "Wrapped Valid Title"',
            status=status,
        )
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", rel]) == 0

    def test_bean_header_id_optional_when_absent_and_rejected_on_mismatch(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        absent = _write_bean(tmp_path, "0418", header_id=None, title_line='title: "No Header"')
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", absent]) == 0

        mismatched = _write_bean(
            tmp_path,
            "0417",
            header_id="holon-agentic-coder-ref-metadata-0416",
            title_line='title: "Mismatched Header"',
        )
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", mismatched]) == 1
        assert "does not match file name" in capsys.readouterr().err

    def test_bean_empty_title_and_invalid_status_fail(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        empty = _write_bean(tmp_path, "0417", title_line='title: ""')
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", empty]) == 1
        assert "empty title" in capsys.readouterr().err

        bad_status = _write_bean(tmp_path, "0418", title_line='title: "Valid"', status="done")
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", bad_status]) == 1
        assert "invalid status" in capsys.readouterr().err

    def test_bean_duplicate_title_fails_against_active_and_allows_closed(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_bean(tmp_path, "0416", slug="active", title_line='title: "Shared Title"', status="in-progress")
        _write_bean(tmp_path, "0415", slug="closed", title_line='title: "Old Done Title"', status="completed")

        dup_active = _write_bean(tmp_path, "0417", slug="dup", title_line='title:\n  "Shared Title"', status="todo")
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", dup_active]) == 1
        assert "duplicate title" in capsys.readouterr().err

        reuse_closed = _write_bean(tmp_path, "0418", slug="reuse", title_line='title: "Old Done Title"', status="todo")
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", reuse_closed]) == 0

    def test_bean_quoted_or_non_utc_timestamps_fail(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        quoted = _write_bean(
            tmp_path,
            "0417",
            title_line='title: "Quoted Stamp"',
            created_at='"2026-12-01T00:00:00Z"',
        )
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", quoted]) == 1
        assert "unquoted" in capsys.readouterr().err

        non_utc = _write_bean(
            tmp_path,
            "0418",
            title_line='title: "Offset Stamp"',
            updated_at="2026-12-01T11:00:00+11:00",
        )
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", non_utc]) == 1
        assert "strict UTC" in capsys.readouterr().err

    def test_non_bean_markdown_under_beans_dir_is_skipped(self, tmp_path: Path) -> None:
        beans_dir = tmp_path / ".beans"
        beans_dir.mkdir(parents=True, exist_ok=True)
        (beans_dir / "README.md").write_text("# Beans\n", encoding="utf-8")
        assert pre_commit_check.main(["--repo-root", str(tmp_path), "--files", ".beans/README.md"]) == 0
