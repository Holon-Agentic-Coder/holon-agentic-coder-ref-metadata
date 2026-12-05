import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for path in (SCRIPTS, FLOW_SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import launch_readiness  # noqa: E402
import run_holon_flow  # noqa: E402

REPO = "owner/target"
PLAN_MARKDOWN = """# Plan

## Touch Set

- `src/pkg/core.py`
- **src/pkg/cli.py** gains a flag
- tests/test_core.py: pins the flag
- The executor keeps every other file untouched.

```
- src/pkg/fenced.py
```

## Step 1

- `src/pkg/later.py`
"""

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
if data.get("fail"):
    sys.stderr.write("gh: HTTP 502\\n")
    sys.exit(1)
args = sys.argv[1:]
if args[:2] == ["pr", "list"]:
    print(json.dumps(data["prs"]))
elif args[:2] == ["pr", "diff"]:
    print("\\n".join(data["files"][args[2]]))
else:
    sys.exit(3)
"""


@pytest.fixture
def fake_gh(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    data_file = tmp_path / "gh-data.json"
    monkeypatch.setenv("PATH", f"{bin_dir}:{subprocess.os.environ['PATH']}")
    monkeypatch.setenv("FAKE_GH_DATA", str(data_file))

    def serve(prs=(), files=None, fail=False):
        data_file.write_text(json.dumps({"prs": list(prs), "files": files or {}, "fail": fail}))

    serve()
    return serve


@pytest.fixture(autouse=True)
def isolated_git(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key, value in {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }.items():
        monkeypatch.setenv(key, value)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def commit_file(repo, path, text):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"add {path}")


def make_repo(path):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "remote", "add", "origin", f"https://github.com/{REPO}.git")
    commit_file(path, "README.md", "base\n")
    git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return path


def open_pr(number, head, state="OPEN"):
    return {"number": number, "headRefName": head, "state": state}


def test_touch_set_keeps_path_bullets_and_skips_prose_fences_and_later_sections():
    assert launch_readiness.parse_touch_set(PLAN_MARKDOWN) == {
        "src/pkg/core.py",
        "src/pkg/cli.py",
        "tests/test_core.py",
    }


def test_intent_scope_drops_the_new_marker_and_generated_ledger_files():
    intent = {"scope": ["src/a.py (new)", "plans/x.md", "holon-knowledge/ledger/intents.jsonl", "`src/b.py`"]}
    assert launch_readiness.intent_files(intent) == {"src/a.py", "src/b.py"}


def test_an_open_pr_holding_a_file_is_named_and_exits_one(tmp_path, fake_gh, capsys):
    fake_gh(
        prs=[open_pr(135, "I-1-other/P-2-X/E-3-X/_"), open_pr(90, "old", state="MERGED")],
        files={"135": ["src/pkg/core.py", "executions/E-3.md", "holon-knowledge/ledger/plans.jsonl"]},
    )
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    code = launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py", "executions/E-3.md", "README.md"])
    out = capsys.readouterr().out
    assert code == 1
    assert "src/pkg/core.py: PR #135" in out
    assert "executions/E-3.md" not in out and "README.md" not in out


def test_no_overlap_exits_zero(tmp_path, fake_gh, capsys):
    fake_gh(prs=[open_pr(7, "feature")], files={"7": ["src/other.py"]})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py"]) == 0
    assert "No overlap" in capsys.readouterr().out


def test_a_gh_failure_fails_closed_with_exit_two(tmp_path, fake_gh, capsys):
    fake_gh(fail=True)
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py"]) == 2
    assert "failing closed" in capsys.readouterr().err


def test_a_local_flow_plan_touch_set_overlap_names_the_slug_and_exclude_slug_skips_it(tmp_path, fake_gh, capsys):
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-busy-flow")
    git(flow, "checkout", "-q", "-b", "I-100-busy-flow/P-200-CLA/_")
    commit_file(flow, "plans/I-100-busy-flow/P-200-CLA.md", PLAN_MARKDOWN)
    git(flow, "checkout", "-q", "main")
    code = launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/cli.py"])
    assert code == 1
    assert "src/pkg/cli.py: flow busy-flow (plan touch set)" in capsys.readouterr().out
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/cli.py", "--exclude-slug", "busy-flow"]) == 0


def test_a_local_flow_without_a_plan_branch_is_read_from_its_diff(tmp_path, fake_gh, capsys):
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-early")
    commit_file(flow, "src/pkg/core.py", "changed\n")
    (flow / "src" / "pkg" / "dirty.py").write_text("untracked")
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/core.py"]) == 1
    assert "flow early (diff vs origin/main)" in capsys.readouterr().out


def test_a_finished_flow_whose_pr_merged_holds_nothing(tmp_path, fake_gh):
    fake_gh(prs=[open_pr(40, "I-1-done-flow/P-2-X/E-3-X/_", state="MERGED")])
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-done-flow")
    commit_file(flow, "src/pkg/core.py", "changed\n")
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/core.py"]) == 0


def test_an_intent_scope_is_checked_and_its_own_slug_and_pr_are_skipped(tmp_path, fake_gh, capsys):
    fake_gh(
        prs=[open_pr(11, "I-1-mine/P-2-X/E-3-X/_"), open_pr(12, "I-4-theirs/P-5-X/E-6-X/_")],
        files={"11": ["src/pkg/core.py"], "12": ["src/pkg/cli.py"]},
    )
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "mine", "scope": ["src/pkg/core.py", "src/pkg/cli.py (new)"]}))
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent)]) == 1
    out = capsys.readouterr().out
    assert "src/pkg/cli.py: PR #12" in out and "#11" not in out


def test_an_owner_name_repo_maps_to_its_apps_directory(tmp_path):
    (tmp_path / "apps" / "target").mkdir(parents=True)
    assert launch_readiness.resolve_repo(REPO, tmp_path) == (tmp_path / "apps" / "target", REPO)


def test_launch_refusal_lists_the_overlap_and_honours_supersedes(tmp_path, fake_gh):
    fake_gh(prs=[open_pr(135, "I-1-other/P-2-X/E-3-X/_")], files={"135": ["src/pkg/core.py"]})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    intent = {"slug": "new-flow", "scope": ["src/pkg/core.py"]}
    refusal = launch_readiness.launch_refusal(main, intent)
    assert "src/pkg/core.py: PR #135" in refusal and "--allow-overlap" in refusal
    assert launch_readiness.launch_refusal(main, intent, skip_prs=(135,)) is None


def test_launch_refusal_fails_closed_when_gh_fails(tmp_path, fake_gh):
    fake_gh(fail=True)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    assert "could not read" in launch_readiness.launch_refusal(main, {"slug": "s", "scope": ["a.py"]})


def run_launch(tmp_path, monkeypatch, refusal, **kwargs):
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "s", "goal": "g", "scope": ["src/pkg/core.py"]}))
    checked, launched = [], []
    monkeypatch.setattr(run_holon_flow, "forbidden_flag_refusal", lambda flags: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda w, i, s: checked.append(s) or refusal)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", lambda *a, **k: launched.append(a) or (0, ""))
    code = run_holon_flow.run_flow(intent, tmp_path, "claude-agent", "claude-opus-5-5", **kwargs)
    return code, checked, launched


def test_run_flow_refuses_an_overlapping_launch_before_any_stage(tmp_path, monkeypatch, capsys):
    code, checked, launched = run_launch(tmp_path, monkeypatch, "Refusing to launch: src/pkg/core.py: PR #9")
    assert code == 2 and checked and not launched
    captured = capsys.readouterr()
    assert "PR #9" in captured.out + captured.err


def test_allow_overlap_and_resumes_skip_the_launch_preflight(tmp_path, monkeypatch):
    for kwargs in ({"allow_overlap": True}, {"from_stage": "review"}):
        code, checked, launched = run_launch(tmp_path, monkeypatch, "Refusing to launch", **kwargs)
        assert not checked and launched


def test_run_flow_passes_superseded_prs_to_the_preflight(tmp_path, monkeypatch):
    code, checked, launched = run_launch(tmp_path, monkeypatch, None, supersedes=(135,))
    assert checked == [(135,)] and launched
