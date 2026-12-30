import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text(encoding="utf-8")
COMMANDS = [line for block in re.findall(r"```bash\n(.*?)```", SKILL, re.DOTALL) for line in block.splitlines()]
MOVING = [line for line in COMMANDS if "sync_main.py" in line or "/install_" in line]


def test_the_fast_forward_and_the_installation_come_after_the_ci_check() -> None:
    ci = next(index for index, line in enumerate(COMMANDS) if "main_ci_check.py" in line)
    assert MOVING and all(COMMANDS.index(line) > ci for line in MOVING)


@pytest.mark.parametrize("line", MOVING)
def test_the_installer_only_starts_after_a_fast_forward_that_no_flow_postponed(line: str) -> None:
    sync, installer = line.split(" && ")
    assert sync.startswith("uv run python .agents/scripts/sync_main.py apps/")
    assert "/install_" in installer and installer.endswith(" --no-sync")


@pytest.mark.parametrize("option", ["--holon-only", "--all", "install_coherence.py"])
def test_every_kind_of_batch_has_its_line(option: str) -> None:
    assert sum(option in line for line in MOVING) == 1


def test_no_command_moves_a_main_worktree_past_the_check() -> None:
    assert not [line for line in COMMANDS if re.search(r"\bgit (-C \S+ )?(pull|merge)\b", line)]


def test_a_postponed_batch_is_not_reported_done() -> None:
    step = SKILL[SKILL.index("### Step 2: ") : SKILL.index("### Step 2b: ")]
    assert "Exit 4, `POSTPONED`" in step and "do not report the queue entry with `--done`" in step
