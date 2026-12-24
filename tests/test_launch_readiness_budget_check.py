import json
import subprocess
import time
from pathlib import Path

import launch_readiness_budget_check as budget_check
import launch_readiness_checks
import pytest

BUDGETS = "holon-config/hygiene/module_budgets.json"
STUB_CHECKER = """import argparse, json, sys
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--base")
assert parser.parse_args().base == "none"
root = Path(__file__).resolve().parent.parent
overrides = json.loads((root / "holon-config/hygiene/module_budgets.json").read_text())["overrides"]
failed = False
for key, limit in overrides.items():
    lines = len((root / key).read_text().splitlines())
    if lines > limit:
        print(f"::error::module budget: {key}: {lines} lines exceeds its limit of {limit}")
        failed = True
    elif lines <= 350:
        print(f"::notice::module budget: remove the override of {key} ({limit}): {lines} lines is within the default")
sys.exit(1 if failed else 0)
"""
BASE_REF_CHECKER = """import argparse, json, sys
from pathlib import Path
parser = argparse.ArgumentParser()
parser.add_argument("--base-ref")
parser.add_argument("--verify-base", action="store_true")
args = parser.parse_args()
if args.base_ref is not None or args.verify_base:
    sys.exit(f"ERROR: Failed to compute merge-base with {args.base_ref!r}")
root = Path(__file__).resolve().parent.parent
overrides = json.loads((root / "holon-config/hygiene/module_budgets.json").read_text())["overrides"]
failed = False
for key, limit in overrides.items():
    lines = len((root / key).read_text().splitlines())
    if lines > limit:
        print(f"ERROR: {key}: {lines} > {limit} lines (frozen override exceeded)", file=sys.stderr)
        failed = True
    elif lines <= 350:
        print(f"Stale override notice: {key} is {lines} lines (<= default 350); remove override")
    elif lines < limit:
        print(f"Ratchet notice: {key} shrunk to {lines} lines (< {limit}); lower override to {lines}")
sys.exit(1 if failed else 0)
"""
CHECKERS = pytest.mark.parametrize("checker", [STUB_CHECKER, BASE_REF_CHECKER], ids=["base", "base-ref"])


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _target(root: Path, overrides: dict[str, int], sizes: dict[str, int], checker: str = STUB_CHECKER) -> Path:
    root.mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "scripts" / "check_module_budgets.py").write_text(checker, encoding="utf-8")
    (root / BUDGETS).parent.mkdir(parents=True)
    (root / BUDGETS).write_text(json.dumps({"default_max_lines": 350, "overrides": overrides}), encoding="utf-8")
    for rel, count in sizes.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("\n".join(f"x{i} = {i}" for i in range(count)) + "\n", encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "scripts", "holon-config", *sizes)
    _git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")
    _git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
    return root


def _goal(path: str, goal: str) -> dict[str, object]:
    return {"slug": "s", "scope": [path], "goal": goal}


def _intent(*scope: str) -> dict[str, object]:
    return {"slug": "s", "scope": list(scope)}


def test_unscoped_stale_override_refuses_naming_the_key_and_both_ways_out(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400, "src/b.py": 400}, {"src/a.py": 100, "src/b.py": 100})
    started = time.monotonic()
    refusal = budget_check.live_budget_check_refusal(_goal(BUDGETS, "Remove the override of src/a.py."), repo)
    assert time.monotonic() - started < 5
    assert refusal is not None
    assert refusal.startswith("Refused (live-budget-check)")
    assert "remaining entries not in the intent: src/b.py" in refusal
    assert "src/a.py" not in refusal.split("\n")[0]
    assert "widen the intent" in refusal and "file the prune card first" in refusal
    assert "hac#1699" in refusal


def test_intent_listing_every_flagged_key_passes(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400, "src/b.py": 400}, {"src/a.py": 100, "src/b.py": 100})
    goal = "Remove the stale overrides of src/a.py and src/b.py."
    assert budget_check.live_budget_check_refusal(_goal(BUDGETS, goal), repo) is None


def test_declared_module_budget_change_counts_as_listing(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 100})
    intent = {**_intent(BUDGETS), "module_budget_change": "Maintainer instruction: prune src/a.py"}
    assert budget_check.live_budget_check_refusal(intent, repo) is None


def test_lowered_entry_is_applied_at_measured_lines(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 500}, {"src/a.py": 400})
    assert budget_check.live_budget_check_refusal(_goal(BUDGETS, "Lower src/a.py."), repo) is None


def test_clean_budget_check_passes(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 380})
    assert budget_check.live_budget_check_refusal(_intent(BUDGETS), repo) is None


def test_scoped_module_over_its_limit_on_main_refuses(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 300}, {"src/a.py": 380})
    refusal = budget_check.live_budget_check_refusal(_intent("src/a.py"), repo)
    assert refusal is not None and "src/a.py: 380 lines exceeds its limit of 300" in refusal


def test_unrelated_scope_does_not_run_check(tmp_path: Path, monkeypatch) -> None:
    repo = _target(tmp_path / "t", {"src/b.py": 400}, {"src/b.py": 100, "src/c.py": 10})
    monkeypatch.setattr(budget_check, "_run_check_on_base", lambda _r: (_ for _ in ()).throw(AssertionError("ran")))
    assert budget_check.live_budget_check_refusal(_intent("src/c.py"), repo) is None


def test_no_repo_or_intent_is_skipped(tmp_path: Path) -> None:
    assert budget_check.live_budget_check_refusal(None, tmp_path) is None
    assert budget_check.live_budget_check_refusal(_intent(BUDGETS), None) is None
    assert budget_check.live_budget_check_refusal(_intent(BUDGETS), tmp_path) is None


def test_throwaway_worktree_is_removed(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 100})
    budget_check.live_budget_check_refusal(_intent(BUDGETS), repo)
    listed = subprocess.run(["git", "-C", str(repo), "worktree", "list"], capture_output=True, text=True, check=True)
    assert len(listed.stdout.strip().splitlines()) == 1


def test_hygiene_refusals_include_live_budget_check(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 100})
    lines = launch_readiness_checks.hygiene_refusals(_intent(BUDGETS), repo)
    assert any(line.startswith("Refused (live-budget-check)") for line in lines)


@CHECKERS
def test_each_interface_passes_when_the_base_reports_only_notices(tmp_path: Path, checker: str) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 100}, checker)
    assert budget_check.live_budget_check_refusal(_intent("src/a.py"), repo) is None


@CHECKERS
def test_each_interface_refuses_a_violation_on_the_base(tmp_path: Path, checker: str) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 300}, {"src/a.py": 380}, checker)
    refusal = budget_check.live_budget_check_refusal(_intent("src/a.py"), repo)
    assert refusal is not None and "flags entries" in refusal and "src/a.py: 380" in refusal


@CHECKERS
def test_each_interface_refuses_unlisted_stale_keys(tmp_path: Path, checker: str) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400, "src/b.py": 500}, {"src/a.py": 100, "src/b.py": 100}, checker)
    refusal = budget_check.live_budget_check_refusal(_goal(BUDGETS, "Prune."), repo)
    assert refusal is not None and "remaining entries not in the intent: src/a.py, src/b.py" in refusal


def test_base_ref_ratchet_notice_counts_as_an_unlisted_stale_key(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 500}, {"src/a.py": 450}, BASE_REF_CHECKER)
    refusal = budget_check.live_budget_check_refusal(_goal(BUDGETS, "Prune."), repo)
    assert refusal is not None and "remaining entries not in the intent: src/a.py" in refusal


@pytest.mark.parametrize(
    ("checker", "reason"),
    [
        ("import argparse\nargparse.ArgumentParser().parse_args()\n", "unknown interface"),
        ("raise RuntimeError('boom')\n", "--help exited 1: RuntimeError: boom"),
        (STUB_CHECKER.replace("failed = False", "raise RuntimeError('boom')"), "exited 1: RuntimeError: boom"),
        (STUB_CHECKER.replace("failed = False", "sys.exit(2)"), "the script exited 2"),
    ],
    ids=["unknown-interface", "help-fails", "crash", "usage-error"],
)
def test_check_that_cannot_run_is_not_a_budget_violation(tmp_path: Path, checker: str, reason: str) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 400}, checker)
    refusal = budget_check.live_budget_check_refusal(_intent("src/a.py"), repo)
    assert refusal is not None and "check could not run" in refusal and reason in refusal
    assert "flags entries" not in refusal


def test_missing_script_on_base_is_reported_not_passed(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 400})
    _git(repo, "rm", "-q", "scripts/check_module_budgets.py")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "drop")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    refusal = budget_check.live_budget_check_refusal(_intent("src/a.py"), repo)
    assert refusal is not None and "check could not run" in refusal and "is not on origin/main" in refusal


APPS = Path(__file__).resolve().parent.parent / "apps"


@pytest.mark.parametrize("name", ["holon-agentic-coder", "holon-coherence"])
def test_real_target_script_interface_is_accepted(name: str) -> None:
    target = APPS / name / "main"
    if not (target / ".git").exists():
        pytest.skip("target checkout not present")
    code, output = budget_check._run_check_on_base(target)
    assert code in (0, 1) and "merge-base" not in output
    assert isinstance(budget_check._remaining_stale_keys(output), list)
