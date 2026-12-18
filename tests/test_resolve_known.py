import difflib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import resolve_known


def row(n: int, ts: str) -> str:
    return json.dumps({"id": n, "created_at": ts})


def text(*rows: str) -> str:
    return "".join(r + "\n" for r in rows)


MAIN = [row(1, "2026-01-05T00:00:00Z"), row(2, "2026-01-01T00:00:00Z"), row(3, "2026-01-09T00:00:00Z")]


def test_main_order_preserved_when_unsorted() -> None:
    out, kept, added = resolve_known.merge_ledger_text(text(*MAIN), text(*MAIN, row(4, "2026-01-02T00:00:00Z")))
    assert out.startswith(text(*MAIN))
    assert (kept, added) == (3, 1)


def test_branch_rows_appended_sorted() -> None:
    new = [row(5, "2026-02-03T00:00:00Z"), row(4, "2026-02-01T00:00:00Z")]
    out, _, _ = resolve_known.merge_ledger_text(text(*MAIN), text(*MAIN, *new))
    assert out.splitlines()[3:] == [new[1], new[0]]


def test_shared_row_appears_once() -> None:
    out, _, added = resolve_known.merge_ledger_text(text(*MAIN), text(MAIN[1], row(4, "2026-02-01T00:00:00Z")))
    assert out.splitlines().count(MAIN[1]) == 1
    assert added == 1


def test_mixed_z_and_offset_sort() -> None:
    a = row(4, "2026-02-01T10:00:00+00:00")
    b = row(5, "2026-02-01T09:00:00Z")
    c = row(6, "2026-02-01T09:30:00.5+00:00")
    out, _, _ = resolve_known.merge_ledger_text(text(*MAIN), text(a, b, c))
    assert out.splitlines()[3:] == [b, c, a]


def test_valid_jsonl_no_markers_and_diff_only_adds() -> None:
    main_text = text(*MAIN)
    out, _, _ = resolve_known.merge_ledger_text(main_text, text(row(4, "2026-02-01T00:00:00Z"), MAIN[0]))
    assert not any(line.startswith(("<<<<<<<", "=======", ">>>>>>>")) for line in out.splitlines())
    assert out.endswith("\n")
    for line in out.splitlines():
        json.loads(line)
    diff = list(difflib.unified_diff(main_text.splitlines(), out.splitlines(), lineterm="", n=0))
    assert not [d for d in diff if d.startswith("-") and not d.startswith("---")]
    assert [d for d in diff if d.startswith("+") and not d.startswith("+++")]


CANONICAL = "holon-knowledge/ledger/intents.jsonl"
FRAGMENT = "holon-knowledge/ledger/pending/intents/I-1-x.jsonl"


def run_main(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], conflicted: list[str]) -> str:
    stages = {2: text(*MAIN, row(7, "2026-04-01T00:00:00Z")), 3: text(*MAIN)}
    added: list[str] = []

    def fake_git(cwd: str, *args: str, check: bool = False) -> SimpleNamespace:
        if args[0] == "add":
            added.append(args[1])
        return SimpleNamespace(stdout=" ".join(conflicted))

    monkeypatch.setattr(resolve_known, "git", fake_git)
    monkeypatch.setattr(resolve_known, "stage", lambda n, path, cwd: stages[n])
    monkeypatch.setattr(resolve_known, "merge_jsonl", lambda path, cwd, base_stage=3: (3, 1))
    monkeypatch.setattr("sys.argv", ["resolve_known.py", "--repo", "."])
    assert resolve_known.main() == 0
    assert added == conflicted
    return capsys.readouterr().out


def test_canonical_ledger_conflict_takes_the_announced_legacy_path(monkeypatch, capsys) -> None:
    out = run_main(monkeypatch, capsys, [CANONICAL])
    assert f"{resolve_known.LEGACY_PATH_NOTICE}: {CANONICAL}" in out
    assert resolve_known.SKIPPED_NOTICE not in out
    assert f"resolved {CANONICAL}" in out


def test_new_flow_branch_without_canonical_conflict_skips_the_interleave(monkeypatch, capsys) -> None:
    out = run_main(monkeypatch, capsys, [FRAGMENT])
    assert resolve_known.SKIPPED_NOTICE in out
    assert resolve_known.LEGACY_PATH_NOTICE not in out


def test_no_conflicts_at_all_skips_the_interleave(monkeypatch, capsys) -> None:
    monkeypatch.setattr(resolve_known, "git", lambda *a, **k: SimpleNamespace(stdout=""))
    monkeypatch.setattr("sys.argv", ["resolve_known.py", "--repo", "."])
    assert resolve_known.main() == 0
    assert resolve_known.SKIPPED_NOTICE in capsys.readouterr().out


def test_base_stage_flip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    stages = {2: text(*MAIN), 3: text(MAIN[1], row(9, "2026-03-01T00:00:00Z"))}
    monkeypatch.setattr(resolve_known, "stage", lambda n, path, cwd: stages[n])
    resolve_known.merge_jsonl("l.jsonl", str(tmp_path), base_stage=2)
    lines = (tmp_path / "l.jsonl").read_text().splitlines()
    assert lines[:3] == MAIN and len(lines) == 4
