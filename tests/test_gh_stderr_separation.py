import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / ".agents"
SHELL_GH_MERGED_STDERR = re.compile(r"\bgh\s+(?:pr\s+(?:view|list|diff)|api)\b[^\n`]*2>&1")


def _calls_gh_with_merged_stderr(tree: ast.AST) -> list[int]:
    lines: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        has_stdout_stderr = any(
            kw.arg == "stderr"
            and isinstance(kw.value, ast.Attribute)
            and kw.value.attr == "STDOUT"
            and isinstance(kw.value.value, ast.Name)
            and kw.value.value.id == "subprocess"
            for kw in node.keywords
        )
        if not has_stdout_stderr:
            continue
        source_segment = ast.unparse(node)
        if '"gh"' in source_segment or "'gh'" in source_segment:
            lines.append(node.lineno)
    return lines


def test_no_agents_python_script_merges_stderr_into_gh_stdout() -> None:
    offending: list[str] = []
    for path in sorted(AGENTS_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _calls_gh_with_merged_stderr(tree):
            offending.append(f"{path.relative_to(ROOT)}:{lineno}")
    assert offending == []


def test_no_agents_shell_or_skill_doc_merges_stderr_on_gh_reads() -> None:
    offending: list[str] = []
    for suffix in ("*.sh", "*.md"):
        for path in sorted(AGENTS_DIR.rglob(suffix)):
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if SHELL_GH_MERGED_STDERR.search(line):
                    offending.append(f"{path.relative_to(ROOT)}:{lineno}: {line.strip()}")
    assert offending == []


def test_detector_flags_reconstructed_gh_stderr_merge() -> None:
    bad_py = ast.parse('subprocess.run(["gh", "pr", "view", "1"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)')
    assert _calls_gh_with_merged_stderr(bad_py) == [1]
    assert SHELL_GH_MERGED_STDERR.search("gh pr view 1 --json state 2>&1") is not None
