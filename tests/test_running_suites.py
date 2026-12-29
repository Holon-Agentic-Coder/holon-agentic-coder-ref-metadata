from pathlib import Path

import running_suites
import slot_guard


def target(tmp_path: Path) -> str:
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "holon-agentic-coder"\n')
    return str(tmp_path)


def test_only_a_pytest_without_file_names_in_a_target_checkout_is_named(tmp_path: Path) -> None:
    folder = target(tmp_path)
    table = "\n".join(
        [
            "10 1 uv run task test",
            "11 10 /x/.venv/bin/python /x/.venv/bin/pytest -n auto --dist worksteal -m not integration_test",
            "12 1 /x/.venv/bin/python /x/.venv/bin/pytest tests/test_a.py",
            "13 1 python -c import execnet",
            "14 1 /x/.venv/bin/pytest",
            "15 1 /x/.venv/bin/python -m pytest",
        ]
    )
    found = running_suites.running_suites(table, lambda pid: "/" if pid == "15" else folder)
    assert [suite.pid for suite in found] == ["11", "14"]
    assert found[0].owner == "pid 10 (uv run task test)" and found[0].folder == folder


def test_the_slot_guard_lists_a_whole_run_under_its_own_heading() -> None:
    suite = slot_guard.Finding("suite 11", "pid 11 in /x: pytest without a named test file")
    card = slot_guard.Finding("hac#1", "hac#1: In progress, no flow found")
    assert slot_guard.render([suite, card]).splitlines() == [
        "WHOLE TEST RUNS ON THIS HOST:",
        "- pid 11 in /x: pytest without a named test file",
        "NOBODY WORKS ON IT:",
        "- hac#1: In progress, no flow found",
    ]
