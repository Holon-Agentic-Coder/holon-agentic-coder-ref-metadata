import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_required_checks  # noqa: E402

HAC, COH = check_required_checks.REPOS
BASE_RULES = [{"type": "deletion"}, {"type": "pull_request", "parameters": {}}, {"type": "merge_queue"}]
REQUIRED = {
    "type": "required_status_checks",
    "parameters": {
        "strict_required_status_checks_policy": False,
        "required_status_checks": [{"context": "hygiene (ubuntu-latest)"}, {"context": "macOS gate"}],
    },
}


class FakeApi:
    def __init__(self, rules_by_repo: dict[str, Any]) -> None:
        self.rules_by_repo = rules_by_repo
        self.calls: list[str] = []

    def __call__(self, path: str) -> Any:
        self.calls.append(path)
        repo = "/".join(path.split("/")[1:3])
        rules = self.rules_by_repo[repo]
        if isinstance(rules, Exception):
            raise rules
        return rules


def fake_api(rules_by_repo: dict[str, Any]) -> FakeApi:
    return FakeApi(rules_by_repo)


def test_both_repos_with_required_checks_pass_and_name_the_checks(capsys) -> None:
    api = fake_api({HAC: [*BASE_RULES, REQUIRED], COH: [*BASE_RULES, REQUIRED]})
    assert check_required_checks.main([], api=api) == 0
    out = capsys.readouterr().out
    assert f"REQUIRED CHECKS OK: {HAC} main: hygiene (ubuntu-latest), macOS gate" in out
    assert api.calls == [f"repos/{HAC}/rules/branches/main", f"repos/{COH}/rules/branches/main"]


def test_a_repo_without_the_rule_fails(capsys) -> None:
    api = fake_api({HAC: [*BASE_RULES, REQUIRED], COH: BASE_RULES})
    assert check_required_checks.main([], api=api) == 1
    assert f"REQUIRED CHECKS MISSING: {COH} main has no active required_status_checks rule" in capsys.readouterr().out


def test_a_rule_with_an_empty_check_list_fails() -> None:
    empty = {"type": "required_status_checks", "parameters": {"required_status_checks": []}}
    api = fake_api({HAC: [*BASE_RULES, empty]})
    assert check_required_checks.main(["--repo", HAC], api=api) == 1


def test_contexts_merge_across_rulesets_without_duplicates() -> None:
    other = {
        "type": "required_status_checks",
        "parameters": {"required_status_checks": [{"context": "macOS gate"}, {"context": "build"}]},
    }
    assert check_required_checks.required_contexts([REQUIRED, other]) == [
        "hygiene (ubuntu-latest)",
        "macOS gate",
        "build",
    ]


def test_an_unreadable_ruleset_fails_closed(capsys) -> None:
    api = fake_api({HAC: subprocess.CalledProcessError(1, ["gh"]), COH: [*BASE_RULES, REQUIRED]})
    assert check_required_checks.main([], api=api) == 1
    assert f"REQUIRED CHECKS MISSING: cannot read the main rules of {HAC}" in capsys.readouterr().out


def test_the_post_merge_skill_runs_the_check() -> None:
    skill = (Path(__file__).resolve().parents[1] / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    assert "uv run python .agents/scripts/check_required_checks.py" in skill
