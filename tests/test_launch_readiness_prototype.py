import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from launch_readiness_prototype_report import prototype_report  # noqa: E402
from prototype_patch import PrototypeUnreadable, apply_change, parse_patch  # noqa: E402

DELTA_REVIEW = """def _pull_request_base(repo, branch, head):
    return head


def decide(repo):
    return _pull_request_base(repo, "main", "h")
"""
TURN = """from pkg.review import delta_review


def begin(repo, head):
    return delta_review._pull_request_base(repo, "main", head)
"""
CHECKER = """def scan_text(text):
    return []
"""
CHECKER_TEST_BASE = """from scripts import check_refs as checker
from scripts.check_refs import scan_text


def test_one():
    assert checker.scan_text is scan_text
"""
ADAPTER = """def _build_args(branch: str) -> list[str]:
    return ["pr", "create", "--head", branch]


class Adapter:
    def open_or_update(self, branch):
        return _build_args(branch)
"""
FOLLOW_UP = """from pkg.adapter import Adapter


def open_follow_up(adapter: Adapter, branch):
    return adapter.open_or_update(branch)
"""
PREFLIGHT = """PROBE_PROMPT = "Reply OK."


def build_probe_docker_cmd(agent, model):
    return ["docker", "run", agent, model, PROBE_PROMPT]


def run_probe(agent, model):
    return build_probe_docker_cmd(agent, model)
"""
PROBE_CMD = """PROBE_PROMPT = "Reply OK."


def build_probe_docker_cmd(agent, model):
    return ["docker", "run", agent, model, PROBE_PROMPT]
"""
SPLIT_PREFLIGHT = """from pkg.preflight_probe_cmd import build_probe_docker_cmd


def run_probe(agent, model):
    return build_probe_docker_cmd(agent, model)
"""
URL_TEST = """from pkg import preflight


def test_probe_argv():
    argv = preflight.build_probe_docker_cmd(
        "claude-agent",
        "m",
    )
    assert argv[0] == "docker"
"""
SPLIT_SCOPE = ["pkg/preflight.py", "pkg/preflight_probe_cmd.py"]
LOOP_STATE = """class LoopState:
    iterations = 0
"""
LOOP_RUNTIME = """from pkg.loop_state import LoopState


def record(state: LoopState):
    return {"iteration": state.iterations}
"""


@pytest.fixture(autouse=True)
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(key, "t")
    for key in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(key, "t@example.com")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def write_files(repo: Path, files: dict[str, str]) -> None:
    for path, text in files.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        git(repo, "add", path)


def prototype(tmp_path: Path, base: dict[str, str], changed: dict[str, str]) -> tuple[Path, str, str]:
    repo = tmp_path / "target"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    write_files(repo, base)
    git(repo, "commit", "-q", "-m", "base")
    base_sha = git(repo, "rev-parse", "HEAD").strip()
    write_files(repo, changed)
    git(repo, "commit", "-q", "-m", "prototype")
    return repo, base_sha, git(repo, "diff", base_sha, "HEAD")


def report(
    tmp_path: Path,
    base: dict[str, str],
    changed: dict[str, str],
    intent: dict[str, object],
    held: dict[str, set[str]] | None = None,
) -> tuple[list[str], list[str]]:
    repo, base_sha, patch = prototype(tmp_path, base, changed)
    return prototype_report(repo, base_sha, patch, intent, held or {})


def test_cf_0901_a_private_name_of_an_out_of_scope_module_is_refused_and_names_the_module(tmp_path: Path) -> None:
    refusals, _ = report(
        tmp_path,
        {"pkg/review/delta_review.py": DELTA_REVIEW},
        {"pkg/review/turn.py": TURN},
        {"scope": ["pkg/review/turn.py"]},
    )
    assert len(refusals) == 1
    assert "Refused (prototype private-names): pkg/review/delta_review.py" in refusals[0]
    assert "delta_review._pull_request_base" in refusals[0] and "pkg/review/turn.py:5" in refusals[0]


def test_a_private_name_is_allowed_when_its_module_is_in_scope_or_named_in_an_assumption(tmp_path: Path) -> None:
    scoped, _ = report(
        tmp_path / "scoped",
        {"pkg/review/delta_review.py": DELTA_REVIEW},
        {"pkg/review/turn.py": TURN},
        {"scope": ["pkg/review/turn.py", "pkg/review/delta_review.py"]},
    )
    assumed, _ = report(
        tmp_path / "assumed",
        {"pkg/review/delta_review.py": DELTA_REVIEW},
        {"pkg/review/turn.py": TURN},
        {
            "scope": ["pkg/review/turn.py"],
            "assumptions": [{"statement": "pkg/review/delta_review.py is unaffected: its base helper is only read."}],
        },
    )
    assert scoped == [] and assumed == []


def test_cf_0919_vars_on_an_out_of_scope_module_is_a_type_checker_dodge(tmp_path: Path) -> None:
    refusals, _ = report(
        tmp_path,
        {"scripts/check_refs.py": CHECKER, "tests/test_check_refs.py": CHECKER_TEST_BASE},
        {"tests/test_check_refs.py": CHECKER_TEST_BASE.replace("checker.scan_text", 'vars(checker)["scan_text"]')},
        {"scope": ["tests/test_check_refs.py"]},
    )
    assert len(refusals) == 1
    assert "Refused (prototype type-checker-dodges): scripts/check_refs.py" in refusals[0]
    assert "vars(...)" in refusals[0]


def test_getattr_with_a_literal_and_a_new_type_ignore_on_an_out_of_scope_module_are_dodges(tmp_path: Path) -> None:
    dodges = [
        '    assert getattr(checker, "scan_text") is scan_text',
        "    assert checker.scan_text() == []  # type: ignore[call-arg]",
    ]
    dodged = CHECKER_TEST_BASE.replace("    assert checker.scan_text is scan_text", "\n".join(dodges))
    refusals, _ = report(
        tmp_path,
        {"scripts/check_refs.py": CHECKER, "tests/test_check_refs.py": CHECKER_TEST_BASE},
        {"tests/test_check_refs.py": dodged},
        {"scope": ["tests/test_check_refs.py"]},
    )
    assert len(refusals) == 1
    assert "getattr(...)" in refusals[0] and "# type: ignore" in refusals[0]


def test_cf_0178_a_changed_helper_names_its_out_of_scope_caller_through_the_in_file_caller(tmp_path: Path) -> None:
    refusals, _ = report(
        tmp_path,
        {"pkg/adapter.py": ADAPTER, "pkg/follow_up.py": FOLLOW_UP},
        {"pkg/adapter.py": ADAPTER.replace('"create",', '"create", "--draft",')},
        {
            "scope": ["pkg/adapter.py"],
            "assumptions": [{"statement": "The follow-up PR uses its own gh call, not open_or_update."}],
        },
    )
    assert len(refusals) == 1
    assert "Refused (prototype callers): pkg/follow_up.py" in refusals[0]
    assert "open_or_update (changed in pkg/adapter.py)" in refusals[0]


def test_an_annotation_only_change_has_no_affected_callers(tmp_path: Path) -> None:
    refusals, _ = report(
        tmp_path,
        {"pkg/adapter.py": ADAPTER, "pkg/follow_up.py": FOLLOW_UP},
        {
            "pkg/adapter.py": ADAPTER.replace(
                "def open_or_update(self, branch):", "def open_or_update(self, branch: str) -> list[str]:"
            )
        },
        {"scope": ["pkg/adapter.py"]},
    )
    assert refusals == []


@pytest.mark.parametrize(
    "statement",
    [
        "pkg/follow_up.py is unaffected: it opens follow-up PRs that should be drafts too.",
        "Callers of pkg/adapter.py open_or_update are unaffected: they only read the PR number.",
    ],
)
def test_callers_named_in_an_assumption_pass(tmp_path: Path, statement: str) -> None:
    refusals, _ = report(
        tmp_path,
        {"pkg/adapter.py": ADAPTER, "pkg/follow_up.py": FOLLOW_UP},
        {"pkg/adapter.py": ADAPTER.replace('"create",', '"create", "--draft",')},
        {"scope": ["pkg/adapter.py"], "assumptions": [{"statement": statement}]},
    )
    assert refusals == []


def split_report(tmp_path: Path, caller: str, assumptions: list[str] | None = None) -> tuple[list[str], list[str]]:
    return report(
        tmp_path,
        {"pkg/preflight.py": PREFLIGHT, "pkg/other.py": PROBE_CMD, "tests/test_url_authority.py": caller},
        {"pkg/preflight.py": SPLIT_PREFLIGHT, "pkg/preflight_probe_cmd.py": PROBE_CMD},
        {"scope": SPLIT_SCOPE, "assumptions": [{"statement": text} for text in assumptions or []]},
    )


def test_cf_0746_a_module_attribute_reference_to_a_moved_function_in_an_out_of_scope_test_is_refused(
    tmp_path: Path,
) -> None:
    refusals, _ = split_report(tmp_path, URL_TEST)
    assert refusals == [
        "Refused (prototype references): tests/test_url_authority.py is out of scope, but it references names the "
        "prototype moves, renames or removes: build_probe_docker_cmd (moved or removed from pkg/preflight.py) (at "
        "tests/test_url_authority.py:5). Scope it in, or name tests/test_url_authority.py in an intent assumption with "
        "the reason it is unaffected."
    ]


def test_cf_0746_naming_the_moved_function_and_its_old_module_does_not_waive_the_reference(tmp_path: Path) -> None:
    refusals, _ = split_report(
        tmp_path, URL_TEST, ["Callers of pkg/preflight.py build_probe_docker_cmd are unaffected: it keeps behaviour."]
    )
    assert len(refusals) == 1 and "Refused (prototype references): tests/test_url_authority.py" in refusals[0]


def test_cf_0746_naming_the_referencing_file_by_full_path_waives_it_with_a_warning(tmp_path: Path) -> None:
    refusals, warnings = split_report(
        tmp_path, URL_TEST, ["tests/test_url_authority.py reaches build_probe_docker_cmd through launcher helpers."]
    )
    assert refusals == []
    assert [line for line in warnings if line.startswith("Warning (prototype waived references)")] == [
        "Warning (prototype waived references): tests/test_url_authority.py stays out of scope by an intent "
        "assumption, but references build_probe_docker_cmd (moved or removed from pkg/preflight.py) (at "
        "tests/test_url_authority.py:5); it works only while the old module still exposes those names, and reviewers "
        "flag a reference kept alive by an incidental re-export, so confirm the assumption is true."
    ]


@pytest.mark.parametrize(
    ("caller", "line"),
    [
        ("from pkg import preflight\n\nBUILD = preflight.build_probe_docker_cmd\n", 3),
        ("import pkg.preflight\n\nBUILD = pkg.preflight.build_probe_docker_cmd\n", 3),
        ("from pkg.preflight import build_probe_docker_cmd as build\n\nBUILD = build\n", 1),
        ("from pkg import preflight\n\nPROMPT = preflight.PROBE_PROMPT\n", 3),
        (
            "from pkg import preflight\n\n\ndef test_fake(monkeypatch):\n"
            '    monkeypatch.setattr(preflight, "build_probe_docker_cmd", list)\n',
            5,
        ),
        (
            'def test_fake(monkeypatch):\n    monkeypatch.setattr("pkg.preflight.build_probe_docker_cmd", list)\n',
            2,
        ),
    ],
    ids=["attribute-read", "dotted-import", "aliased-from-import", "moved-constant", "setattr-literal", "patch-string"],
)
def test_every_reference_form_to_a_moved_name_is_refused(tmp_path: Path, caller: str, line: int) -> None:
    refusals, _ = split_report(tmp_path, caller)
    assert len(refusals) == 1
    assert "Refused (prototype references): tests/test_url_authority.py" in refusals[0]
    assert f"tests/test_url_authority.py:{line}" in refusals[0]


@pytest.mark.parametrize(
    "caller",
    [
        "from pkg import other\n\nBUILD = other.build_probe_docker_cmd\n",
        'def test_fake(monkeypatch):\n    monkeypatch.setattr("pkg.other.build_probe_docker_cmd", list)\n',
        "from pkg import preflight\n\nMODULE = preflight\n",
    ],
    ids=["same-name-elsewhere", "patch-string-elsewhere", "module-itself"],
)
def test_references_to_names_that_stay_or_live_elsewhere_pass(tmp_path: Path, caller: str) -> None:
    refusals, _ = split_report(tmp_path, caller)
    assert refusals == []


def test_cf_0910_a_file_left_out_because_a_flow_holds_it_is_refused_with_the_holder_named(tmp_path: Path) -> None:
    refusals, warnings = report(
        tmp_path,
        {"pkg/loop_state.py": LOOP_STATE, "pkg/loop_runtime.py": "x = 1\n"},
        {"pkg/loop_runtime.py": LOOP_RUNTIME},
        {
            "scope": ["pkg/loop_runtime.py"],
            "out_of_scope": ["pkg/loop_state.py (held by another flow; the state is kept in loop_runtime)"],
        },
        {"flow adjudicated-nit-turn (plan touch set)": {"pkg/loop_state.py"}},
    )
    assert len(refusals) == 1
    assert "Refused (prototype held-out file): pkg/loop_state.py" in refusals[0]
    assert "flow adjudicated-nit-turn (plan touch set)" in refusals[0]
    assert warnings and "pkg/loop_state.py is excluded from the scope" in warnings[0]


def test_an_excluded_import_neighbour_is_a_warning_not_a_refusal(tmp_path: Path) -> None:
    refusals, warnings = report(
        tmp_path,
        {"pkg/loop_state.py": LOOP_STATE, "pkg/loop_runtime.py": "x = 1\n"},
        {"pkg/loop_runtime.py": LOOP_RUNTIME},
        {"scope": ["pkg/loop_runtime.py"], "out_of_scope": ["pkg/loop_state.py (at its line budget)"]},
    )
    assert refusals == []
    assert warnings == [
        "Warning (prototype import neighbours): pkg/loop_state.py is excluded from the scope but is a direct import "
        "neighbour of pkg/loop_runtime.py, which the prototype changes; confirm it is unaffected."
    ]


def test_a_prototype_that_does_not_apply_at_the_base_is_refused(tmp_path: Path) -> None:
    repo, base_sha, patch = prototype(tmp_path, {"pkg/a.py": "a = 1\n"}, {"pkg/a.py": "a = 2\n"})
    refusals, _ = prototype_report(repo, base_sha, patch.replace("-a = 1", "-a = 9"), {"scope": ["pkg/a.py"]}, {})
    assert len(refusals) == 1 and "cannot be read" in refusals[0]


def test_a_patch_records_new_deleted_and_added_lines() -> None:
    patch = """diff --git a/new.py b/new.py
new file mode 100644
--- /dev/null
+++ b/new.py
@@ -0,0 +1,2 @@
+a = 1
+b = 2
diff --git a/old.py b/old.py
deleted file mode 100644
--- a/old.py
+++ /dev/null
@@ -1 +0,0 @@
-gone = 1
diff --git a/kept.py b/kept.py
--- a/kept.py
+++ b/kept.py
@@ -1,3 +1,3 @@
 one = 1
-two = 2
+two = 22
 three = 3
"""
    changes = parse_patch(patch)
    assert changes["new.py"].new_file and changes["new.py"].added_lines() == {1, 2}
    assert changes["old.py"].deleted and apply_change("gone = 1\n", changes["old.py"]) == ""
    assert changes["kept.py"].added_lines() == {2} and changes["kept.py"].removed_old_lines() == {2}
    assert apply_change("one = 1\ntwo = 2\nthree = 3\n", changes["kept.py"]) == "one = 1\ntwo = 22\nthree = 3\n"
    with pytest.raises(PrototypeUnreadable):
        apply_change("one = 1\ntwo = 3\nthree = 3\n", changes["kept.py"])


def test_the_intent_json_shape_from_a_file_is_accepted(tmp_path: Path) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"scope": ["pkg/review/turn.py"]}))
    refusals, _ = report(
        tmp_path,
        {"pkg/review/delta_review.py": DELTA_REVIEW},
        {"pkg/review/turn.py": TURN.replace("delta_review._pull_request_base", "delta_review.decide")},
        json.loads(intent.read_text()),
    )
    assert refusals == []
