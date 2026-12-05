import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import combined_check  # noqa: E402

NOT_BOTH = {"unit": "! { test -e moved.py && test -e allowance.py; }"}


def _git(cwd, *arguments):
    return subprocess.run(
        ["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True, env=combined_check.MERGE_IDENTITY
    ).stdout.strip()


def _commit_file(clone, branch, name, text="x\n"):
    _git(clone, "checkout", "-q", "-B", branch, "origin/main")
    (clone / name).write_text(text)
    _git(clone, "add", name)
    _git(clone, "commit", "-q", "-m", f"add {name}")
    _git(clone, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    return combined_check.Candidate(len(branch), branch, _git(clone, "rev-parse", "HEAD"))


@pytest.fixture
def target(tmp_path):
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    _git(tmp_path, "clone", "-q", str(origin), str(seed))
    (seed / "README").write_text("seed\n")
    _git(seed, "add", "README")
    _git(seed, "commit", "-q", "-m", "seed")
    _git(seed, "push", "-q", "origin", "HEAD:refs/heads/main")
    checkout = tmp_path / "checkout"
    _git(tmp_path, "clone", "-q", str(origin), str(checkout))
    return seed, checkout


def test_two_prs_green_alone_but_red_together_name_the_second_as_breaking(target):
    seed, checkout = target
    moved = _commit_file(seed, "pr-move", "moved.py")
    allowance = _commit_file(seed, "pr-allowance-x", "allowance.py")
    assert combined_check.run(checkout, [moved], NOT_BOTH).green
    assert combined_check.run(checkout, [allowance], NOT_BOTH).green
    result = combined_check.run(checkout, [moved, allowance], NOT_BOTH)
    assert not result.green
    assert result.breaking_pr == allowance.number
    assert result.merged == (moved.number, allowance.number)


def test_a_red_main_is_reported_as_the_base_not_a_pr(target):
    seed, checkout = target
    candidate = _commit_file(seed, "pr-ok", "ok.py")
    result = combined_check.run(checkout, [candidate], {"unit": "test -e never-there"})
    assert not result.green
    assert result.base_red
    assert result.breaking_pr is None


def test_a_conflicting_pair_names_the_pr_that_does_not_merge(target):
    seed, checkout = target
    first = _commit_file(seed, "pr-one", "same.py", "one\n")
    second = _commit_file(seed, "pr-two-x", "same.py", "two\n")
    result = combined_check.run(checkout, [first, second], {"unit": "true"})
    assert not result.green
    assert result.breaking_pr == second.number


def test_a_head_that_moved_since_readiness_fails_closed(target):
    seed, checkout = target
    candidate = _commit_file(seed, "pr-moving", "a.py")
    stale = combined_check.Candidate(candidate.number, candidate.head_ref, "0" * 40)
    with pytest.raises(combined_check.CombinedCheckError, match="head moved"):
        combined_check.run(checkout, [stale], {"unit": "true"})


def test_the_scratch_worktree_is_removed_afterwards(target):
    seed, checkout = target
    candidate = _commit_file(seed, "pr-clean", "c.py")
    combined_check.run(checkout, [candidate], {"unit": "true"})
    assert len(_git(checkout, "worktree", "list").splitlines()) == 1


def test_first_red_prefix_bisects_to_the_first_breaking_index():
    probes = []

    def green_below_five(count):
        probes.append(count)
        return count < 5

    assert combined_check.first_red_prefix(9, green_below_five) == 5
    assert len(probes) <= 5


def test_an_unknown_target_or_suite_fails_closed():
    with pytest.raises(combined_check.CombinedCheckError):
        combined_check.suite_commands("owner/unknown-repo")
    with pytest.raises(combined_check.CombinedCheckError):
        combined_check.suite_commands("owner/holon-coherence", ["nope"])
    assert set(combined_check.suite_commands("owner/holon-agentic-coder")) == {"unit", "integration"}
