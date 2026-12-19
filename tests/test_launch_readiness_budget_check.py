import json
import subprocess
import time
from pathlib import Path

import launch_readiness_budget_check as budget_check
import launch_readiness_checks

BUDGETS = "holon-config/hygiene/module_budgets.json"
STUB_CHECKER = """import json, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
overrides = json.loads((root / "holon-config/hygiene/module_budgets.json").read_text())["overrides"]
stale = [k for k in overrides if len((root / k).read_text().splitlines()) <= 350]
for key in stale:
    print(f"::error::module budget: stale override {key}")
sys.exit(1 if stale else 0)
"""


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _target(root: Path, overrides: dict[str, int], sizes: dict[str, int]) -> Path:
    root.mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "scripts" / "check_module_budgets.py").write_text(STUB_CHECKER, encoding="utf-8")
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


def _intent(*scope: str) -> dict[str, object]:
    return {"slug": "s", "scope": list(scope)}


def test_unscoped_stale_override_refuses_with_checker_output_and_both_ways_out(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400, "src/b.py": 400}, {"src/a.py": 100, "src/b.py": 100})
    started = time.monotonic()
    refusal = budget_check.live_budget_check_refusal(_intent(BUDGETS), repo)
    assert time.monotonic() - started < 5
    assert refusal is not None
    assert refusal.startswith("Refused (live-budget-check)")
    assert "stale override src/a.py" in refusal and "stale override src/b.py" in refusal
    assert "widen the intent" in refusal and "file the prune card first" in refusal
    assert "hac#1699" in refusal


def test_clean_budget_check_passes(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400}, {"src/a.py": 380})
    assert budget_check.live_budget_check_refusal(_intent(BUDGETS), repo) is None


def test_scoped_module_with_override_triggers_check(tmp_path: Path) -> None:
    repo = _target(tmp_path / "t", {"src/a.py": 400, "src/b.py": 400}, {"src/a.py": 380, "src/b.py": 100})
    refusal = budget_check.live_budget_check_refusal(_intent("src/a.py"), repo)
    assert refusal is not None and "src/a.py" in refusal and "stale override src/b.py" in refusal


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
