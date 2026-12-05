import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import main_ci_check  # noqa: E402

REPO = "Holon-Agentic-Coder/holon-coherence"
BASE, SHA_111, SHA_115, SHA_116 = "b" * 40, "1" * 40, "5" * 40, "6" * 40
RED_UNIT = [{"name": "unit (ubuntu-latest)", "status": "completed", "conclusion": "failure"}]
GREEN_UNIT = [{"name": "unit (ubuntu-latest)", "status": "completed", "conclusion": "success"}]
PENDING_UNIT = [{"name": "unit (ubuntu-latest)", "status": "in_progress", "conclusion": None}]


def fake_api(runs_by_sha):
    pulls = {
        111: (SHA_111, "2026-12-05T09:53:00Z"),
        115: (SHA_115, "2026-12-05T09:56:00Z"),
        116: (SHA_116, "2026-12-05T10:00:00Z"),
    }
    calls = []

    def api(path):
        calls.append(path)
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            sha, merged_at = pulls[int(parts[4])]
            return {"merge_commit_sha": sha, "merged_at": merged_at}
        if parts[-1] == "check-runs":
            return {"check_runs": runs_by_sha[parts[4]]}
        return {"parents": [{"sha": BASE}]}

    api.calls = calls
    return api


@pytest.fixture
def harness(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".beans").mkdir()
    (tmp_path / ".beans" / "holon-agentic-coder-ref-metadata-0727--x.md").write_text("---\nstatus: todo\n---\n")
    return tmp_path


def _run(api, harness, prs=(116, 111, 115), **kwargs):
    argv = ["--repo", REPO, *[arg for pr in prs for arg in ("--pr", str(pr))]]
    return main_ci_check.main(argv, api=api, repo_root=harness, sleep=lambda s: None, **kwargs)


def test_a_red_merged_head_bisects_to_the_first_red_pr_and_logs_one_critical_bean(harness, capsys):
    api = fake_api({BASE: GREEN_UNIT, SHA_111: GREEN_UNIT, SHA_115: RED_UNIT, SHA_116: RED_UNIT})
    assert _run(api, harness) == 1
    out = capsys.readouterr().out
    assert "first red at PR #115" in out
    assert "HOLD LAUNCHES: Holon-Agentic-Coder/holon-coherence" in out
    beans = sorted((harness / ".beans").glob("*-0728--*.md"))
    assert len(beans) == 1
    text = beans[0].read_text()
    assert "priority: critical" in text
    assert "type: bug" in text
    assert f"Breaking commit: {SHA_115}" in text
    assert "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/115" in text
    assert _run(api, harness) == 1
    assert len(list((harness / ".beans").glob("*.md"))) == 2


def test_a_green_merged_head_logs_nothing_and_checks_only_the_last_merge(harness, capsys):
    api = fake_api({SHA_116: GREEN_UNIT})
    assert _run(api, harness) == 0
    assert capsys.readouterr().out.startswith("MAIN GREEN")
    assert [path for path in api.calls if "check-runs" in path] == [
        f"repos/{REPO}/commits/{SHA_116}/check-runs?per_page=100"
    ]
    assert len(list((harness / ".beans").glob("*.md"))) == 1


def test_a_head_still_pending_at_the_deadline_is_not_reported_green(harness, capsys):
    ticks = iter(range(0, 10_000, 600))
    api = fake_api({SHA_116: PENDING_UNIT})
    assert _run(api, harness, clock=lambda: next(ticks)) == 2
    assert "not confirmed" in capsys.readouterr().out


def test_a_base_already_red_is_not_blamed_on_the_sweep(harness, capsys):
    api = fake_api({BASE: RED_UNIT, SHA_111: RED_UNIT, SHA_115: RED_UNIT, SHA_116: RED_UNIT})
    assert _run(api, harness) == 1
    assert "origin/main was already red" in capsys.readouterr().out


def test_classify_treats_any_failing_run_as_red_even_while_others_run():
    assert main_ci_check.classify(RED_UNIT + PENDING_UNIT) == ("red", ("unit (ubuntu-latest)",))
    assert main_ci_check.classify([]) == ("pending", ())
    assert main_ci_check.classify(GREEN_UNIT) == ("green", ())


def test_an_unmerged_pr_is_refused(harness):
    def api(path):
        return {"merge_commit_sha": None, "merged_at": None}

    with pytest.raises(SystemExit, match="not merged"):
        main_ci_check.main(["--repo", REPO, "--pr", "9"], api=api, repo_root=harness)


def test_the_post_merge_skill_runs_the_check():
    skill = (Path(__file__).resolve().parents[1] / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    assert "uv run python .agents/scripts/main_ci_check.py" in skill
    assert json.dumps("HOLD LAUNCHES")[1:-1] in skill
