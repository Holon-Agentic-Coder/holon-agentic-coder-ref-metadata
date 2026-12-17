import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path

import combined_check
import pytest

NOT_BOTH = {"unit": "! { test -e moved.py && test -e allowance.py; }"}


def _git(cwd: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True, env=combined_check.MERGE_IDENTITY
    ).stdout.strip()


def _commit_file(clone: Path, branch: str, name: str, text: str = "x\n") -> combined_check.Candidate:
    _git(clone, "checkout", "-q", "-B", branch, "origin/main")
    (clone / name).write_text(text)
    _git(clone, "add", name)
    _git(clone, "commit", "-q", "-m", f"add {name}")
    _git(clone, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    return combined_check.Candidate(len(branch), branch, _git(clone, "rev-parse", "HEAD"))


@pytest.fixture
def target(tmp_path: Path) -> tuple[Path, Path]:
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


def test_two_prs_green_alone_but_red_together_name_the_second_as_breaking(target) -> None:
    seed, checkout = target
    moved = _commit_file(seed, "pr-move", "moved.py")
    allowance = _commit_file(seed, "pr-allowance-x", "allowance.py")
    assert combined_check.run(checkout, [moved], NOT_BOTH).green
    assert combined_check.run(checkout, [allowance], NOT_BOTH).green
    result = combined_check.run(checkout, [moved, allowance], NOT_BOTH)
    assert not result.green
    assert result.breaking_pr == allowance.number
    assert result.merged == (moved.number, allowance.number)


def test_a_red_main_is_reported_as_the_base_not_a_pr(target) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-ok", "ok.py")
    result = combined_check.run(checkout, [candidate], {"unit": "test -e never-there"})
    assert not result.green
    assert result.base_red
    assert result.breaking_pr is None


def test_a_conflicting_pair_names_the_pr_that_does_not_merge(target) -> None:
    seed, checkout = target
    first = _commit_file(seed, "pr-one", "same.py", "one\n")
    second = _commit_file(seed, "pr-two-x", "same.py", "two\n")
    result = combined_check.run(checkout, [first, second], {"unit": "true"})
    assert not result.green
    assert result.breaking_pr == second.number


def test_a_head_that_moved_since_readiness_fails_closed(target) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-moving", "a.py")
    stale = combined_check.Candidate(candidate.number, candidate.head_ref, "0" * 40)
    with pytest.raises(combined_check.CombinedCheckError, match="head moved"):
        combined_check.run(checkout, [stale], {"unit": "true"})


def test_the_scratch_worktree_is_removed_afterwards(target) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-clean", "c.py")
    combined_check.run(checkout, [candidate], {"unit": "true"})
    assert len(_git(checkout, "worktree", "list").splitlines()) == 1


def test_first_red_prefix_bisects_to_the_first_breaking_index() -> None:
    probes = []

    def green_below_five(count: int) -> bool:
        probes.append(count)
        return count < 5

    assert combined_check.first_red_prefix(9, green_below_five) == 5
    assert len(probes) <= 5


def test_an_unknown_target_or_suite_fails_closed() -> None:
    with pytest.raises(combined_check.CombinedCheckError):
        combined_check.suite_commands("owner/unknown-repo")
    with pytest.raises(combined_check.CombinedCheckError):
        combined_check.suite_commands("owner/holon-coherence", ["nope"])
    assert set(combined_check.suite_commands("owner/holon-agentic-coder")) == {"unit", "integration"}


FLAKY_NODE = "apps/sandbox-executor/tests/test_review_workspace_integration.py::test_container_works_in_place"
TEARDOWN_RACE_OUTPUT = f"""============================= test session starts ==============================
collected 412 items
..........F.......
=================================== FAILURES ===================================
    def __exit__(self, exc, value, tb):
        self.cleanup()
  File "/usr/lib/python3.12/shutil.py", line 725, in rmtree
E   PermissionError: [Errno 13] Permission denied: '/tmp/x/repo/.git/worktrees'
=========================== short test summary info ============================
FAILED {FLAKY_NODE} - PermissionError: [Errno 13] Permission denied: '/tmp/x/repo/.git/worktrees'
======================== 1 failed, 411 passed in 92.10s ========================
"""


def _fake_suite(tmp_path, output, name="suite-output.txt") -> str:
    recorded = tmp_path / name
    recorded.write_text(output)
    return f"cat {shlex.quote(str(recorded))}; exit 1"


def test_a_test_that_passes_on_rerun_is_flaky_not_red(target, tmp_path) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-flaky", "f.py")
    reruns = []

    def rerun_passes(node_ids) -> str:
        reruns.append(list(node_ids))
        return "true"

    commands = {"integration": _fake_suite(tmp_path, TEARDOWN_RACE_OUTPUT)}
    result = combined_check.run(checkout, [candidate], commands, rerun_passes)
    assert result.green
    assert result.flaky == (FLAKY_NODE,)
    assert reruns == [[FLAKY_NODE]]


def test_a_test_that_fails_again_on_rerun_stays_red_and_keeps_the_summary_and_error_lines(target, tmp_path) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-red", "r.py")
    rerun_output = _fake_suite(tmp_path, TEARDOWN_RACE_OUTPUT, "rerun-output.txt")
    commands = {"integration": _fake_suite(tmp_path, TEARDOWN_RACE_OUTPUT)}
    result = combined_check.run(checkout, [candidate], commands, lambda node_ids: rerun_output)
    assert not result.green
    assert result.base_red
    assert result.flaky == ()
    assert "failed again on rerun" in result.output_tail
    assert f"FAILED {FLAKY_NODE}" in result.output_tail
    assert "E   PermissionError" in result.output_tail
    assert "shutil.py" not in result.output_tail


def test_a_failure_without_test_node_ids_is_red_without_a_rerun(target, tmp_path) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-collect", "k.py")
    collection_error = "=== short test summary info ===\nERROR tests/test_broken.py\n"
    reruns: list[Sequence[str]] = []

    def record_rerun(node_ids: Sequence[str]) -> str:
        reruns.append(node_ids)
        return "true"

    commands = {"unit": _fake_suite(tmp_path, collection_error)}
    result = combined_check.run(checkout, [candidate], commands, record_rerun)
    assert not result.green
    assert reruns == []


def test_failure_summary_falls_back_to_the_tail_without_a_pytest_summary() -> None:
    lines = [f"line {number}" for number in range(100)]
    assert combined_check.failure_summary("\n".join(lines)).splitlines() == lines[-combined_check.OUTPUT_TAIL_LINES :]


def _base_red(output_tail: str) -> combined_check.CombinedResult:
    return combined_check.CombinedResult(
        False, "d2c8d6a5" + "0" * 32, (600,), "origin/main itself is red", base_red=True, output_tail=output_tail
    )


def test_a_red_base_with_green_main_ci_and_an_infra_failure_is_local_only() -> None:
    asked = []

    def ci_green(repo: str, sha: str) -> str | None:
        asked.append((repo, sha))
        return combined_check.main_ci_check.GREEN

    red = _base_red(combined_check.failure_summary(TEARDOWN_RACE_OUTPUT))
    result = combined_check.cross_check_base_red(red, "owner/holon-agentic-coder", ci_green)
    assert result.local_only
    assert not result.base_red
    assert result.reason.startswith("local-only failure: push-to-main CI on `d2c8d6a5` is green")
    assert asked == [("owner/holon-agentic-coder", red.base_sha)]


def test_a_red_base_stays_red_when_main_ci_is_not_green_or_the_failure_is_an_assertion() -> None:
    infra = _base_red(combined_check.failure_summary(TEARDOWN_RACE_OUTPUT))
    for state in (combined_check.main_ci_check.RED, combined_check.main_ci_check.PENDING, None):

        def ci_state(repo: str, sha: str, s: str | None = state) -> str | None:
            return s

        assert combined_check.cross_check_base_red(infra, "o/r", ci_state) == infra
    assertion = _base_red("E   assert 1 == 2\nFAILED tests/test_a.py::test_b - assert 1 == 2")
    assert combined_check.cross_check_base_red(assertion, "o/r", lambda repo, sha: pytest.fail("CI asked")) == assertion


def test_prune_stale_worktrees_removes_missing_and_expired_combined_check_worktrees_only(target, tmp_path) -> None:
    _seed, checkout = target
    head = _git(checkout, "rev-parse", "HEAD")
    now = 1_700_000_000.0

    missing_scratch = tmp_path / "combined-check-missing"
    missing_tree = missing_scratch / "tree"
    _git(checkout, "worktree", "add", "--quiet", "--detach", str(missing_tree), head)
    shutil.rmtree(missing_scratch)

    old_scratch = tmp_path / "combined-check-old"
    old_tree = old_scratch / "tree"
    _git(checkout, "worktree", "add", "--quiet", "--detach", str(old_tree), head)
    os.utime(old_scratch, (now - 120, now - 120))

    fresh_scratch = tmp_path / "combined-check-fresh"
    fresh_tree = fresh_scratch / "tree"
    _git(checkout, "worktree", "add", "--quiet", "--detach", str(fresh_tree), head)
    os.utime(fresh_scratch, (now - 10, now - 10))

    unrelated = tmp_path / "flow-unrelated"
    _git(checkout, "worktree", "add", "--quiet", "--detach", str(unrelated), head)

    pruned = combined_check.prune_stale_worktrees(checkout, max_age_seconds=60, now=now)
    assert set(pruned) == {missing_tree, old_tree}
    assert not old_scratch.exists()
    assert fresh_tree.exists()
    assert unrelated.exists()
    listed = _git(checkout, "worktree", "list")
    assert str(missing_tree) not in listed
    assert str(old_tree) not in listed
    assert str(fresh_tree) in listed
    assert str(unrelated) in listed

    _git(checkout, "worktree", "remove", "--force", str(fresh_tree))
    _git(checkout, "worktree", "remove", "--force", str(unrelated))


def test_signal_termination_cleans_up_combined_check_worktree(target, tmp_path) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-sig", "sig.py")
    temp_root = tmp_path / "worktrees"
    temp_root.mkdir()
    started = tmp_path / "started"
    suite_cmd = f"touch {shlex.quote(str(started))}; sleep 30"
    script = (
        "import combined_check; "
        f"from pathlib import Path; "
        f"c = combined_check.Candidate({candidate.number}, {candidate.head_ref!r}, {candidate.head_sha!r}); "
        f"combined_check.run(Path({str(checkout)!r}), [c], {{'unit': {suite_cmd!r}}})"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", script],
        env={**os.environ, "TMPDIR": str(temp_root)},
    )
    deadline = time.monotonic() + 15
    while not started.exists():
        assert proc.poll() is None
        assert time.monotonic() < deadline
        time.sleep(0.05)

    proc.send_signal(signal.SIGTERM)
    returncode = proc.wait(timeout=15)
    assert returncode == 128 + signal.SIGTERM
    assert len(_git(checkout, "worktree", "list").splitlines()) == 1
    assert list(temp_root.glob("combined-check-*")) == []


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("Error: UNABLE_TO_VERIFY_LEAF_SIGNATURE while fetching", "UNABLE_TO_VERIFY_LEAF_SIGNATURE"),
        ("FetchError: request failed, reason: getaddrinfo ENOTFOUND registry.npmjs.org", "ENOTFOUND"),
        ("npm ERR! 503 Service Unavailable - GET https://registry.npmjs.org/prettier", "npm registry"),
        ("docker.errors.DockerException: Cannot connect to the Docker daemon at unix:///var/run/docker.sock", "Docker"),
        ("git add -A / --all / . is forbidden: stage explicit paths only", "git guard"),
        ("AssertionError: assert 1 == 2", None),
    ],
)
def test_0864_classify_environment_failure(output: str, expected: str | None) -> None:
    label = combined_check.classify_environment_failure(output)
    if expected is None:
        assert label is None
    else:
        assert label is not None and expected.lower() in label.lower()


def test_0864_environment_failure_stops_without_bisecting_and_preserves_failing_ids(target, tmp_path) -> None:
    seed, checkout = target
    first = _commit_file(seed, "pr-env-one", "one.py")
    second = _commit_file(seed, "pr-env-two", "two.py")
    env_output = (
        "=== short test summary info ===\n"
        "E   RuntimeError: UNABLE_TO_VERIFY_LEAF_SIGNATURE from prettier\n"
        f"FAILED {FLAKY_NODE} - RuntimeError: UNABLE_TO_VERIFY_LEAF_SIGNATURE\n"
    )
    suite_cmd = _fake_suite(tmp_path, env_output, "env-out.txt")
    rerun_cmd = _fake_suite(tmp_path, env_output, "env-rerun.txt")
    runs: list[str] = []

    def tracking_rerun(node_ids: Sequence[str]) -> str:
        runs.append(",".join(node_ids))
        return rerun_cmd

    result = combined_check.run(checkout, [first, second], {"unit": suite_cmd}, tracking_rerun)
    assert not result.green
    assert result.environment_cause is not None
    assert "UNABLE_TO_VERIFY_LEAF_SIGNATURE" in result.environment_cause
    assert result.failed_tests == (FLAKY_NODE,)
    assert "UNABLE_TO_VERIFY_LEAF_SIGNATURE" in result.first_error
    assert result.breaking_pr is None
    assert not result.base_red
    assert runs == [FLAKY_NODE]


def test_0864_superseded_mid_run_aborts_before_running_suites(target, tmp_path) -> None:
    seed, checkout = target
    candidate = _commit_file(seed, "pr-sup", "sup.py")
    ran = tmp_path / "suite-ran"
    result = combined_check.run(
        checkout,
        [candidate],
        {"unit": f"touch {shlex.quote(str(ran))}"},
        is_superseded=lambda: "batch superseded: #6 merged at 2026-12-09T05:08:58Z",
    )
    assert not result.green
    assert result.superseded
    assert "batch superseded" in result.reason
    assert not ran.exists()


def test_0864_throwaway_branch_ci_pushes_polls_and_deletes_branch(target) -> None:
    seed, checkout = target
    first = _commit_file(seed, "pr-ci-1", "a.py")
    second = _commit_file(seed, "pr-ci-2", "b.py")
    _git(checkout, "fetch", "origin", first.head_ref, second.head_ref)
    combined_check.merge_prefix(checkout, _git(checkout, "rev-parse", "origin/main"), [first, second])
    head_sha = _git(checkout, "rev-parse", "HEAD")

    polls = {"count": 0}

    def fake_api(path: str) -> dict[str, object]:
        assert path.startswith("repos/owner/repo/commits/")
        polls["count"] += 1
        if polls["count"] == 1:
            return {"check_runs": [{"id": 1, "name": "unit", "status": "in_progress", "conclusion": None}]}
        return {"check_runs": [{"id": 1, "name": "unit", "status": "completed", "conclusion": "success"}]}

    verdict = combined_check.combined_check_ci.run_throwaway_branch_ci(
        checkout,
        "owner/repo",
        (first.number, second.number),
        head_sha,
        api=fake_api,
        poll_seconds=0.0,
        sleep=lambda _: None,
    )
    assert verdict == ("green", (), f"batch/{first.number}-{second.number}")
    assert polls["count"] == 2
    refs = _git(seed, "ls-remote", "origin", "refs/heads/batch/*")
    assert refs == ""


def test_0864_affected_suite_commands_limits_unit_and_skips_unrelated_integration(tmp_path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "src").mkdir()
    (repo / "tests").mkdir()
    (repo / "src" / "alpha.py").write_text("x = 1\n")
    (repo / "src" / "beta.py").write_text("y = 1\n")
    (repo / "tests" / "test_alpha.py").write_text("import alpha\n")
    (repo / "tests" / "test_beta.py").write_text("import beta\n")
    (repo / "tests" / "test_integration_beta.py").write_text("@pytest.mark.integration_test\nimport beta\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    base_sha = _git(repo, "rev-parse", "HEAD")

    (repo / "src" / "alpha.py").write_text("x = 2\n")
    _git(repo, "add", "src/alpha.py")
    _git(repo, "commit", "-q", "-m", "change alpha")

    commands = combined_check.suite_commands("owner/holon-agentic-coder")
    scoped = combined_check.combined_check_ci.affected_suite_commands(repo, base_sha, commands)
    assert set(scoped) == {"unit"}
    assert "tests/test_alpha.py" in scoped["unit"]
    assert "tests/test_beta.py" not in scoped["unit"]


def test_suites_run_without_the_git_guard_path_or_bypass_variable(tmp_path, monkeypatch) -> None:
    guard_bin = tmp_path / "repo" / ".agents" / "bin"
    guard_bin.mkdir(parents=True)
    monkeypatch.setenv("PATH", os.pathsep.join([str(guard_bin), os.environ["PATH"]]))
    monkeypatch.setenv("HOLON_GIT_GUARD_BYPASS", "1")
    done = combined_check.shell(tmp_path, 'printf "%s\\n%s" "$PATH" "${HOLON_GIT_GUARD_BYPASS-unset}"')
    path_value, bypass = done.stdout.split("\n")
    assert str(guard_bin) not in path_value.split(os.pathsep)
    assert bypass == "unset"
    assert str(guard_bin) not in combined_check.merge_env()["PATH"].split(os.pathsep)
    assert "HOLON_GIT_GUARD_BYPASS" not in combined_check.merge_env()


def test_git_add_all_succeeds_in_run_suites_while_the_launching_path_carries_the_guard(tmp_path, monkeypatch) -> None:
    guard_bin = tmp_path / "repo" / ".agents" / "bin"
    guard_bin.mkdir(parents=True)
    refusal = "#!/bin/sh\necho 'git add -A / --all / . is forbidden' >&2\nexit 1\n"
    shim = guard_bin / "git"
    shim.write_text(refusal)
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(guard_bin), os.environ["PATH"]]))
    work = tmp_path / "work"
    work.mkdir()
    command = "git init -q . && touch a.txt && git add -A && git status --short | grep -q a.txt"
    outcome = combined_check.run_suites(work, {"unit": command})
    assert outcome.green, outcome.detail
